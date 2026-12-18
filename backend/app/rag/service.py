# backend/app/rag/service.py

import json
import logging

from pydantic import ValidationError

from app.prompts.registry import PromptRegistry
from app.rag.exceptions import AnswerGenerationError
from app.rag.llm import AnswerGenerator
from app.schemas.chunk import RetrievedChunk
from app.schemas.prompt import GroundedAnswerResult
from app.schemas.rag import RAGAskResponse, RAGCitation
from app.vectorstore.store import ChromaVectorStore

logger = logging.getLogger(__name__)

INSUFFICIENT_EVIDENCE_MESSAGE = (
    "I could not find sufficient supporting information in the available "
    "official school documents to answer this question reliably. "
    "Please contact the school administration for clarification."
)


class RAGService:
    """Baseline retrieval-augmented question-answering service."""

    def __init__(
        self,
        vector_store: ChromaVectorStore,
        answer_generator: AnswerGenerator,
        prompt_registry: PromptRegistry,
        model_name: str,
        top_k: int = 5,
        minimum_similarity: float = 0.25,
    ) -> None:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")
        if not 0.0 <= minimum_similarity <= 1.0:
            raise ValueError("minimum_similarity must be between zero and one.")

        self.vector_store = vector_store
        self.answer_generator = answer_generator
        self.prompt_registry = prompt_registry
        self.model_name = model_name
        self.top_k = top_k
        self.minimum_similarity = minimum_similarity

    @staticmethod
    def _format_evidence(chunks: list[RetrievedChunk]) -> str:
        """Build a traceable evidence context for the answer prompt."""

        sections: list[str] = []

        for index, chunk in enumerate(chunks, start=1):
            source = chunk.source_file or chunk.title or chunk.document_id
            page = f"Page {chunk.page_number}" if chunk.page_number else "Page unavailable"

            sections.append(
                f"[SOURCE {index}]\n"
                f"chunk_id: {chunk.chunk_id}\n"
                f"document_id: {chunk.document_id}\n"
                f"source: {source}\n"
                f"{page}\n"
                f"similarity: {chunk.similarity:.4f}\n"
                f"content:\n{chunk.content}\n"
                f"[END SOURCE {index}]"
            )

        return "\n\n".join(sections)

    @staticmethod
    def _citation_map(chunks: list[RetrievedChunk]) -> dict[str, RAGCitation]:
        return {
            chunk.chunk_id: RAGCitation(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                page_number=chunk.page_number,
                title=chunk.title,
                source_file=chunk.source_file,
            )
            for chunk in chunks
        }

    def _insufficient_response(self, retrieved_count: int) -> RAGAskResponse:
        return RAGAskResponse(
            answer=INSUFFICIENT_EVIDENCE_MESSAGE,
            insufficient_evidence=True,
            retrieved_count=retrieved_count,
            model=self.model_name,
        )

    async def ask(self, question: str) -> RAGAskResponse:
        """Retrieve evidence, generate an answer and validate citations."""

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        retrieved = self.vector_store.search(question, top_k=self.top_k)
        evidence = [chunk for chunk in retrieved if chunk.similarity >= self.minimum_similarity]

        if not evidence:
            return self._insufficient_response(0)

        rendered = self.prompt_registry.render(
            "answer_generation",
            {
                "query": question,
                "evidence": self._format_evidence(evidence),
            },
        )

        try:
            raw_output = await self.answer_generator.generate(
                rendered.system_message,
                rendered.user_message,
            )
            result = GroundedAnswerResult.model_validate_json(raw_output)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Grounded answer validation failed: %s", exc)
            raise AnswerGenerationError(
                "The generated answer did not match the required response schema."
            ) from exc

        if result.insufficient_evidence:
            return self._insufficient_response(len(evidence))

        valid_citations = self._citation_map(evidence)

        if not result.citations:
            logger.warning("The generated answer did not contain a verified citation.")
            return self._insufficient_response(len(evidence))

        citations: list[RAGCitation] = []

        for citation in result.citations:
            trusted_citation = valid_citations.get(citation.chunk_id)

            if trusted_citation is None:
                logger.warning("The model returned a citation outside retrieved evidence.")
                return self._insufficient_response(len(evidence))

            if citation.document_id != trusted_citation.document_id:
                logger.warning("The model returned a citation with mismatched document metadata.")
                return self._insufficient_response(len(evidence))

            if (
                citation.page_number is not None
                and citation.page_number != trusted_citation.page_number
            ):
                logger.warning("The model returned a citation with mismatched page metadata.")
                return self._insufficient_response(len(evidence))

            citations.append(trusted_citation)

        return RAGAskResponse(
            answer=result.answer,
            citations=citations,
            insufficient_evidence=False,
            escalation_required=result.escalation_required,
            escalation_reason=result.escalation_reason,
            retrieved_count=len(evidence),
            model=self.model_name,
        )
