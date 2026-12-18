# backend/app/vectorstore/factory.py

from app.core.config import get_settings
from app.embeddings.provider import SentenceTransformerEmbeddingProvider
from app.vectorstore.store import ChromaVectorStore


def create_vector_store() -> ChromaVectorStore:
    """Create the configured persistent vector store."""

    settings = get_settings()
    embedding_provider = SentenceTransformerEmbeddingProvider(
        model_name=settings.embedding_model_name
    )

    return ChromaVectorStore(
        persist_directory=settings.chroma_persist_directory,
        embedding_provider=embedding_provider,
    )
