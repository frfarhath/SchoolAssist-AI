# backend/app/ingestion/exceptions.py
class DocumentIngestionError(Exception):
    """Base exception for document ingestion failures."""


class DocumentValidationError(DocumentIngestionError):
    """Raised when a document fails validation."""


class DocumentExtractionError(DocumentIngestionError):
    """Raised when document text cannot be extracted."""
