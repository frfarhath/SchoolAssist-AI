# backend/tests/unit/test_conversation_escalation.py
import pytest

from app.agentic.workflow import AgenticRAGWorkflow
from app.schemas.rag import RAGAskResponse


class InsufficientRAGService:
    def _insufficient_response(self, retrieved_count: int) -> RAGAskResponse:
        return RAGAskResponse(
            answer="The available school documents do not provide enough evidence.",
            citations=[],
            insufficient_evidence=True,
            escalation_required=False,
            escalation_reason=None,
            retrieved_count=retrieved_count,
            model="test-model",
        )


@pytest.mark.asyncio
async def test_unresolved_evidence_failure_requires_human_assistance() -> None:
    workflow = AgenticRAGWorkflow.__new__(AgenticRAGWorkflow)
    workflow.rag_service = InsufficientRAGService()
    result = await workflow.finalize_insufficient({
        "question": "Can a student retake a missed examination?",
        "retrieved_chunks": [],
        "sufficient": False,
        "workflow_steps": [],
    })
    response = result["response"]
    assert isinstance(response, RAGAskResponse)
    assert response.insufficient_evidence is True
    assert response.escalation_required is True
    assert response.escalation_reason
