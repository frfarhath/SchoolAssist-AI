from app.evaluation.dataset import ApplicationBenchmarkCase
from app.evaluation.evaluators.application import evaluate_application_case


def test_application_evaluator_accepts_expected_authorization_status() -> None:
    case = ApplicationBenchmarkCase(
        scenario_id="APP-TEST-001",
        description="Teacher cannot manage documents.",
        method="GET",
        path="/api/v1/documents",
        role="teacher",
        expected_status_codes=[403],
        security_property="administrator_role_required",
    )
    result = evaluate_application_case(case, 403)
    assert result["status_code_match"] == 1.0


def test_application_evaluator_flags_unexpected_authorization_status() -> None:
    case = ApplicationBenchmarkCase(
        scenario_id="APP-TEST-002",
        description="Anonymous request must be rejected.",
        method="GET",
        path="/api/v1/history",
        authenticated=False,
        expected_status_codes=[401],
        security_property="authentication_required",
    )
    result = evaluate_application_case(case, 200)
    assert result["status_code_match"] == 0.0
