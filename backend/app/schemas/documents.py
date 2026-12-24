# backend/app/schemas/documents.py
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_format: str
    content_hash: str
    file_size_bytes: int
    title: str | None
    author: str | None
    subject: str | None
    page_count: int | None
    document_version: str | None
    status: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class IngestionJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    status: str
    chunks_indexed: int
    errors: list[Any]
    warnings: list[Any]
    created_at: datetime


class QueryHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    question: str
    answer: dict[str, Any]
    mode: str
    created_at: datetime


class QueryHistoryCreate(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    answer: dict[str, Any]
    mode: str = Field(default="rag", pattern="^(rag|agentic)$")
