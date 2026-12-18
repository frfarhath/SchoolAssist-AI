# backend/tests/unit/test_chunker.py

import pytest

from app.chunking.chunker import chunk_pages, chunk_text


def test_empty_text_returns_no_chunks() -> None:
    assert chunk_text("", "doc-1", "hash-1") == []
    assert chunk_text("   ", "doc-1", "hash-1") == []


def test_chunking_creates_multiple_chunks() -> None:
    text = " ".join(f"word{i}" for i in range(100))

    chunks = chunk_text(
        text=text,
        document_id="doc-1",
        document_hash="hash-1",
        chunk_size=100,
        chunk_overlap=20,
    )

    assert len(chunks) > 1
    assert all(chunk.content for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))


def test_chunking_is_deterministic() -> None:
    text = "School policy information " * 20

    first = chunk_text(text, "doc-1", "hash-1", chunk_size=100, chunk_overlap=20)
    second = chunk_text(text, "doc-1", "hash-1", chunk_size=100, chunk_overlap=20)

    assert [chunk.chunk_id for chunk in first] == [chunk.chunk_id for chunk in second]


def test_chunking_preserves_source_metadata() -> None:
    chunks = chunk_text(
        "Student examination policy " * 10,
        "doc-1",
        "hash-1",
        chunk_size=100,
        chunk_overlap=20,
        title="Examination Policy",
        source_file="examination.pdf",
        page_number=4,
    )

    assert chunks
    assert all(chunk.document_id == "doc-1" for chunk in chunks)
    assert all(chunk.document_hash == "hash-1" for chunk in chunks)
    assert all(chunk.page_number == 4 for chunk in chunks)
    assert all(chunk.title == "Examination Policy" for chunk in chunks)
    assert all(chunk.source_file == "examination.pdf" for chunk in chunks)


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (-1, 0), (100, -1), (100, 100), (100, 101)],
)
def test_invalid_chunk_settings_raise_error(
    chunk_size: int,
    overlap: int,
) -> None:
    with pytest.raises(ValueError):
        chunk_text(
            "Some policy text",
            "doc-1",
            "hash-1",
            chunk_size=chunk_size,
            chunk_overlap=overlap,
        )


def test_chunk_pages_preserves_page_numbers() -> None:
    chunks = chunk_pages(
        pages=[
            (1, "First page policy information " * 5),
            (2, "Second page policy information " * 5),
        ],
        document_id="doc-1",
        document_hash="hash-1",
        chunk_size=80,
        chunk_overlap=10,
    )

    assert chunks
    assert {chunk.page_number for chunk in chunks} == {1, 2}
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
