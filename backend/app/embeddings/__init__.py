# backend/app/embeddings/__init__.py

from app.embeddings.provider import (
    EmbeddingProvider,
    SentenceTransformerEmbeddingProvider,
)

__all__ = ["EmbeddingProvider", "SentenceTransformerEmbeddingProvider"]
