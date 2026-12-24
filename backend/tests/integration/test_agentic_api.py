# backend/tests/integration/test_agentic_api.py
"""Session-authenticated Agentic RAG API tests."""

from fastapi.testclient import TestClient

from app.api.agentic import get_agentic_workflow
from app.main import app
from app.schemas.agentic import AgenticRAGResponse


class FakeAgenticWorkflow:
    async def ask(self, question: str) -> AgenticRAGResponse:
        return AgenticRAGResponse(
            answer=f"Agentic test response: {question}",
            citations=[],
            insufficient_evidence=True,
            retrieved_count=0,
            model="test-model",
            intent="policy_information",
            search_query="school policy",
            retrieval_attempts=1,
            evidence_confidence=0.0,
            workflow_steps=["analyze_query", "finalize_insufficient"],
        )


def test_agentic_ask_endpoint_returns_workflow_response(authenticate):
    authenticate(role="teacher")
    app.dependency_overrides[get_agentic_workflow] = lambda: FakeAgenticWorkflow()

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/ask",
            json={"question": "What is the examination policy?"},
        )

    assert response.status_code == 200
    assert response.json()["intent"] == "policy_information"
    assert response.json()["retrieval_attempts"] == 1
    assert response.json()["workflow_steps"] == ["analyze_query", "finalize_insufficient"]


def test_agentic_ask_endpoint_rejects_short_question_after_authentication(authenticate):
    authenticate(role="teacher")
    app.dependency_overrides[get_agentic_workflow] = lambda: FakeAgenticWorkflow()

    with TestClient(app) as client:
        response = client.post("/api/v1/agentic/ask", json={"question": "Hi"})

    assert response.status_code == 422
