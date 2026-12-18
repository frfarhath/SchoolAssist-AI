# backend/tests/integration/test_vectorstore.py

from pathlib import Path

import pytest

from app.schemas.chunk import DocumentChunk
from app.vectorstore.store import ChromaVectorStore


class FakeEmbeddingProvider:
    """Small deterministic provider for isolated vector-store tests."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        lowered = text.lower()

        if "exam" in lowered:
            return [1.0, 0.0, 0.0]

        if "scholarship" in lowered:
            return [0.0, 1.0, 0.0]

        return [0.0, 0.0, 1.0]


@pytest.fixture
def vector_store(tmp_path: Path) -> ChromaVectorStore:
    return ChromaVectorStore(
        persist_directory=str(tmp_path / "chroma"),
        embedding_provider=FakeEmbeddingProvider(),
        collection_name="test_school_documents",
    )


def make_chunk(
    chunk_id: str,
    content: str,
    document_hash: str = "hash-1",
    document_id: str = "doc-1",
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id=document_id,
        document_hash=document_hash,
        content=content,
        chunk_index=0,
        page_number=1,
        title="School Policy",
        source_file="policy.pdf",
    )


def test_upsert_and_count(vector_store: ChromaVectorStore) -> None:
    chunks = [
        make_chunk("chunk-1", "Examination rules and assessment policy"),
        make_chunk("chunk-2", "Scholarship eligibility requirements"),
    ]

    assert vector_store.upsert_chunks(chunks) == 2
    assert vector_store.count() == 2


def test_empty_upsert_does_not_change_count(
    vector_store: ChromaVectorStore,
) -> None:
    assert vector_store.upsert_chunks([]) == 0
    assert vector_store.count() == 0


def test_semantic_search_returns_results(
    vector_store: ChromaVectorStore,
) -> None:
    vector_store.upsert_chunks(
        [
            make_chunk("chunk-1", "Examination rules and assessment policy"),
            make_chunk("chunk-2", "Scholarship eligibility requirements"),
        ]
    )

    results = vector_store.search("examination policy", top_k=2)

    assert results
    assert results[0].chunk_id == "chunk-1"
    assert results[0].similarity >= 0.99
    assert results[0].page_number == 1
    assert results[0].source_file == "policy.pdf"


def test_metadata_filter_limits_results(
    vector_store: ChromaVectorStore,
) -> None:
    vector_store.upsert_chunks(
        [
            make_chunk("chunk-1", "Examination rules", "hash-1"),
            make_chunk("chunk-2", "Examination regulations", "hash-2"),
        ]
    )

    results = vector_store.search(
        "examination policy",
        top_k=5,
        where={"document_hash": "hash-2"},
    )

    assert len(results) == 1
    assert results[0].document_hash == "hash-2"


def test_delete_document_removes_its_chunks(
    vector_store: ChromaVectorStore,
) -> None:
    vector_store.upsert_chunks(
        [
            make_chunk("chunk-1", "Examination rules", "hash-1"),
            make_chunk("chunk-2", "Scholarship rules", "hash-2"),
        ]
    )

    vector_store.delete_document("hash-1")

    assert vector_store.count() == 1
    assert (
        vector_store.search(
            "examination policy",
            where={"document_hash": "hash-1"},
        )
        == []
    )


def test_upsert_updates_existing_chunk(
    vector_store: ChromaVectorStore,
) -> None:
    vector_store.upsert_chunks([make_chunk("chunk-1", "Examination rules")])

    vector_store.upsert_chunks([make_chunk("chunk-1", "Updated examination rules")])

    assert vector_store.count() == 1
    results = vector_store.search("examination policy")

    assert len(results) == 1
    assert results[0].content == "Updated examination rules"


@pytest.mark.parametrize(
    ("query", "top_k"),
    [("", 5), ("examination", 0), ("examination", -1)],
)
def test_invalid_search_arguments_raise_error(
    vector_store: ChromaVectorStore,
    query: str,
    top_k: int,
) -> None:
    with pytest.raises(ValueError):
        vector_store.search(query, top_k=top_k)


def test_empty_document_hash_is_rejected(
    vector_store: ChromaVectorStore,
) -> None:
    with pytest.raises(ValueError):
        vector_store.delete_document("")
