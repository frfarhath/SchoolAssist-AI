# backend/app/ingestion/pipeline.py
from pathlib import Path

from app.ingestion.exceptions import (
    DocumentExtractionError,
    DocumentIngestionError,
)
from app.ingestion.loaders.docx_loader import load_docx
from app.ingestion.loaders.pdf_loader import load_pdf
from app.ingestion.processors.metadata_extractor import extract_metadata
from app.ingestion.processors.text_cleaner import clean_pages
from app.ingestion.schemas.document import (
    ExtractedPage,
    IngestionResult,
)
from app.ingestion.validators.document_validator import validate_document


class DocumentIngestionPipeline:
    """Validate, extract, clean, and describe school documents."""

    def ingest(
        self,
        file_path: str | Path,
        known_hashes: set[str] | None = None,
    ) -> IngestionResult:
        path = Path(file_path)

        try:
            validate_document(path)

            extension = path.suffix.lower()

            if extension == ".pdf":
                raw_pages, loader_metadata = load_pdf(path)
                page_count = len(raw_pages)

            elif extension == ".docx":
                raw_pages, loader_metadata = load_docx(path)
                page_count = None

            else:
                raise DocumentExtractionError(f"No loader available for {extension}")

            metadata = extract_metadata(
                path,
                loader_metadata,
                page_count,
            )

            if known_hashes and metadata.content_hash in known_hashes:
                return IngestionResult(
                    status="duplicate",
                    metadata=metadata,
                    is_duplicate=True,
                    warnings=["Document content matches an existing document."],
                )

            cleaned_pages = clean_pages(raw_pages)

            if not any(cleaned_pages):
                return IngestionResult(
                    status="failed",
                    metadata=metadata,
                    errors=[
                        "No extractable text found. The document may be scanned or image-only."
                    ],
                    warnings=["OCR processing is not included in this ingestion phase."],
                )

            pages = [
                ExtractedPage(
                    page_number=index + 1,
                    text=text,
                )
                for index, text in enumerate(cleaned_pages)
                if text
            ]

            extracted_text = "\n\n".join(page.text for page in pages)

            return IngestionResult(
                status="success",
                metadata=metadata,
                pages=pages,
                extracted_text=extracted_text,
            )

        except DocumentIngestionError as exc:
            return IngestionResult(
                status="failed",
                errors=[str(exc)],
            )

        except Exception as exc:
            return IngestionResult(
                status="failed",
                errors=[f"Unexpected ingestion error: {exc}"],
            )


def ingest_document(
    file_path: str | Path,
    known_hashes: set[str] | None = None,
) -> IngestionResult:
    """Convenience function for document ingestion."""

    return DocumentIngestionPipeline().ingest(
        file_path,
        known_hashes,
    )
