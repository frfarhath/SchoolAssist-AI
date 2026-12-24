# backend/tests/unit/test_document_processing.py
from pathlib import Path

import pytest

from app.ingestion.exceptions import DocumentValidationError
from app.ingestion.processors.metadata_extractor import calculate_sha256
from app.ingestion.processors.text_cleaner import clean_pages, clean_text
from app.ingestion.validators.document_validator import validate_document


def test_clean_text_normalizes_whitespace() -> None:
    result = clean_text("  School   Policy  \r\n\r\n  Student Rules  ")

    assert result == "School Policy\n\nStudent Rules"


def test_clean_text_removes_null_bytes() -> None:
    assert clean_text("School\x00Policy") == "SchoolPolicy"


def test_clean_pages_preserves_page_boundaries() -> None:
    assert clean_pages([" Page 1 ", " Page 2 "]) == [
        "Page 1",
        "Page 2",
    ]


def test_sha256_is_consistent(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.docx"
    file_path.write_bytes(b"sample content")

    assert calculate_sha256(file_path) == calculate_sha256(file_path)


def test_missing_document_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(DocumentValidationError):
        validate_document(tmp_path / "missing.pdf")


def test_unsupported_format_is_rejected(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Some content", encoding="utf-8")

    with pytest.raises(DocumentValidationError):
        validate_document(file_path)


def test_empty_document_is_rejected(tmp_path: Path) -> None:
    file_path = tmp_path / "empty.pdf"
    file_path.write_bytes(b"")

    with pytest.raises(DocumentValidationError):
        validate_document(file_path)
