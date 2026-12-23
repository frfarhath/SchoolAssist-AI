# backend/app/agentic/workflow.py

import json
import logging
from time import perf_counter
from typing import Literal, TypedDict, TypeVar

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ValidationError

from app.observability.events import log_event
from app.observability.langsmith_tracing import langsmith_trace_context
from app.prompts.registry import PromptRegistry
from app.rag.exceptions import AnswerGenerationError
from app.rag.llm import AnswerGenerator
from app.rag.service import RAGService
from app.schemas.agentic import AgenticRAGResponse
from app.schemas.chunk import RetrievedChunk
from app.schemas.prompt import (
    EvidenceEvaluationResult,
    QueryAnalysisResult,
    QueryRewriteResult,
)
from app.schemas.rag import RAGAskResponse
from app.security.prompt_safety import validate_student_input
from app.security.sensitive_content import assess_sensitive_content

logger = logging.getLogger(__name__)

OutputModel = TypeVar("OutputModel", bound=BaseModel)


class AgenticState(TypedDict, total=False):
    """State shared by all LangGraph nodes."""

    question: str
    intent: str
    search_query: str
    requires_clarification: bool
    clarification_reason: str | None
    retrieved_chunks: list[RetrievedChunk]
    missing_information: list[str]
    sufficient: bool
    confidence: float
    conflicting_sources: bool
    requires_human_review: bool
    retry_count: int
    response: RAGAskResponse
    workflow_steps: list[str]


class AgenticRAGWorkflow:
    """Bounded, stateful Agentic RAG workflow."""

    def __init__(
        self,
        rag_service: RAGService,
        max_retries: int = 2,
        minimum_confidence: float = 0.60,
    ) -> None:
        if not 0 <= max_retries <= 3:
            raise ValueError("max_retries must be between zero and three.")

        if not 0.0 <= minimum_confidence <= 1.0:
            raise ValueError("minimum_confidence must be between zero and one.")

        self.rag_service = rag_service
        self.generator: AnswerGenerator = rag_service.answer_generator
        self.prompts: PromptRegistry = rag_service.prompt_registry
        self.max_retries = max_retries
        self.minimum_confidence = minimum_confidence

        graph = StateGraph(AgenticState)

        graph.add_node("analyze_query", self.analyze_query)
        graph.add_node("retrieve_documents", self.retrieve_documents)
        graph.add_node("evaluate_evidence", self.evaluate_evidence)
        graph.add_node("rewrite_query", self.rewrite_query)
        graph.add_node("generate_answer", self.generate_answer)
        graph.add_node("validate_answer", self.validate_answer)
        graph.add_node("finalize_insufficient", self.finalize_insufficient)

        graph.add_edge(START, "analyze_query")

        graph.add_conditional_edges(
            "analyze_query",
            self.route_after_analysis,
            {
                "clarify": "finalize_insufficient",
                "retrieve": "retrieve_documents",
            },
        )

        graph.add_edge("retrieve_documents", "evaluate_evidence")

        graph.add_conditional_edges(
            "evaluate_evidence",
            self.route_after_evaluation,
            {
                "answer": "generate_answer",
                "rewrite": "rewrite_query",
                "insufficient": "finalize_insufficient",
            },
        )

        graph.add_edge("rewrite_query", "retrieve_documents")
        graph.add_edge("generate_answer", "validate_answer")
        graph.add_edge("validate_answer", END)
        graph.add_edge("finalize_insufficient", END)

        self.graph = graph.compile()

    @staticmethod
    def _steps(state: AgenticState, step: str) -> list[str]:
        return [*state.get("workflow_steps", []), step]

    async def _structured_output(
        self,
        prompt_id: str,
        variables: dict[str, str],
        schema: type[OutputModel],
    ) -> OutputModel:
        """Generate and validate output using the strongest available interface."""

        rendered = self.prompts.render(prompt_id, variables)

        try:
            structured_generator = getattr(
                self.generator,
                "generate_structured",
                None,
            )

            if callable(structured_generator):
                raw = await structured_generator(
                    rendered.system_message,
                    rendered.user_message,
                    schema,
                )
            else:
                raw = await self.generator.generate(
                    rendered.system_message,
                    rendered.user_message,
                )

            if isinstance(raw, schema):
                return raw

            if isinstance(raw, str):
                return schema.model_validate_json(raw)

            return schema.model_validate(raw)

        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            logger.warning(
                "Agentic node output validation failed for %s: %s",
                prompt_id,
                exc,
            )
            raise AnswerGenerationError(
                f"The {prompt_id} node returned an invalid structured response."
            ) from exc
    async def analyze_query(self, state: AgenticState) -> dict[str, object]:
        result = await self._structured_output(
            "query_analysis",
            {"query": state["question"]},
            QueryAnalysisResult,
        )
        assert isinstance(result, QueryAnalysisResult)

        return {
            "intent": result.intent,
            "search_query": result.search_query,
            "requires_clarification": result.requires_clarification,
            "clarification_reason": result.clarification_reason,
            "workflow_steps": self._steps(state, "analyze_query"),
        }

    def route_after_analysis(
        self,
        state: AgenticState,
    ) -> Literal["clarify", "retrieve"]:
        if state.get("requires_clarification", False):
            return "clarify"
        return "retrieve"

    async def retrieve_documents(self, state: AgenticState) -> dict[str, object]:
        """Retrieve evidence and emit privacy-safe retrieval telemetry."""

        started_at = perf_counter()
        retrieved = self.rag_service.vector_store.search(
            state["search_query"],
            top_k=self.rag_service.top_k,
        )
        evidence = [
            chunk for chunk in retrieved if chunk.similarity >= self.rag_service.minimum_similarity
        ]

        log_event(
            "agentic.retrieval.completed",
            {
                "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                "candidate_count": len(retrieved),
                "evidence_count": len(evidence),
                "retry_count": state.get("retry_count", 0),
            },
        )

        return {
            "retrieved_chunks": evidence,
            "workflow_steps": self._steps(state, "retrieve_documents"),
        }

    async def evaluate_evidence(self, state: AgenticState) -> dict[str, object]:
        evidence = state.get("retrieved_chunks", [])

        if not evidence:
            return {
                "sufficient": False,
                "confidence": 0.0,
                "conflicting_sources": False,
                "missing_information": ["Relevant official school documents"],
                "requires_human_review": False,
                "workflow_steps": self._steps(state, "evaluate_evidence"),
            }

        rendered_evidence = self.rag_service._format_evidence(evidence)

        result = await self._structured_output(
            "evidence_evaluation",
            {
                "query": state["question"],
                "evidence": rendered_evidence,
            },
            EvidenceEvaluationResult,
        )
        assert isinstance(result, EvidenceEvaluationResult)

        sufficient = (
            result.sufficient
            and result.confidence >= self.minimum_confidence
            and not result.conflicting_sources
        )

        return {
            "sufficient": sufficient,
            "confidence": result.confidence,
            "conflicting_sources": result.conflicting_sources,
            "missing_information": result.missing_information,
            "requires_human_review": result.requires_human_review,
            "workflow_steps": self._steps(state, "evaluate_evidence"),
        }

    def route_after_evaluation(
        self,
        state: AgenticState,
    ) -> Literal["answer", "rewrite", "insufficient"]:
        if state.get("sufficient", False):
            return "answer"

        if state.get("conflicting_sources", False) or state.get("requires_human_review", False):
            return "insufficient"

        if state.get("retry_count", 0) < self.max_retries:
            return "rewrite"

        return "insufficient"

    async def rewrite_query(self, state: AgenticState) -> dict[str, object]:
        missing = state.get("missing_information", [])
        missing_text = "; ".join(missing) or "More directly relevant policy evidence"

        result = await self._structured_output(
            "query_rewrite",
            {
                "query": state["question"],
                "previous_query": state["search_query"],
                "missing_information": missing_text,
            },
            QueryRewriteResult,
        )
        assert isinstance(result, QueryRewriteResult)

        rewritten = result.rewritten_query.strip()

        if rewritten.casefold() == state["search_query"].casefold():
            rewritten = f"{state['question']} {missing_text}".strip()

        return {
            "search_query": rewritten,
            "retry_count": state.get("retry_count", 0) + 1,
            "workflow_steps": self._steps(state, "rewrite_query"),
        }

    async def generate_answer(self, state: AgenticState) -> dict[str, object]:
        response = await self.rag_service.answer_from_evidence(
            state["question"],
            state.get("retrieved_chunks", []),
        )

        return {
            "response": response,
            "workflow_steps": self._steps(state, "generate_answer"),
        }

    async def validate_answer(self, state: AgenticState) -> dict[str, object]:
        response = state["response"]
        evidence = state.get("retrieved_chunks", [])

        trusted = self.rag_service._citation_map(evidence)
        seen: set[str] = set()

        for citation in response.citations:
            source = trusted.get(citation.chunk_id)

            if source is None or citation.chunk_id in seen:
                return {
                    "response": self.rag_service._insufficient_response(len(evidence)).model_copy(
                        update={
                            "escalation_required": True,
                            "escalation_reason": (
                                "The generated answer failed citation validation "
                                "and needs human review."
                            ),
                        }
                    ),
                    "workflow_steps": self._steps(state, "validate_answer"),
                }

            if (
                citation.document_id != source.document_id
                or citation.page_number != source.page_number
            ):
                return {
                    "response": self.rag_service._insufficient_response(len(evidence)).model_copy(
                        update={
                            "escalation_required": True,
                            "escalation_reason": (
                                "The generated answer failed citation validation "
                                "and needs human review."
                            ),
                        }
                    ),
                    "workflow_steps": self._steps(state, "validate_answer"),
                }

            seen.add(citation.chunk_id)

        if not response.insufficient_evidence and not response.citations:
            response = self.rag_service._insufficient_response(len(evidence))
        if response.insufficient_evidence:
            response = response.model_copy(
                update={
                    "escalation_required": True,
                    "escalation_reason": (
                        "SchoolAssist could not validate enough evidence "
                        "for a reliable answer."
                    ),
                }
            )

        return {
            "response": response,
            "workflow_steps": self._steps(state, "validate_answer"),
        }

    async def finalize_insufficient(self, state: AgenticState) -> dict[str, object]:
        evidence = state.get("retrieved_chunks", [])
        response = self.rag_service._insufficient_response(len(evidence))

        # Every unresolved evidence failure is routed to a human after bounded retrieval.
        # This avoids silently leaving users with an unsupported answer and no next step.
        needs_review = (
            state.get("requires_human_review", False)
            or state.get("conflicting_sources", False)
            or state.get("requires_clarification", False)
            or not state.get("sufficient", False)
        )

        reason = state.get("clarification_reason")

        if not reason and state.get("conflicting_sources", False):
            reason = "Retrieved school documents contain conflicting information."

        if not reason and state.get("requires_human_review", False):
            reason = "The evidence requires authorized school administrator review."

        if not reason and state.get("requires_clarification", False):
            reason = "The student's question needs clarification."

        if not reason and not state.get("sufficient", False):
            reason = (
                "The available documents do not provide sufficient evidence "
                "after retrieval retries."
            )

        response = response.model_copy(
            update={
                "escalation_required": needs_review,
                "escalation_reason": reason if needs_review else None,
            }
        )

        return {
            "response": response,
            "workflow_steps": self._steps(state, "finalize_insufficient"),
        }

    async def ask(self, question: str) -> AgenticRAGResponse:
        """Execute the compiled graph and emit execution telemetry."""

        started_at = perf_counter()

        try:
            validate_student_input(question)

            safety = assess_sensitive_content(question)
            if safety is not None:
                log_event(
                    "agentic.workflow.safety_screened",
                    {
                        "category": safety.category,
                        "priority": safety.priority,
                        "retrieval_attempts": 0,
                        "outcome": "human_support_directed",
                    },
                )
                response = RAGAskResponse(
                    answer=safety.answer,
                    citations=[],
                    insufficient_evidence=True,
                    escalation_required=True,
                    escalation_reason=safety.reason,
                    escalation_category=safety.category,
                    escalation_priority=safety.priority,
                    retrieved_count=0,
                    model=self.rag_service.model_name,
                )
                return AgenticRAGResponse(
                    **response.model_dump(),
                    intent="safety_support",
                    search_query="",
                    retrieval_attempts=0,
                    evidence_confidence=0.0,
                    workflow_steps=["safety_screen", "safety_response"],
                )

            initial_state: AgenticState = {
                "question": question,
                "retry_count": 0,
                "workflow_steps": [],
                "retrieved_chunks": [],
                "missing_information": [],
                "confidence": 0.0,
            }

            with langsmith_trace_context():
                result = await self.graph.ainvoke(initial_state)
            workflow_response = result.get("response")

            if workflow_response is None:
                raise AnswerGenerationError(
                    "The Agentic RAG workflow completed without a response."
                )

            final_response = AgenticRAGResponse(
                **workflow_response.model_dump(),
                intent=result.get("intent", "unclear"),
                search_query=result.get("search_query", ""),
                retrieval_attempts=result.get("retry_count", 0)
                + (0 if result.get("requires_clarification", False) else 1),
                evidence_confidence=result.get("confidence", 0.0),
                workflow_steps=result.get("workflow_steps", []),
            )

            log_event(
                "agentic.workflow.completed",
                {
                    "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                    "retry_count": result.get("retry_count", 0),
                    "retrieval_attempts": final_response.retrieval_attempts,
                    "evidence_count": len(result.get("retrieved_chunks", [])),
                    "confidence": result.get("confidence", 0.0),
                    "outcome": (
                        "insufficient_evidence"
                        if final_response.insufficient_evidence
                        else "completed"
                    ),
                },
            )

            return final_response

        except Exception as exc:
            log_event(
                "agentic.workflow.failed",
                {
                    "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                    "outcome": "failed",
                    "error_type": type(exc).__name__,
                },
            )
            raise
