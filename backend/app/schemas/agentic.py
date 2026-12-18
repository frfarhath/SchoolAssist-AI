# backend/app/schemas/agentic.py

from pydantic import Field

from app.schemas.rag import RAGAskResponse


class AgenticRAGResponse(RAGAskResponse):
    """Answer plus observable Agentic RAG workflow information."""

    intent: str
    search_query: str
    retrieval_attempts: int = Field(ge=0)
    evidence_confidence: float = Field(ge=0.0, le=1.0)
    workflow_steps: list[str] = Field(default_factory=list)
