# backend/app/schemas/chunk.py

from pydantic import BaseModel, ConfigDict, Field


class DocumentChunk(BaseModel):
    """A deterministic, metadata-rich chunk of an ingested document."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    document_id: str
    document_hash: str
    content: str = Field(min_length=1)
    chunk_index: int = Field(ge=0)
    page_number: int | None = Field(default=None, ge=1)
    title: str | None = None
    source_file: str | None = None

    def to_metadata(self) -> dict[str, str | int]:
        metadata: dict[str, str | int] = {
            "document_id": self.document_id,
            "document_hash": self.document_hash,
            "chunk_index": self.chunk_index,
        }

        if self.page_number is not None:
            metadata["page_number"] = self.page_number
        if self.title:
            metadata["title"] = self.title
        if self.source_file:
            metadata["source_file"] = self.source_file

        return metadata


class RetrievedChunk(BaseModel):
    """A chunk returned by semantic vector search."""

    chunk_id: str
    document_id: str
    document_hash: str
    content: str
    similarity: float = Field(ge=0.0, le=1.0)
    chunk_index: int
    page_number: int | None = None
    title: str | None = None
    source_file: str | None = None
