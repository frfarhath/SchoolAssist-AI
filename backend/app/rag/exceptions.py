# backend/app/rag/exceptions.py


class RAGError(Exception):
    """Base exception for retrieval-augmented generation."""


class AnswerGenerationError(RAGError):
    """Raised when the LLM cannot produce a valid answer."""


class RAGConfigurationError(RAGError):
    """Raised when RAG dependencies are not configured."""
