# backend/app/embeddings/provider.py

from typing import Any, Protocol, cast


class EmbeddingProvider(Protocol):
    """Interface implemented by document and query embedding providers."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple document passages."""

    def embed_query(self, text: str) -> list[float]:
        """Generate an embedding for a single search query."""


class SentenceTransformerEmbeddingProvider:
    """Sentence Transformers implementation with normalized embeddings."""

    def __init__(self, model_name: str) -> None:
        if not model_name.strip():
            raise ValueError("model_name cannot be empty.")

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "Sentence Transformers is not installed. Install project dependencies."
            ) from exc

        self.model_name = model_name
        self._model: Any = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        vectors = self._model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return cast(list[list[float]], vectors.tolist())

    def embed_query(self, text: str) -> list[float]:
        if not text.strip():
            raise ValueError("Search query cannot be empty.")

        vectors = self._model.encode(
            [text],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return cast(list[float], vectors[0].tolist())
