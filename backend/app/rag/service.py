# backend/app/rag/service.py

import json
import logging
from time import perf_counter

from pydantic import ValidationError

from app.observability.events import log_event
from app.prompts.registry import PromptRegistry
from app.rag.exceptions import AnswerGenerationError
from app.rag.llm import AnswerGenerator
from app.schemas.chunk import RetrievedChunk
from app.schemas.prompt import GroundedAnswerResult
from app.schemas.rag import RAGAskResponse, RAGCitation
from app.security.prompt_safety import validate_student_input
from app.security.sensitive_content import assess_sensitive_content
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

    async def answer_from_evidence(
        self,
        question: str,
        evidence: list[RetrievedChunk],
    ) -> RAGAskResponse:
        """Generate an answer from already retrieved and filtered evidence."""

        validate_student_input(question)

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
            logger.warning("Grounded answer validation failed (%s).", type(exc).__name__)
            raise AnswerGenerationError(
                "The generated answer did not match the required response schema."
            ) from exc

        if result.insufficient_evidence:
            return self._insufficient_response(len(evidence))

        valid_citations = self._citation_map(evidence)

        if not result.citations:
            return self._insufficient_response(len(evidence))

        citations: list[RAGCitation] = []

        for citation in result.citations:
            trusted = valid_citations.get(citation.chunk_id)

            if trusted is None or citation.document_id != trusted.document_id:
                return self._insufficient_response(len(evidence))

            if citation.page_number is not None and citation.page_number != trusted.page_number:
                return self._insufficient_response(len(evidence))

            citations.append(trusted)

        return RAGAskResponse(
            answer=result.answer,
            citations=citations,
            insufficient_evidence=False,
            escalation_required=result.escalation_required,
            escalation_reason=result.escalation_reason,
            retrieved_count=len(evidence),
            model=self.model_name,
        )

    async def ask(self, question: str) -> RAGAskResponse:
        """Execute the baseline single-pass RAG pipeline with telemetry."""

        started_at = perf_counter()
        candidate_count = 0
        evidence_count = 0

        try:
            validate_student_input(question)

            safety = assess_sensitive_content(question)
            if safety is not None:
                log_event(
                    "rag.safety_screened",
                    {
                        "category": safety.category,
                        "priority": safety.priority,
                        "retrieval_attempts": 0,
                        "outcome": "human_support_directed",
                    },
                )
                return RAGAskResponse(
                    answer=safety.answer,
                    citations=[],
                    insufficient_evidence=True,
                    escalation_required=True,
                    escalation_reason=safety.reason,
                    escalation_category=safety.category,
                    escalation_priority=safety.priority,
                    retrieved_count=0,
                    model=self.model_name,
                )

            retrieved = self.vector_store.search(question, top_k=self.top_k)
            candidate_count = len(retrieved)

            evidence = [chunk for chunk in retrieved if chunk.similarity >= self.minimum_similarity]
            evidence_count = len(evidence)

            response = await self.answer_from_evidence(question, evidence)

            log_event(
                "rag.completed",
                {
                    "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                    "candidate_count": candidate_count,
                    "retrieved_count": candidate_count,
                    "evidence_count": evidence_count,
                    "outcome": (
                        "insufficient_evidence" if response.insufficient_evidence else "completed"
                    ),
                },
            )

            return response

        except Exception as exc:
            log_event(
                "rag.failed",
                {
                    "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                    "candidate_count": candidate_count,
                    "evidence_count": evidence_count,
                    "outcome": "failed",
                    "error_type": type(exc).__name__,
                },
            )
            raise
