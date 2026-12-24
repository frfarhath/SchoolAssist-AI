# backend/app/ingestion/schemas/document.py
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedPage(BaseModel):
    page_number: int = Field(ge=1)
    text: str


class DocumentMetadata(BaseModel):
    filename: str
    file_format: Literal["pdf", "docx"]
    content_hash: str
    file_size_bytes: int = Field(ge=0)

    title: str | None = None
    author: str | None = None
    subject: str | None = None

    page_count: int | None = Field(default=None, ge=0)

    document_version: str | None = None
    publication_date: str | None = None

    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class IngestionResult(BaseModel):
    status: Literal["success", "duplicate", "failed"]
    metadata: DocumentMetadata | None = None
    pages: list[ExtractedPage] = Field(default_factory=list)
    extracted_text: str = ""
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    is_duplicate: bool = False
