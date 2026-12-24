# evaluation_evidence/backend_evaluation/runner.py
# backend/app/evaluation/runner.py

"""Offline evaluation execution and JSON report generation."""

import json
from pathlib import Path
from typing import Any

from app.evaluation.dataset import EvaluationDataset
from app.evaluation.metrics import aggregate_metrics, answer_metrics, retrieval_metrics
from app.rag.service import RAGService


def load_dataset(dataset_path: str | Path) -> EvaluationDataset:
    """Load and validate a JSON evaluation dataset."""

    path = Path(dataset_path)

    if not path.is_file():
        raise FileNotFoundError(f"Evaluation dataset not found: {path}")

    return EvaluationDataset.model_validate_json(path.read_text(encoding="utf-8"))


def evaluate_case(
    expected_ids: list[str],
    retrieved_ids: list[str],
    cited_ids: list[str],
    expected_insufficient_evidence: bool,
    actual_insufficient_evidence: bool,
    expected_answer_keywords: list[str] | None = None,
    answer: str = "",
    retrieval_k: int | None = None,
) -> dict[str, Any]:
    """Calculate deterministic retrieval and answer metrics for one case."""

    retrieval = (
        retrieval_metrics(expected_ids, retrieved_ids, k=retrieval_k)
        if expected_ids
        else {
            "precision_at_k": 0.0,
            "recall_at_k": 0.0,
            "hit_rate_at_k": 0.0,
            "mrr": 0.0,
        }
    )

    answer_result = answer_metrics(
        retrieved_ids,
        cited_ids,
        expected_insufficient_evidence,
        actual_insufficient_evidence,
    )

    keywords = expected_answer_keywords or []
    normalized_answer = answer.casefold()
    keyword_coverage = (
        sum(keyword.casefold() in normalized_answer for keyword in keywords) / len(keywords)
        if keywords
        else 0.0
    )

    return {
        **retrieval,
        **answer_result,
        "answer_keyword_coverage": keyword_coverage,
    }


def create_report(
    dataset: EvaluationDataset,
    case_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a machine-readable report with aggregate and per-case results."""

    if len(case_results) != len(dataset.cases):
        raise ValueError("Every dataset case must have exactly one result.")

    return {
        "dataset": dataset.name,
        "dataset_version": dataset.version,
        "total_cases": len(case_results),
        "metrics": aggregate_metrics(case_results),
        "cases": [
            {"case_id": case.case_id, **result}
            for case, result in zip(dataset.cases, case_results, strict=True)
        ],
    }


def save_report(report: dict[str, Any], output_path: str | Path) -> Path:
    """Save a JSON evaluation report and return its destination."""

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    return destination


async def run_evaluation(
    service: RAGService,
    dataset: EvaluationDataset,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Execute every dataset case through the existing RAG service."""

    case_results: list[dict[str, Any]] = []

    for case in dataset.cases:
        retrieved = service.vector_store.search(
            case.question,
            top_k=service.top_k,
        )

        evidence = [chunk for chunk in retrieved if chunk.similarity >= service.minimum_similarity]

        response = await service.answer_from_evidence(
            case.question,
            evidence,
        )

        retrieved_ids = [chunk.chunk_id for chunk in evidence]
        cited_ids = [citation.chunk_id for citation in response.citations]

        metrics = evaluate_case(
            expected_ids=case.expected_relevant_chunk_ids,
            retrieved_ids=retrieved_ids,
            cited_ids=cited_ids,
            expected_insufficient_evidence=case.expected_insufficient_evidence,
            actual_insufficient_evidence=response.insufficient_evidence,
            expected_answer_keywords=case.expected_answer_keywords,
            answer=response.answer,
            retrieval_k=service.top_k,
        )

        case_results.append(
            {
                **metrics,
                "retrieved_chunk_ids": retrieved_ids,
                "cited_chunk_ids": cited_ids,
                "actual_insufficient_evidence": response.insufficient_evidence,
            }
        )

    report = create_report(dataset, case_results)

    if output_path is not None:
        save_report(report, output_path)

    return report
