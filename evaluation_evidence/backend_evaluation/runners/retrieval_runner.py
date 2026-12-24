# evaluation_evidence/backend_evaluation/runners/retrieval_runner.py
"""Execution runner for the source-page retrieval benchmark."""

from typing import Any

from app.evaluation.dataset import RetrievalBenchmarkCase
from app.evaluation.evaluators.retrieval import evaluate_retrieval_case
from app.evaluation.reporting import build_report
from app.schemas.chunk import RetrievedChunk


def run_retrieval_evaluation(
    vector_store: Any,
    cases: list[RetrievalBenchmarkCase],
    document_files: dict[str, str],
    split: str,
    top_k: int = 5,
) -> dict[str, Any]:
    """Search the live vector store and evaluate document/page evidence."""

    results: list[dict[str, Any]] = []
    for case in cases:
        chunks: list[RetrievedChunk] = vector_store.search(case.question, top_k=top_k)
        metrics = evaluate_retrieval_case(case, chunks, document_files, k=top_k)
        results.append(
            {
                "case_id": case.question_id,
                "status": "completed",
                "metrics": {
                    key: value for key, value in metrics.items()
                    if isinstance(value, (int, float))
                },
                "details": {
                    key: value for key, value in metrics.items()
                    if not isinstance(value, (int, float))
                },
                "notes": metrics.get("notes", ""),
            }
        )
    return build_report(
        "retrieval",
        split,
        results,
        {
            "top_k": top_k,
            "relevance_unit": "unique original PDF page",
            "document_mapping": "document_register.csv source_pdf -> document_id",
        },
    )
