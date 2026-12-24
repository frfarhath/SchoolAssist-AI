# backend/app/ingestion/loaders/docx_loader.py
from pathlib import Path
from typing import Any

from docx import Document

from app.ingestion.exceptions import DocumentExtractionError


def load_docx(path: Path) -> tuple[list[str], dict[str, Any]]:
    """Extract paragraphs, tables, and core properties from DOCX."""

    try:
        document = Document(str(path))

        sections: list[str] = []

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                sections.append(paragraph.text)

        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]

                if any(cells):
                    sections.append(" | ".join(cells))

        properties = document.core_properties

        metadata: dict[str, Any] = {
            "title": properties.title or None,
            "author": properties.author or None,
            "subject": properties.subject or None,
        }

        if properties.created:
            metadata["created"] = properties.created.isoformat()

        if properties.modified:
            metadata["modified"] = properties.modified.isoformat()

        return ["\n".join(sections)], metadata

    except Exception as exc:
        raise DocumentExtractionError(f"Failed to extract DOCX content: {exc}") from exc
