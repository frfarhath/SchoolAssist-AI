# evaluation_evidence/backend_evaluation/judges/citation_judge.py
"""Citation validation helpers using stable source-document/page identifiers."""

from pathlib import Path
from typing import Any

from app.evaluation.metrics import citation_page_metrics


def citation_page_ids(
    citations: list[Any],
    document_files: dict[str, str],
) -> list[str]:
    """Convert runtime citations into stable RIS document/page references."""

    filename_to_id = {
        Path(filename).name.casefold(): document_id
        for document_id, filename in document_files.items()
    }
    result: list[str] = []
    for citation in citations:
        source_file = Path(getattr(citation, "source_file", None) or "").name.casefold()
        document_id = filename_to_id.get(source_file)
        page_number = getattr(citation, "page_number", None)
        if document_id and page_number is not None:
            result.append(f"{document_id}:p{page_number}")
    return result


def judge_citations(
    expected_page_ids: list[str],
    cited_page_ids: list[str],
) -> dict[str, float]:
    """Return page-level citation precision and recall."""

    return citation_page_metrics(expected_page_ids, cited_page_ids)
