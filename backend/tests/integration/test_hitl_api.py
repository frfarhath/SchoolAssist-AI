# backend/tests/integration/test_hitl_api.py

from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import hitl as hitl_api
from app.api.hitl import get_hitl_manager
from app.main import app

ACCESS_HEADERS = {"X-Access-Token": "test-student-access-secret"}


class FakeHITLManager:
    def __init__(self) -> None:
        self.resume_calls: list[tuple[str, str, dict[str, object]]] = []

    async def resume(
        self,
        run_id: str,
        expected_type: str,
        decision: dict[str, object],
    ) -> dict[str, Any]:
        self.resume_calls.append((run_id, expected_type, decision))
        return {
            "run_id": run_id,
            "status": "completed",
            "question": "What is the examination policy?",
            "pending_action": None,
            "response": {
                "answer": "Insufficient verified evidence.",
                "insufficient_evidence": True,
            },
            "review_decision": decision,
        }


def configure_test_client(
    monkeypatch: Any,
    admin_token: str | None,
    access_token: str | None = "test-student-access-secret",
) -> tuple[TestClient, FakeHITLManager]:
    manager = FakeHITLManager()

    async def override_manager() -> FakeHITLManager:
        return manager

    app.dependency_overrides[get_hitl_manager] = override_manager

    settings = type(
        "TestSettings",
        (),
        {
            "hitl_access_token": (SecretStr(access_token) if access_token else None),
            "hitl_admin_token": (SecretStr(admin_token) if admin_token else None),
        },
    )()

    monkeypatch.setattr(hitl_api, "get_settings", lambda: settings)

    return TestClient(app), manager


def test_hitl_endpoints_fail_closed_when_access_token_is_not_configured(
    monkeypatch: Any,
) -> None:
    client, _ = configure_test_client(monkeypatch, "test-admin-secret", None)

    try:
        response = client.get(
            "/api/v1/agentic/runs/test-run",
            headers=ACCESS_HEADERS,
        )
        assert response.status_code == 503
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_hitl_endpoint_rejects_missing_access_token(monkeypatch: Any) -> None:
    client, _ = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        response = client.get("/api/v1/agentic/runs/test-run")
        assert response.status_code == 403
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_review_endpoint_rejects_request_when_admin_token_not_configured(
    monkeypatch: Any,
) -> None:
    client, _ = configure_test_client(monkeypatch, None)

    try:
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            headers=ACCESS_HEADERS,
            json={"decision": "acknowledge"},
        )
        assert response.status_code == 503
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_review_endpoint_rejects_missing_admin_token(
    monkeypatch: Any,
) -> None:
    client, _ = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            headers=ACCESS_HEADERS,
            json={"decision": "acknowledge"},
        )
        assert response.status_code == 403
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_review_endpoint_rejects_incorrect_admin_token(
    monkeypatch: Any,
) -> None:
    client, _ = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        headers = {
            **ACCESS_HEADERS,
            "X-Admin-Token": "incorrect-token",
        }
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            headers=headers,
            json={"decision": "acknowledge"},
        )
        assert response.status_code == 403
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_review_endpoint_accepts_valid_access_and_admin_tokens(
    monkeypatch: Any,
) -> None:
    client, manager = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        headers = {
            **ACCESS_HEADERS,
            "X-Admin-Token": "test-admin-secret",
        }
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            headers=headers,
            json={
                "decision": "acknowledge",
                "notes": "Reviewed the insufficient-evidence result.",
            },
        )

        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        assert len(manager.resume_calls) == 1
        assert manager.resume_calls[0] == (
            "test-run",
            "administrator_review",
            {
                "decision": "acknowledge",
                "notes": "Reviewed the insufficient-evidence result.",
            },
        )
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_review_endpoint_rejects_unsupported_decision(
    monkeypatch: Any,
) -> None:
    client, manager = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        headers = {
            **ACCESS_HEADERS,
            "X-Admin-Token": "test-admin-secret",
        }
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            headers=headers,
            json={"decision": "approve"},
        )

        assert response.status_code == 422
        assert manager.resume_calls == []
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_clarification_endpoint_rejects_short_clarification(
    monkeypatch: Any,
) -> None:
    client, manager = configure_test_client(monkeypatch, "test-admin-secret")

    try:
        response = client.post(
            "/api/v1/agentic/runs/test-run/clarification",
            headers=ACCESS_HEADERS,
            json={"clarification": "Hi"},
        )

        assert response.status_code == 422
        assert manager.resume_calls == []
    finally:
        client.close()
        app.dependency_overrides.clear()
