# backend/tests/evaluation/test_agentic_resume.py
import asyncio
import json
from pathlib import Path

import pytest

from app.evaluation.dataset import WorkflowBenchmarkCase
from app.evaluation.runners.agentic_runner import run_agentic_evaluation
from app.schemas.agentic import AgenticRAGResponse


def make_case(scenario_id: str, question: str) -> WorkflowBenchmarkCase:
    return WorkflowBenchmarkCase(
        scenario_id=scenario_id,
        user_input=question,
        scenario_type="direct_policy_question",
        split="development",
        canonical_rule_group=scenario_id,
    )


def make_response() -> AgenticRAGResponse:
    return AgenticRAGResponse(
        answer="Insufficient evidence.",
        citations=[],
        insufficient_evidence=True,
        retrieved_count=0,
        model="test",
        intent="policy_information",
        search_query="school hours",
        retrieval_attempts=1,
        evidence_confidence=0.0,
        workflow_steps=[
            "analyze_query",
            "retrieve_documents",
            "evaluate_evidence",
            "finalize_insufficient",
        ],
    )


class FakeWorkflow:
    def __init__(self, fail_on: str | None = None) -> None:
        self.fail_on = fail_on
        self.calls: list[str] = []

    async def ask(self, user_input: str) -> AgenticRAGResponse:
        self.calls.append(user_input)
        if user_input == self.fail_on:
            raise RuntimeError("Simulated interruption")
        return make_response()


def test_agentic_runner_preserves_completed_case_after_interruption(
    tmp_path: Path,
) -> None:
    cases = [
        make_case("WF-001", "Question one"),
        make_case("WF-002", "Question two"),
    ]
    checkpoint = tmp_path / "agentic.checkpoint.json"

    workflow = FakeWorkflow(fail_on="Question two")
    with pytest.raises(RuntimeError, match="Simulated interruption"):
        asyncio.run(
            run_agentic_evaluation(
                workflow, cases, "development", checkpoint_path=checkpoint
            )
        )

    saved = json.loads(checkpoint.read_text(encoding="utf-8"))
    assert list(saved["completed_cases"]) == ["WF-001"]


def test_agentic_runner_skips_completed_cases_on_resume(tmp_path: Path) -> None:
    cases = [
        make_case("WF-001", "Question one"),
        make_case("WF-002", "Question two"),
    ]
    checkpoint = tmp_path / "agentic.checkpoint.json"

    first = FakeWorkflow(fail_on="Question two")
    with pytest.raises(RuntimeError):
        asyncio.run(
            run_agentic_evaluation(
                first, cases, "development", checkpoint_path=checkpoint
            )
        )

    second = FakeWorkflow()
    report = asyncio.run(
        run_agentic_evaluation(
            second, cases, "development", checkpoint_path=checkpoint
        )
    )

    assert second.calls == ["Question two"]
    assert report["completed_cases"] == 2
    assert report["metadata"]["resumed_cases"] == 1


def test_agentic_runner_rejects_checkpoint_for_different_dataset(
    tmp_path: Path,
) -> None:
    checkpoint = tmp_path / "agentic.checkpoint.json"
    cases = [make_case("WF-001", "Question one")]

    asyncio.run(
        run_agentic_evaluation(
            FakeWorkflow(), cases, "development", checkpoint_path=checkpoint
        )
    )

    with pytest.raises(ValueError, match="does not match"):
        asyncio.run(
            run_agentic_evaluation(
                FakeWorkflow(),
                [make_case("WF-OTHER", "Different question")],
                "development",
                checkpoint_path=checkpoint,
            )
        )
