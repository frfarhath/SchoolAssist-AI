# backend/app/chunking/chunker.py

import hashlib
from collections.abc import Sequence

from app.schemas.chunk import DocumentChunk


def chunk_text(
    text: str,
    document_id: str,
    document_hash: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    title: str | None = None,
    source_file: str | None = None,
    page_number: int | None = None,
) -> list[DocumentChunk]:
    """Split text into deterministic character-based chunks with overlap."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size.")

    if not document_id.strip():
        raise ValueError("document_id cannot be empty.")

    if not document_hash.strip():
        raise ValueError("document_hash cannot be empty.")

    if not text.strip():
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    chunk_index = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        if end < text_length:
            boundary = text.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary + 1

        content = text[start:end].strip()

        if content:
            identity = (
                f"{document_hash}:{chunk_index}:"
                f"{hashlib.sha256(content.encode('utf-8')).hexdigest()}"
            )
            chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_hash=document_hash,
                    content=content,
                    chunk_index=chunk_index,
                    page_number=page_number,
                    title=title,
                    source_file=source_file,
                )
            )
            chunk_index += 1

        if end >= text_length:
            break

        start = max(start + 1, end - chunk_overlap)

    return chunks


def chunk_pages(
    pages: Sequence[tuple[int, str]],
    document_id: str,
    document_hash: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    title: str | None = None,
    source_file: str | None = None,
) -> list[DocumentChunk]:
    """Chunk extracted pages while preserving page-level source metadata."""

    result: list[DocumentChunk] = []
    global_index = 0

    for page_number, page_text in pages:
        page_chunks = chunk_text(
            text=page_text,
            document_id=document_id,
            document_hash=document_hash,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            title=title,
            source_file=source_file,
            page_number=page_number,
        )

        for chunk in page_chunks:
            result.append(
                chunk.model_copy(
                    update={
                        "chunk_index": global_index,
                        "chunk_id": hashlib.sha256(
                            f"{document_hash}:{global_index}:{chunk.content}".encode()
                        ).hexdigest(),
                    }
                )
            )
            global_index += 1

    return result
