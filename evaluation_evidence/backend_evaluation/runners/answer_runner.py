# evaluation_evidence/backend_evaluation/runners/answer_runner.py
"""Execution runner for the answer-quality benchmark."""

from pathlib import Path
from typing import Any

from app.evaluation.dataset import AnswerBenchmarkCase
from app.evaluation.evaluators.answer import evaluate_answer_case
from app.evaluation.reporting import build_report


async def run_answer_evaluation(
    rag_service: Any,
    cases: list[AnswerBenchmarkCase],
    document_files: dict[str, str],
    split: str,
    judge: Any | None = None,
) -> dict[str, Any]:
    """Run retrieval plus grounded generation and score facts, citations and abstention."""

    filename_to_id = {Path(name).name.casefold(): doc_id for doc_id, name in document_files.items()}
    results: list[dict[str, Any]] = []
    for case in cases:
        candidates = rag_service.vector_store.search(
            case.user_question,
            top_k=rag_service.top_k,
        )
        evidence = [
            chunk for chunk in candidates
            if chunk.similarity >= rag_service.minimum_similarity
        ]
        response = await rag_service.answer_from_evidence(case.user_question, evidence)
        cited_pages: list[str] = []
        for citation in response.citations:
            doc_id = filename_to_id.get(Path(citation.source_file or "").name.casefold())
            if doc_id and citation.page_number is not None:
                cited_pages.append(f"{doc_id}:p{citation.page_number}")
        metrics = evaluate_answer_case(
            case,
            response.answer,
            response.insufficient_evidence,
            cited_pages,
        )
        judged = None
        if judge is not None:
            judged = await judge.judge(
                case.user_question,
                case.reference_answer,
                case.required_facts,
                response.answer,
                [chunk.content for chunk in evidence],
            )
            citation_quality = (
                metrics["citation_precision"] + metrics["citation_recall"]
            ) / 2 * 4
            metrics.update(
                {
                    "llm_correctness": float(judged.correctness),
                    "llm_faithfulness": float(judged.faithfulness),
                    "llm_relevancy": float(judged.relevancy),
                    "llm_completeness": float(judged.completeness),
                    "citation_quality_0_4": citation_quality,
                    "composite_score_0_4": (
                        judged.correctness * 0.25
                        + judged.faithfulness * 0.25
                        + judged.relevancy * 0.15
                        + judged.completeness * 0.20
                        + citation_quality * 0.15
                    ),
                }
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
                    "llm_judge_rationale": (
                        judged.rationale if judged is not None else None
                    ),
                    "unsupported_claims": (
                        judged.unsupported_claims if judged is not None else []
                    ),
                    "review_required": judge is None,
                },
                "notes": (
                    "LLM rubric scores are model-assisted and require human adjudication."
                    if judge is not None
                    else "Lexical fact coverage is a screening metric. Semantic correctness "
                    "and faithfulness require human or optional LLM adjudication."
                ),
            }
        )
    return build_report(
        "answer_quality",
        split,
        results,
        {
            "model": rag_service.model_name,
            "semantic_judging": "llm_judge" if judge is not None else "not_run",
            "score_interpretation": "screening metrics; LLM scores require human adjudication",
        },
    )
