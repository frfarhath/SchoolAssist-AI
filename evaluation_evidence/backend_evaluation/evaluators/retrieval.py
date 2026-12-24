# evaluation_evidence/backend_evaluation/evaluators/retrieval.py
"""Page- and evidence-level retrieval evaluation."""

import csv
from pathlib import Path
from typing import Any

from app.evaluation.dataset import RetrievalBenchmarkCase
from app.evaluation.metrics import evidence_overlap, page_retrieval_metrics
from app.schemas.chunk import RetrievedChunk


def load_document_register(path: str | Path) -> dict[str, str]:
    """Map stable RIS document IDs to the exact uploaded PDF filename."""

    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        mapping = {
            row["document_id"]: Path(row["source_pdf"]).name
            for row in rows
            if row.get("document_id") and row.get("source_pdf")
        }
    if not mapping:
        raise ValueError(f"No document mappings found in {path}")
    return mapping


def evaluate_retrieval_case(
    case: RetrievalBenchmarkCase,
    chunks: list[RetrievedChunk],
    document_files: dict[str, str],
    k: int = 5,
) -> dict[str, Any]:
    """Score unique source pages and text overlap, never unstable chunk IDs."""

    filename_to_id = {
        Path(filename).name.casefold(): doc_id
        for doc_id, filename in document_files.items()
    }
    page_text: dict[str, list[str]] = {}
    ranked_pages: list[str] = []
    for chunk in chunks:
        filename = Path(chunk.source_file or "").name.casefold()
        document_id = filename_to_id.get(filename)
        if document_id is None or chunk.page_number is None:
            continue
        page_id = f"{document_id}:p{chunk.page_number}"
        page_text.setdefault(page_id, []).append(chunk.content)
        if page_id not in ranked_pages:
            ranked_pages.append(page_id)

    expected_pages = list(case.expected_original_pdf_pages)
    retrieval = page_retrieval_metrics(expected_pages, ranked_pages, k=k)
    passage_scores: list[float] = []
    for passage in case.expected_relevant_passages:
        page_id = f"{passage.document_id}:p{passage.original_pdf_page}"
        actual_text = "\n".join(page_text.get(page_id, []))
        passage_scores.append(evidence_overlap(passage.supporting_evidence, actual_text))

    evidence_coverage = (
        sum(score >= 0.10 for score in passage_scores) / len(passage_scores)
        if passage_scores
        else None
    )
    return {
        **retrieval,
        "evidence_coverage": evidence_coverage,
        "abstention_expected": float(case.abstention_expected),
        "retrieved_page_ids": ranked_pages[:k],
        "retrieved_document_ids": list(
            dict.fromkeys(page.split(":p", 1)[0] for page in ranked_pages)
        ),
        "passage_overlap": passage_scores,
        "notes": (
            "No gold page is defined; retrieval metrics are excluded and abstention "
            "is assessed separately."
            if not expected_pages
            else ""
        ),
    }
