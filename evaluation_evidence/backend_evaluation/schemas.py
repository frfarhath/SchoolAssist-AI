# evaluation_evidence/backend_evaluation/schemas.py
"""Typed structures shared by evaluation runners and report writers."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CaseResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    case_id: str = Field(min_length=1)
    status: str = "completed"
    metrics: dict[str, float] = Field(default_factory=dict)
    details: dict[str, Any] = Field(default_factory=dict)


class EvaluationReport(BaseModel):
    model_config = ConfigDict(extra="allow")

    evaluation_type: str
    dataset_version: str = "2026.1"
    split: str
    total_cases: int = Field(ge=0)
    completed_cases: int = Field(ge=0)
    metrics: dict[str, float] = Field(default_factory=dict)
    cases: list[CaseResult] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
