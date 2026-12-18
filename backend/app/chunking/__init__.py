# backend/app/chunking/__init__.py

from app.chunking.chunker import chunk_pages, chunk_text

__all__ = ["chunk_pages", "chunk_text"]
