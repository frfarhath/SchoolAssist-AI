# backend/app/schemas/rag.py

from pydantic import BaseModel, ConfigDict, Field


class RAGAskRequest(BaseModel):
    """A student's question submitted to the RAG assistant."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=3, max_length=2000)


class RAGCitation(BaseModel):
    """A validated citation referring to retrieved school evidence."""

    chunk_id: str
    document_id: str
    page_number: int | None = None
    title: str | None = None
    source_file: str | None = None


class RAGAskResponse(BaseModel):
    """Grounded answer and its verified supporting sources."""

    answer: str
    citations: list[RAGCitation] = Field(default_factory=list)
    insufficient_evidence: bool = False
    escalation_required: bool = False
    escalation_reason: str | None = None
    escalation_category: str | None = None
    escalation_priority: str | None = None
    retrieved_count: int = Field(ge=0)
    model: str
