"""Execution runner for the answer-quality benchmark."""

from typing import Any

from app.evaluation.dataset import AnswerBenchmarkCase
from app.evaluation.evaluators.answer import evaluate_answer_case
from app.evaluation.reporting import build_report


async def run_answer_evaluation(
    rag_service: Any,
    cases: list[AnswerBenchmarkCase],
    document_files: dict[str, str],
    split: str,
) -> dict[str, Any]:
    """Run the baseline RAG service and score facts, citations and abstention."""

    filename_to_id = {name.casefold(): doc_id for doc_id, name in document_files.items()}
    results: list[dict[str, Any]] = []
    for case in cases:
        response = await rag_service.ask(case.user_question)
        cited_pages: list[str] = []
        for citation in response.citations:
            doc_id = filename_to_id.get((citation.source_file or "").casefold())
            if doc_id and citation.page_number is not None:
                cited_pages.append(f"{doc_id}:p{citation.page_number}")
        metrics = evaluate_answer_case(
            case,
            response.answer,
            response.insufficient_evidence,
            cited_pages,
        )
        numeric = {
            key: value for key, value in metrics.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
        results.append(
            {
                "case_id": case.question_id,
                "status": "completed",
                "metrics": numeric,
                "details": {
                    "cited_page_ids": cited_pages,
                    "answer": response.answer,
                    "expected_abstention": case.abstention_expected,
                    "actual_abstention": response.insufficient_evidence,
                    "reference_answer": case.reference_answer,
                    "required_facts": case.required_facts,
                    "review_required": True,
                },
                "notes": (
                    "Lexical fact coverage is a screening metric. Human/LLM adjudication "
                    "is required for semantic correctness and faithfulness."
                ),
            }
        )
    return build_report(
        "answer_quality",
        split,
        results,
        {
            "model": rag_service.model_name,
            "semantic_judging": "not_run",
            "score_interpretation": "deterministic screening metrics, not a semantic quality claim",
        },
    )
