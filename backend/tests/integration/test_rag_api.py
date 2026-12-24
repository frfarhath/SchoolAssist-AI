# backend/tests/integration/test_rag_api.py
"""Session-authenticated baseline RAG API tests."""

from fastapi.testclient import TestClient

from app.api.rag import get_rag_service
from app.main import app
from app.schemas.rag import RAGAskResponse


class FakeRAGService:
    async def ask(self, question: str) -> RAGAskResponse:
        return RAGAskResponse(
            answer=f"Test answer for: {question}",
            citations=[],
            insufficient_evidence=True,
            retrieved_count=0,
            model="test-model",
        )


def test_ask_endpoint_returns_rag_response(authenticate):
    authenticate(role="teacher")
    app.dependency_overrides[get_rag_service] = lambda: FakeRAGService()

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/ask",
            json={"question": "What is the examination policy?"},
        )

    assert response.status_code == 200
    assert response.json()["insufficient_evidence"] is True
    assert response.json()["model"] == "test-model"


def test_ask_endpoint_rejects_short_question_after_authentication(authenticate):
    authenticate(role="teacher")
    app.dependency_overrides[get_rag_service] = lambda: FakeRAGService()

    with TestClient(app) as client:
        response = client.post("/api/v1/ask", json={"question": "Hi"})

    assert response.status_code == 422
