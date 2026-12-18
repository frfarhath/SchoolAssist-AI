# backend/app/evaluation/dataset.py

"""Validated evaluation case and dataset definitions."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvaluationCase(BaseModel):
    """One reviewed school-policy evaluation example."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    case_id: str = Field(min_length=1)
    question: str = Field(min_length=3)
    expected_relevant_chunk_ids: list[str] = Field(default_factory=list)
    expected_insufficient_evidence: bool = False
    expected_answer_keywords: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_expected_chunk_ids(self) -> "EvaluationCase":
        if any(not chunk_id.strip() for chunk_id in self.expected_relevant_chunk_ids):
            raise ValueError("Expected chunk IDs cannot be empty.")

        if len(set(self.expected_relevant_chunk_ids)) != len(self.expected_relevant_chunk_ids):
            raise ValueError("Expected chunk IDs must be unique.")

        return self


class EvaluationDataset(BaseModel):
    """A versioned collection of reviewed evaluation cases."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    cases: list[EvaluationCase] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_case_ids(self) -> "EvaluationDataset":
        case_ids = [case.case_id for case in self.cases]

        if len(set(case_ids)) != len(case_ids):
            raise ValueError("Evaluation case IDs must be unique.")

        return self
