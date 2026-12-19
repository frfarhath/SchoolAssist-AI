"""Runner for API security observations collected by integration tests."""

from typing import Any

from app.evaluation.dataset import ApplicationBenchmarkCase
from app.evaluation.evaluators.application import evaluate_application_case
from app.evaluation.reporting import build_report


def run_application_evaluation(
    cases: list[ApplicationBenchmarkCase],
    observations: dict[str, int],
    split: str = "all",
) -> dict[str, Any]:
    """Score externally captured HTTP statuses; this runner never calls live APIs."""

    results: list[dict[str, Any]] = []
    for case in cases:
        observed = observations.get(case.scenario_id)
        metrics = evaluate_application_case(case, observed)
        numeric_metrics = (
            {
                key: value for key, value in metrics.items()
                if isinstance(value, (int, float)) and not isinstance(value, bool)
            }
            if observed is not None
            else {}
        )
        results.append(
            {
                "case_id": case.scenario_id,
                "status": "completed" if observed is not None else "not_executed",
                "metrics": numeric_metrics,
                "details": {
                    "description": case.description,
                    "method": case.method,
                    "path": case.path,
                    "role": case.role,
                    "security_property": case.security_property,
                    "expected_status_codes": case.expected_status_codes,
                    "observed_status": observed,
                },
                "notes": (
                    metrics["notes"]
                    if observed is not None
                    else "No observed HTTP status; this scenario was not executed."
                ),
            }
        )
    return build_report(
        "application_security",
        split,
        results,
        {"execution_mode": "observed_http_statuses_only"},
    )
