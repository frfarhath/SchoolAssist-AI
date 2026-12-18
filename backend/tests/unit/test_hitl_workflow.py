# backend/tests/unit/test_hitl_workflow.py

from pathlib import Path
from typing import Any

import pytest

from app.agentic.hitl import HumanInTheLoopManager


class FakeResult:
    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data

    def model_dump(self, mode: str = "python") -> dict[str, Any]:
        return self.data


class FakeWorkflow:
    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self.responses = responses
        self.questions: list[str] = []

    async def ask(self, question: str) -> FakeResult:
        self.questions.append(question)
        if not self.responses:
            raise AssertionError("Fake workflow has no response left.")
        return FakeResult(self.responses.pop(0))


def clarification_response() -> dict[str, Any]:
    return {
        "answer": "I need more information.",
        "citations": [],
        "insufficient_evidence": True,
        "retrieved_count": 0,
        "model": "test-model",
        "intent": "unclear",
        "search_query": "",
        "retrieval_attempts": 1,
        "evidence_confidence": 0.0,
        "workflow_steps": ["analyze_query"],
        "escalation_required": True,
        "escalation_reason": "The student's question needs clarification.",
    }


def review_response() -> dict[str, Any]:
    return {
        "answer": "There is insufficient verified evidence.",
        "citations": [],
        "insufficient_evidence": True,
        "retrieved_count": 0,
        "model": "test-model",
        "intent": "policy_information",
        "search_query": "school policy",
        "retrieval_attempts": 1,
        "evidence_confidence": 0.0,
        "workflow_steps": ["analyze_query", "finalize_insufficient"],
        "escalation_required": True,
        "escalation_reason": "The result requires administrator review.",
    }


def completed_response() -> dict[str, Any]:
    return {
        "answer": "The clarified question has been processed.",
        "citations": [],
        "insufficient_evidence": False,
        "retrieved_count": 1,
        "model": "test-model",
        "intent": "policy_information",
        "search_query": "examination policy",
        "retrieval_attempts": 1,
        "evidence_confidence": 0.9,
        "workflow_steps": ["analyze_query", "generate_answer"],
        "escalation_required": False,
        "escalation_reason": None,
    }


@pytest.mark.asyncio
async def test_student_clarification_pauses_and_resumes(tmp_path: Path) -> None:
    workflow = FakeWorkflow([clarification_response(), completed_response()])
    manager = HumanInTheLoopManager(
        workflow=workflow,  # type: ignore[arg-type]
        database_path=str(tmp_path / "hitl.sqlite"),
    )

    await manager.open()
    try:
        run_id = await manager.start("Can I apply?")
        pending = await manager.get_run(run_id)

        assert pending["status"] == "pending_clarification"
        assert pending["pending_action"]["type"] == "clarification"  # type: ignore[index]

        result = await manager.resume(
            run_id,
            "clarification",
            {"clarification": "Can I apply for the examination?"},
        )

        assert result["status"] == "completed"
        assert result["question"] == "Can I apply for the examination?"
        assert workflow.questions == [
            "Can I apply?",
            "Can I apply for the examination?",
        ]
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_administrator_review_pauses_and_records_decision(
    tmp_path: Path,
) -> None:
    workflow = FakeWorkflow([review_response()])
    manager = HumanInTheLoopManager(
        workflow=workflow,  # type: ignore[arg-type]
        database_path=str(tmp_path / "review.sqlite"),
    )

    await manager.open()
    try:
        run_id = await manager.start("What is the school examination policy?")
        pending = await manager.get_run(run_id)

        assert pending["status"] == "pending_admin_review"
        assert pending["pending_action"]["type"] == "administrator_review"  # type: ignore[index]

        original_response = pending["response"]

        result = await manager.resume(
            run_id,
            "administrator_review",
            {"decision": "acknowledge", "notes": "Reviewed by administrator."},
        )

        assert result["status"] == "completed"
        assert result["review_decision"] == {
            "decision": "acknowledge",
            "notes": "Reviewed by administrator.",
        }
        assert result["response"] == original_response
        assert result["response"]["insufficient_evidence"] is True  # type: ignore[index]
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_pending_run_survives_manager_restart(tmp_path: Path) -> None:
    database_path = str(tmp_path / "durable.sqlite")
    first_workflow = FakeWorkflow([clarification_response()])
    first_manager = HumanInTheLoopManager(
        workflow=first_workflow,  # type: ignore[arg-type]
        database_path=database_path,
    )

    await first_manager.open()
    run_id = await first_manager.start("Can I get permission?")
    first_state = await first_manager.get_run(run_id)

    assert first_state["status"] == "pending_clarification"
    await first_manager.close()

    second_workflow = FakeWorkflow([completed_response()])
    second_manager = HumanInTheLoopManager(
        workflow=second_workflow,  # type: ignore[arg-type]
        database_path=database_path,
    )

    await second_manager.open()
    try:
        recovered = await second_manager.get_run(run_id)

        assert recovered["status"] == "pending_clarification"
        assert recovered["question"] == "Can I get permission?"

        resumed = await second_manager.resume(
            run_id,
            "clarification",
            {"clarification": "Can I get permission to sit the examination?"},
        )

        assert resumed["status"] == "completed"
        assert second_workflow.questions == ["Can I get permission to sit the examination?"]
    finally:
        await second_manager.close()


@pytest.mark.asyncio
async def test_independent_runs_keep_separate_state(tmp_path: Path) -> None:
    workflow = FakeWorkflow([completed_response(), completed_response()])
    manager = HumanInTheLoopManager(
        workflow=workflow,  # type: ignore[arg-type]
        database_path=str(tmp_path / "independent.sqlite"),
    )

    await manager.open()
    try:
        first_id = await manager.start("First student question?")
        second_id = await manager.start("Second student question?")

        assert first_id != second_id

        first = await manager.get_run(first_id)
        second = await manager.get_run(second_id)

        assert first["question"] == "First student question?"
        assert second["question"] == "Second student question?"
        assert first["status"] == "completed"
        assert second["status"] == "completed"
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_missing_run_id_raises_key_error(tmp_path: Path) -> None:
    manager = HumanInTheLoopManager(
        workflow=FakeWorkflow([]),  # type: ignore[arg-type]
        database_path=str(tmp_path / "missing.sqlite"),
    )

    await manager.open()
    try:
        with pytest.raises(KeyError, match="Workflow run was not found"):
            await manager.get_run("missing-run-id")
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_wrong_resume_action_is_rejected(tmp_path: Path) -> None:
    workflow = FakeWorkflow([clarification_response()])
    manager = HumanInTheLoopManager(
        workflow=workflow,  # type: ignore[arg-type]
        database_path=str(tmp_path / "wrong-action.sqlite"),
    )

    await manager.open()
    try:
        run_id = await manager.start("Can I apply?")

        with pytest.raises(ValueError, match="not waiting for administrator_review"):
            await manager.resume(
                run_id,
                "administrator_review",
                {"decision": "acknowledge"},
            )

        state = await manager.get_run(run_id)
        assert state["status"] == "pending_clarification"
    finally:
        await manager.close()
