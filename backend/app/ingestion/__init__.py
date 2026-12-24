# backend/app/ingestion/__init__.py
from app.ingestion.pipeline import (
    DocumentIngestionPipeline,
    ingest_document,
)

__all__ = [
    "DocumentIngestionPipeline",
    "ingest_document",
]
