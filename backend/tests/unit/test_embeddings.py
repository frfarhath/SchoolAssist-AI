# backend/tests/unit/test_embeddings.py

from app.embeddings.provider import SentenceTransformerEmbeddingProvider


def test_embedding_provider_rejects_empty_model_name() -> None:
    import pytest

    with pytest.raises(ValueError):
        SentenceTransformerEmbeddingProvider("")


def test_embedding_provider_generates_normalized_vectors() -> None:
    provider = SentenceTransformerEmbeddingProvider("sentence-transformers/all-MiniLM-L6-v2")

    vectors = provider.embed_documents(["Student examination policy", "School scholarship policy"])

    assert len(vectors) == 2
    assert all(len(vector) > 0 for vector in vectors)
    assert all(
        abs(sum(value * value for value in vector) ** 0.5 - 1.0) < 0.01 for vector in vectors
    )


def test_embedding_provider_generates_query_vector() -> None:
    provider = SentenceTransformerEmbeddingProvider("sentence-transformers/all-MiniLM-L6-v2")

    vector = provider.embed_query("What is the examination policy?")

    assert vector
    assert abs(sum(value * value for value in vector) ** 0.5 - 1.0) < 0.01
