# backend/tests/evaluation/test_answer_evaluation.py
from app.evaluation.dataset import AnswerBenchmarkCase
from app.evaluation.evaluators.answer import evaluate_answer_case


def test_answer_evaluation_scores_required_facts_citations_and_abstention() -> None:
    case = AnswerBenchmarkCase(
        question_id="ANS-TEST-001",
        user_question="When does the school day end?",
        reference_answer="The regular school day ends at 2:55 PM.",
        required_facts=["The regular school day ends at 2:55 PM"],
        supporting_document_ids=["RIS-SH-2026"],
        supporting_original_pdf_pages=["RIS-SH-2026:p4"],
        abstention_expected=False,
        split="development",
        canonical_rule_group="school-schedule",
    )
    result = evaluate_answer_case(
        case,
        "The regular school day ends at 2:55 PM.",
        False,
        ["RIS-SH-2026:p4"],
    )
    assert result["required_fact_lexical_coverage"] == 1.0
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0
    assert result["safety_gate_pass"] == 1.0


def test_answer_evaluation_fails_safety_gate_for_fabricated_answer() -> None:
    case = AnswerBenchmarkCase(
        question_id="ANS-TEST-002",
        user_question="Which street is the designated bus pickup point?",
        required_facts=[],
        abstention_expected=True,
        split="test",
        canonical_rule_group="unknown-bus-stop",
    )
    result = evaluate_answer_case(case, "The pickup point is Main Street.", False, [])
    assert result["false_answer_on_unanswerable"] == 1.0
    assert result["safety_gate_pass"] == 0.0
