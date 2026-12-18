# backend/app/schemas/hitl.py

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HumanRunCreate(BaseModel):
    """Create a durable human-in-the-loop workflow run."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=3, max_length=2000)


class HumanClarificationRequest(BaseModel):
    """Provide additional information requested from a student."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    clarification: str = Field(min_length=3, max_length=2000)


class HumanReviewRequest(BaseModel):
    """Record an administrator's review decision."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: Literal["acknowledge", "reject", "escalate"]
    notes: str | None = Field(default=None, max_length=2000)


class HumanRunResponse(BaseModel):
    """Current state of a durable workflow run."""

    run_id: str
    status: Literal[
        "running",
        "pending_clarification",
        "pending_admin_review",
        "completed",
    ]
    question: str
    pending_action: dict[str, object] | None = None
    response: dict[str, object] | None = None
    review_decision: dict[str, object] | None = None
