# backend/app/ingestion/validators/document_validator.py
from pathlib import Path

from app.ingestion.exceptions import DocumentValidationError

SUPPORTED_FORMATS = {".pdf", ".docx"}
MAX_DOCUMENT_SIZE_BYTES = 25 * 1024 * 1024


def validate_document(path: Path) -> None:
    """Validate document existence, format, and file size."""

    if not path.exists():
        raise DocumentValidationError(f"Document does not exist: {path.name}")

    if not path.is_file():
        raise DocumentValidationError("The supplied path is not a file.")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise DocumentValidationError(f"Unsupported document format: {path.suffix or 'unknown'}")

    file_size = path.stat().st_size

    if file_size == 0:
        raise DocumentValidationError("Document is empty.")

    if file_size > MAX_DOCUMENT_SIZE_BYTES:
        raise DocumentValidationError("Document exceeds the maximum allowed size of 25 MB.")
