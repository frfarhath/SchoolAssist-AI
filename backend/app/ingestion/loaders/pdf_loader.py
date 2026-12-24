# backend/app/ingestion/loaders/pdf_loader.py
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from app.ingestion.exceptions import DocumentExtractionError


def load_pdf(path: Path) -> tuple[list[str], dict[str, Any]]:
    """Extract text and metadata from a PDF document."""

    try:
        reader = PdfReader(str(path), strict=False)

        if reader.is_encrypted:
            try:
                result = reader.decrypt("")
            except Exception as exc:
                raise DocumentExtractionError("The PDF is encrypted and cannot be opened.") from exc

            if not result:
                raise DocumentExtractionError("The PDF is password protected.")

        pages = [page.extract_text() or "" for page in reader.pages]

        raw_metadata = reader.metadata

        metadata: dict[str, Any] = {}

        if raw_metadata:
            metadata = {
                "title": raw_metadata.title,
                "author": raw_metadata.author,
                "subject": raw_metadata.subject,
            }

        return pages, metadata

    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError(f"Failed to extract PDF content: {exc}") from exc
