# backend/tests/integration/test_document_ingestion.py
from pathlib import Path

from docx import Document

from app.ingestion.pipeline import DocumentIngestionPipeline


def create_docx(path: Path) -> None:
    document = Document()
    document.core_properties.title = "Student Handbook"
    document.core_properties.author = "School Administration"

    document.add_heading("Student Handbook", level=1)
    document.add_paragraph("Students must follow the official school rules.")

    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Policy"
    table.rows[0].cells[1].text = "Requirement"

    document.save(path)


def test_docx_ingestion_extracts_content(tmp_path: Path) -> None:
    path = tmp_path / "student_handbook.docx"
    create_docx(path)

    result = DocumentIngestionPipeline().ingest(path)

    assert result.status == "success"
    assert result.metadata is not None
    assert result.metadata.title == "Student Handbook"
    assert result.metadata.author == "School Administration"
    assert "official school rules" in result.extracted_text
    assert "Policy | Requirement" in result.extracted_text


def test_duplicate_docx_is_detected(tmp_path: Path) -> None:
    path = tmp_path / "student_handbook.docx"
    create_docx(path)

    first_result = DocumentIngestionPipeline().ingest(path)

    assert first_result.metadata is not None

    second_result = DocumentIngestionPipeline().ingest(
        path,
        known_hashes={first_result.metadata.content_hash},
    )

    assert second_result.status == "duplicate"
    assert second_result.is_duplicate is True


def test_invalid_docx_returns_failed_result(tmp_path: Path) -> None:
    path = tmp_path / "invalid.docx"
    path.write_bytes(b"not a valid docx")

    result = DocumentIngestionPipeline().ingest(path)

    assert result.status == "failed"
    assert result.errors
