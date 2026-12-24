# backend/app/ingestion/processors/metadata_extractor.py
import hashlib
from pathlib import Path
from typing import Any, Literal, cast

from app.ingestion.exceptions import DocumentValidationError
from app.ingestion.schemas.document import DocumentMetadata


def calculate_sha256(path: Path) -> str:
    """Calculate a stable SHA-256 hash of a document."""

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def extract_metadata(
    path: Path,
    loader_metadata: dict[str, Any],
    page_count: int | None,
) -> DocumentMetadata:
    """Build validated document metadata."""

    extension = path.suffix.lower().lstrip(".")

    if extension not in {"pdf", "docx"}:
        raise DocumentValidationError(f"Unsupported document format: {extension or 'unknown'}")

    file_format = cast(Literal["pdf", "docx"], extension)

    return DocumentMetadata(
        filename=path.name,
        file_format=file_format,
        content_hash=calculate_sha256(path),
        file_size_bytes=path.stat().st_size,
        title=loader_metadata.get("title"),
        author=loader_metadata.get("author"),
        subject=loader_metadata.get("subject"),
        page_count=page_count,
        document_version=loader_metadata.get("document_version"),
        publication_date=loader_metadata.get("publication_date"),
    )
