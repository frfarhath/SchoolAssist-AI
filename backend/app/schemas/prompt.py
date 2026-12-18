# backend/app/schemas/prompt.py

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PromptOutputSchema(BaseModel):
    """Base class for validated LLM structured outputs."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class QueryAnalysisResult(PromptOutputSchema):
    """Structured output for query analysis."""

    intent: Literal[
        "policy_information",
        "academic_information",
        "administrative_information",
        "general_information",
        "unclear",
    ]

    search_query: str = Field(min_length=1, max_length=1000)
    requires_clarification: bool = False
    clarification_reason: str | None = None


class QueryRewriteResult(PromptOutputSchema):
    """A rewritten semantic search query."""

    rewritten_query: str = Field(min_length=3, max_length=1000)
    rationale: str = Field(min_length=1, max_length=500)


class EvidenceEvaluationResult(PromptOutputSchema):
    """Structured output for retrieved evidence evaluation."""

    sufficient: bool
    confidence: float = Field(ge=0.0, le=1.0)
    conflicting_sources: bool = False
    missing_information: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
    reasoning: str = Field(min_length=1)


class CitationReference(PromptOutputSchema):
    """A citation referring to an indexed source chunk."""

    chunk_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    page_number: int | None = Field(default=None, ge=1)


class GroundedAnswerResult(PromptOutputSchema):
    """Structured output for the final grounded answer."""

    answer: str = Field(min_length=1)
    citations: list[CitationReference] = Field(default_factory=list)
    insufficient_evidence: bool = False
    escalation_required: bool = False
    escalation_reason: str | None = None
