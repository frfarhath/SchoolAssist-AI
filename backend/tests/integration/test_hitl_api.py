# backend/tests/integration/test_hitl_api.py
"""HITL API tests for session authentication, ownership and admin review."""

from typing import Any

from fastapi.testclient import TestClient

from app.api.hitl import get_hitl_manager
from app.db.models import HumanRunOwner
from app.main import app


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
            "review_decision": decision if expected_type == "administrator_review" else None,
        }

    async def get_run(self, run_id: str) -> dict[str, Any]:
        return {
            "run_id": run_id,
            "status": "completed",
            "question": "What is the examination policy?",
            "pending_action": None,
            "response": {"insufficient_evidence": True},
            "review_decision": None,
        }


def install_manager(manager: FakeHITLManager) -> None:
    app.dependency_overrides[get_hitl_manager] = lambda: manager


def test_hitl_endpoint_requires_authenticated_session(fake_db_session):
    with TestClient(app) as client:
        response = client.get("/api/v1/agentic/runs/test-run")
    assert response.status_code == 401


def test_teacher_cannot_submit_administrator_review(authenticate, fake_db_session):
    authenticate(role="teacher", user_id="teacher-1")
    manager = FakeHITLManager()
    install_manager(manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            json={"decision": "acknowledge"},
        )

    assert response.status_code == 403
    assert manager.resume_calls == []


def test_administrator_can_review_an_existing_run(authenticate, fake_db_session):
    admin = authenticate(role="administrator", user_id="admin-1")
    fake_db_session.owners["test-run"] = HumanRunOwner(
        run_id="test-run",
        user_id=admin.id,
    )
    manager = FakeHITLManager()
    install_manager(manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            json={
                "decision": "acknowledge",
                "notes": "Reviewed the insufficient-evidence result.",
            },
        )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert manager.resume_calls == [
        (
            "test-run",
            "administrator_review",
            {
                "decision": "acknowledge",
                "notes": "Reviewed the insufficient-evidence result.",
            },
        )
    ]


def test_user_cannot_read_another_users_run(authenticate, fake_db_session):
    authenticate(role="teacher", user_id="teacher-1")
    fake_db_session.owners["other-run"] = HumanRunOwner(
        run_id="other-run",
        user_id="different-user",
    )
    install_manager(FakeHITLManager())

    with TestClient(app) as client:
        response = client.get("/api/v1/agentic/runs/other-run")

    assert response.status_code == 404


def test_run_owner_can_submit_clarification(authenticate, fake_db_session):
    user = authenticate(role="teacher", user_id="teacher-1")
    fake_db_session.owners["owned-run"] = HumanRunOwner(
        run_id="owned-run",
        user_id=user.id,
    )
    manager = FakeHITLManager()
    install_manager(manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/runs/owned-run/clarification",
            json={"clarification": "I mean the secondary school examination policy."},
        )

    assert response.status_code == 200
    assert manager.resume_calls[0][0:2] == ("owned-run", "clarification")


def test_review_endpoint_rejects_unsupported_decision(authenticate, fake_db_session):
    authenticate(role="administrator", user_id="admin-1")
    manager = FakeHITLManager()
    install_manager(manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/runs/test-run/review",
            json={"decision": "approve"},
        )

    assert response.status_code == 422
    assert manager.resume_calls == []


def test_clarification_endpoint_rejects_short_clarification(authenticate, fake_db_session):
    user = authenticate(role="teacher", user_id="teacher-1")
    fake_db_session.owners["owned-run"] = HumanRunOwner(
        run_id="owned-run",
        user_id=user.id,
    )
    manager = FakeHITLManager()
    install_manager(manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/agentic/runs/owned-run/clarification",
            json={"clarification": "Hi"},
        )

    assert response.status_code == 422
    assert manager.resume_calls == []
