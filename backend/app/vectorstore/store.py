# backend/app/vectorstore/store.py

from pathlib import Path
from typing import Any

import chromadb

from app.embeddings.provider import EmbeddingProvider
from app.schemas.chunk import DocumentChunk, RetrievedChunk


class ChromaVectorStore:
    """Persistent ChromaDB vector store using an external embedding provider."""

    def __init__(
        self,
        persist_directory: str,
        embedding_provider: EmbeddingProvider,
        collection_name: str = "school_documents",
    ) -> None:
        if not persist_directory.strip():
            raise ValueError("persist_directory cannot be empty.")

        if not collection_name.strip():
            raise ValueError("collection_name cannot be empty.")

        Path(persist_directory).mkdir(parents=True, exist_ok=True)

        self._embedding_provider = embedding_provider
        self._client: Any = chromadb.PersistentClient(path=persist_directory)
        self._collection: Any = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, chunks: list[DocumentChunk]) -> int:
        """Embed and insert or update chunks using deterministic IDs."""

        if not chunks:
            return 0

        embeddings = self._embedding_provider.embed_documents([chunk.content for chunk in chunks])

        if len(embeddings) != len(chunks):
            raise ValueError("Embedding provider returned an unexpected number of vectors.")

        self._collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            metadatas=[chunk.to_metadata() for chunk in chunks],
            embeddings=embeddings,
        )

        return len(chunks)

    def search(
        self,
        query: str,
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve semantically similar chunks, optionally filtered by metadata."""

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        query_embedding = self._embedding_provider.embed_query(query)

        query_args: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }

        if where is not None:
            query_args["where"] = where

        result = self._collection.query(**query_args)

        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        retrieved: list[RetrievedChunk] = []

        for chunk_id, content, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=True
        ):
            if content is None or metadata is None:
                continue

            similarity = max(0.0, min(1.0, 1.0 - float(distance)))

            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    document_id=str(metadata["document_id"]),
                    document_hash=str(metadata["document_hash"]),
                    content=content,
                    similarity=similarity,
                    chunk_index=int(metadata["chunk_index"]),
                    page_number=(
                        int(metadata["page_number"]) if "page_number" in metadata else None
                    ),
                    title=metadata.get("title"),
                    source_file=metadata.get("source_file"),
                )
            )

        return retrieved

    def delete_document(self, document_hash: str) -> None:
        """Delete all chunks associated with a document version."""

        if not document_hash.strip():
            raise ValueError("document_hash cannot be empty.")

        self._collection.delete(where={"document_hash": document_hash})

    def count(self) -> int:
        """Return the number of indexed chunks."""

        return int(self._collection.count())
