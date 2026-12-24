# backend/tests/evaluation/test_agentic_evaluation.py
from app.evaluation.dataset import WorkflowBenchmarkCase
from app.evaluation.evaluators.agentic import evaluate_agentic_case
from app.schemas.agentic import AgenticRAGResponse


def test_agentic_evaluator_checks_real_graph_transitions() -> None:
    case = WorkflowBenchmarkCase(
        scenario_id="WF-TEST-001",
        user_input="What time does school end?",
        scenario_type="direct_policy_question",
        split="development",
        canonical_rule_group="schedule",
    )
    response = AgenticRAGResponse(
        answer="The school day ends at 2:55 PM.",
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
    result = evaluate_agentic_case(case, response)
    assert result["trace_validity"] == 1.0
    assert result["trace_start_valid"] == 1.0
    assert result["trace_end_valid"] == 1.0
    assert result["abstained"] == 1.0
    assert result["mapping_status"] == "candidate_requires_human_adjudication"


def test_agentic_evaluator_detects_invalid_transition() -> None:
    case = WorkflowBenchmarkCase(
        scenario_id="WF-TEST-002",
        user_input="What time does school end?",
        scenario_type="direct_policy_question",
        split="test",
        canonical_rule_group="schedule",
    )
    response = AgenticRAGResponse(
        answer="Insufficient evidence.",
        citations=[],
        insufficient_evidence=True,
        retrieved_count=0,
        model="test",
        intent="unclear",
        search_query="",
        retrieval_attempts=0,
        evidence_confidence=0.0,
        workflow_steps=["analyze_query", "generate_answer"],
    )
    result = evaluate_agentic_case(case, response)
    assert result["trace_validity"] == 0.0
