"""Execution runner for candidate Agentic RAG workflow scenarios."""

from typing import Any

from app.evaluation.dataset import WorkflowBenchmarkCase
from app.evaluation.evaluators.agentic import evaluate_agentic_case
from app.evaluation.reporting import build_report


async def run_agentic_evaluation(
    workflow: Any,
    cases: list[WorkflowBenchmarkCase],
    split: str,
) -> dict[str, Any]:
    """Run scenarios and validate the observable trace against actual graph edges."""

    results: list[dict[str, Any]] = []
    for case in cases:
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
        results.append(
            {
                "case_id": case.scenario_id,
                "status": "completed",
                "metrics": numeric,
                "details": details,
                "notes": metrics["notes"],
            }
        )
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
        },
    )
