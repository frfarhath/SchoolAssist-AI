# backend/tests/evaluation/test_application_evaluation.py
from app.evaluation.dataset import ApplicationBenchmarkCase
from app.evaluation.evaluators.application import evaluate_application_case
from app.evaluation.runners.application_runner import run_application_evaluation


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


def test_unexecuted_application_cases_are_not_counted_as_failures() -> None:
    case = ApplicationBenchmarkCase(
        scenario_id="APP-TEST-003",
        description="Anonymous history access is rejected.",
        method="GET",
        path="/api/v1/history",
        authenticated=False,
        expected_status_codes=[401],
        security_property="authentication_required",
    )
    report = run_application_evaluation([case], {})
    assert report["completed_cases"] == 0
    assert report["metrics"] == {}
    assert report["cases"][0]["status"] == "not_executed"
