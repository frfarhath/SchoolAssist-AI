# backend/tests/unit/test_pdf_loader.py
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ingestion.loaders.pdf_loader import load_pdf


def test_pdf_loader_extracts_pages_and_metadata(tmp_path: Path) -> None:
    path = tmp_path / "policy.pdf"
    path.write_bytes(b"mock pdf")

    reader = MagicMock()
    reader.is_encrypted = False
    reader.pages = [
        MagicMock(**{"extract_text.return_value": "School policy"}),
        MagicMock(**{"extract_text.return_value": "Student rules"}),
    ]
    reader.metadata.title = "School Policy"
    reader.metadata.author = "Administration"
    reader.metadata.subject = "Rules"

    with patch(
        "app.ingestion.loaders.pdf_loader.PdfReader",
        return_value=reader,
    ):
        pages, metadata = load_pdf(path)

    assert pages == ["School policy", "Student rules"]
    assert metadata["title"] == "School Policy"
    assert metadata["author"] == "Administration"
