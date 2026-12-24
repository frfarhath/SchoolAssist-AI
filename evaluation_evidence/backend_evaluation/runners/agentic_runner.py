# evaluation_evidence/backend_evaluation/runners/agentic_runner.py
"""Execution runner for resumable Agentic RAG workflow evaluation."""

import json
from pathlib import Path
from typing import Any

from app.evaluation.dataset import WorkflowBenchmarkCase
from app.evaluation.evaluators.agentic import evaluate_agentic_case
from app.evaluation.reporting import build_report


def _save_checkpoint(
    path: Path,
    split: str,
    case_ids: list[str],
    completed: dict[str, dict[str, Any]],
) -> None:
    """Atomically persist completed scenario results."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "evaluation_type": "agentic_workflow",
        "split": split,
        "case_ids": case_ids,
        "completed_cases": completed,
    }
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    temporary.replace(path)


def _load_checkpoint(
    path: Path,
    split: str,
    case_ids: list[str],
) -> dict[str, dict[str, Any]]:
    """Load a checkpoint only when it belongs to this exact benchmark split."""
    if not path.exists():
        return {}

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read agentic checkpoint {path}: {exc}") from exc

    if (
        payload.get("schema_version") != 1
        or payload.get("evaluation_type") != "agentic_workflow"
        or payload.get("split") != split
        or payload.get("case_ids") != case_ids
    ):
        raise ValueError(
            f"Checkpoint {path} does not match the current dataset/split. "
            "Move or delete the checkpoint before starting a fresh run."
        )

    completed = payload.get("completed_cases")
    if not isinstance(completed, dict):
        raise ValueError(f"Invalid completed_cases data in checkpoint: {path}")

    unknown = set(completed) - set(case_ids)
    if unknown:
        raise ValueError(f"Checkpoint contains unknown scenario IDs: {sorted(unknown)}")

    for case_id, result in completed.items():
        if (
            not isinstance(result, dict)
            or result.get("case_id") != case_id
            or result.get("status") != "completed"
        ):
            raise ValueError(f"Invalid checkpoint result for scenario {case_id}")

    return completed


async def run_agentic_evaluation(
    workflow: Any,
    cases: list[WorkflowBenchmarkCase],
    split: str,
    checkpoint_path: Path | None = None,
) -> dict[str, Any]:
    """Run scenarios, saving each completed result for safe restart."""

    case_ids = [case.scenario_id for case in cases]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("Agentic benchmark contains duplicate scenario IDs.")

    completed = (
        _load_checkpoint(checkpoint_path, split, case_ids)
        if checkpoint_path is not None
        else {}
    )
    resumed_count = len(completed)

    for index, case in enumerate(cases, start=1):
        if case.scenario_id in completed:
            print(
                f"[{index}/{len(cases)}] SKIP {case.scenario_id} "
                "(already checkpointed)"
            )
            continue

        print(f"[{index}/{len(cases)}] RUN  {case.scenario_id}")
        response = await workflow.ask(case.user_input)
        metrics = evaluate_agentic_case(case, response)

        numeric = {
            key: value for key, value in metrics.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
        details = {
            key: value for key, value in metrics.items()
            if not isinstance(value, (int, float))
        }

        completed[case.scenario_id] = {
            "case_id": case.scenario_id,
            "status": "completed",
            "metrics": numeric,
            "details": details,
            "notes": metrics["notes"],
        }

        if checkpoint_path is not None:
            _save_checkpoint(checkpoint_path, split, case_ids, completed)

    results = [completed[case_id] for case_id in case_ids]

    return build_report(
        "agentic_workflow",
        split,
        results,
        {
            "implemented_nodes": [
                "analyze_query",
                "retrieve_documents",
                "evaluate_evidence",
                "rewrite_query",
                "generate_answer",
                "validate_answer",
                "finalize_insufficient",
            ],
            "semantic_decision_scoring": "manual_review_required",
            "candidate_scenarios": len(cases),
            "resumed_cases": resumed_count,
            "checkpoint_enabled": checkpoint_path is not None,
        },
    )
