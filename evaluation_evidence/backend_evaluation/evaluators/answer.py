# evaluation_evidence/backend_evaluation/evaluators/answer.py
"""Deterministic answer-quality proxies and citation checks."""

from typing import Any

from app.evaluation.dataset import AnswerBenchmarkCase
from app.evaluation.metrics import abstention_metrics, citation_page_metrics, fact_coverage


def evaluate_answer_case(
    case: AnswerBenchmarkCase,
    answer: str,
    insufficient_evidence: bool,
    cited_page_ids: list[str],
) -> dict[str, Any]:
    """Score required-fact coverage, source citations and safe abstention."""

    facts = fact_coverage(case.required_facts, answer)
    citations = citation_page_metrics(case.supporting_original_pdf_pages, cited_page_ids)
    abstention = abstention_metrics(case.abstention_expected, insufficient_evidence)
    return {
        "required_fact_lexical_coverage": facts if case.required_facts else None,
        **citations,
        **abstention,
        "answer_relevancy_review_required": 1.0,
        "semantic_faithfulness_review_required": 1.0,
        "reference_answer": case.reference_answer,
    }
