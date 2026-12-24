# evaluation_evidence/backend_evaluation/evaluators/agentic.py
"""Agentic workflow trace checks based on the actual compiled graph."""

from typing import Any

from app.evaluation.dataset import WorkflowBenchmarkCase
from app.evaluation.metrics import workflow_trace_metrics
from app.schemas.agentic import AgenticRAGResponse

ALLOWED_TRANSITIONS = {
    ("analyze_query", "retrieve_documents"),
    ("analyze_query", "finalize_insufficient"),
    ("retrieve_documents", "evaluate_evidence"),
    ("evaluate_evidence", "generate_answer"),
    ("evaluate_evidence", "rewrite_query"),
    ("evaluate_evidence", "finalize_insufficient"),
    ("rewrite_query", "retrieve_documents"),
    ("generate_answer", "validate_answer"),
}


def evaluate_agentic_case(
    case: WorkflowBenchmarkCase,
    response: AgenticRAGResponse,
) -> dict[str, Any]:
    """Check observed execution and expose candidate expectations for human review."""

    steps = response.workflow_steps
    trace = workflow_trace_metrics(steps, ALLOWED_TRANSITIONS)
    start_valid = float(bool(steps) and steps[0] == "analyze_query")
    end_valid = float(bool(steps) and steps[-1] in {"validate_answer", "finalize_insufficient"})
    return {
        **trace,
        "trace_start_valid": start_valid,
        "trace_end_valid": end_valid,
        "trace_validity": trace["trace_validity"] * start_valid * end_valid,
        "response_completed": 1.0,
        "abstained": float(response.insufficient_evidence),
        "escalation_required": float(response.escalation_required),
        "retrieval_attempts": float(response.retrieval_attempts),
        "mapping_status": "candidate_requires_human_adjudication",
        "scenario_type": case.scenario_type,
        "observed_steps": steps,
        "expected_final_outcome": case.expected_final_outcome,
        "notes": (
            "The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not "
            "claimed until its expectation is mapped to implemented nodes and observable state."
        ),
    }
