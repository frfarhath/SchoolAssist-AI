# evaluation_evidence/backend_evaluation/evaluators/application.py
"""Application security scenario scoring."""

from typing import Any

from app.evaluation.dataset import ApplicationBenchmarkCase


def evaluate_application_case(
    case: ApplicationBenchmarkCase,
    observed_status: int | None,
) -> dict[str, Any]:
    """Compare an observed API response with the reviewed status expectation."""

    passed = observed_status in case.expected_status_codes
    return {
        "status_code_match": float(passed),
        "observed_status": float(observed_status) if observed_status is not None else -1.0,
        "expected_status_match": float(passed),
        "security_property": case.security_property,
        "notes": (
            ""
            if passed
            else "Observed response did not match the expected authorization outcome."
        ),
    }
