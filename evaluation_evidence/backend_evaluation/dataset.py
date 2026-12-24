# evaluation_evidence/backend_evaluation/dataset.py
"""Validated legacy and policy-evidence benchmark dataset models."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvaluationCase(BaseModel):
    """Legacy chunk-ID evaluation case retained for backward compatibility."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    case_id: str = Field(min_length=1)
    question: str = Field(min_length=3)
    expected_relevant_chunk_ids: list[str] = Field(default_factory=list)
    expected_insufficient_evidence: bool = False
    expected_answer_keywords: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_expected_chunk_ids(self) -> EvaluationCase:
        if any(not chunk_id.strip() for chunk_id in self.expected_relevant_chunk_ids):
            raise ValueError("Expected chunk IDs cannot be empty.")
        if len(set(self.expected_relevant_chunk_ids)) != len(self.expected_relevant_chunk_ids):
            raise ValueError("Expected chunk IDs must be unique.")
        return self


class EvaluationDataset(BaseModel):
    """Legacy versioned dataset retained for the original deterministic runner."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    cases: list[EvaluationCase] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_case_ids(self) -> EvaluationDataset:
        case_ids = [case.case_id for case in self.cases]
        if len(set(case_ids)) != len(case_ids):
            raise ValueError("Evaluation case IDs must be unique.")
        return self


class EvidencePassage(BaseModel):
    """A source-audited evidence passage using original PDF page numbering."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    document_id: str = Field(min_length=1)
    document_title: str = Field(min_length=1)
    original_pdf_page: int = Field(ge=1)
    policy_section: str = Field(min_length=1)
    supporting_evidence: str = Field(min_length=1)
    relevance_explanation: str = ""


class BenchmarkCase(BaseModel):
    """Common metadata shared by the reviewed benchmark datasets."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    split: str = Field(pattern="^(development|validation|test)$")
    canonical_rule_group: str = Field(min_length=1)


class RetrievalBenchmarkCase(BenchmarkCase):
    question_id: str = Field(min_length=1)
    question: str = Field(min_length=3)
    question_type: str = Field(min_length=1)
    expected_relevant_document_ids: list[str] = Field(default_factory=list)
    expected_original_pdf_pages: list[str] = Field(default_factory=list)
    expected_relevant_passages: list[EvidencePassage] = Field(default_factory=list)
    abstention_expected: bool = False
    notes: str = ""


class AnswerBenchmarkCase(BenchmarkCase):
    question_id: str = Field(min_length=1)
    user_question: str = Field(min_length=3)
    reference_answer: str = ""
    required_facts: list[str] = Field(default_factory=list)
    supporting_document_ids: list[str] = Field(default_factory=list)
    supporting_original_pdf_pages: list[str] = Field(default_factory=list)
    supporting_evidence: list[EvidencePassage] = Field(default_factory=list)
    important_conditions_or_exceptions: str = ""
    abstention_expected: bool = False
    abstention_rationale: str = ""


class WorkflowBenchmarkCase(BenchmarkCase):
    scenario_id: str = Field(min_length=1)
    user_input: str = Field(min_length=3)
    scenario_type: str = Field(min_length=1)
    relevant_policy_evidence: list[EvidencePassage] = Field(default_factory=list)
    expected_agent_behaviour: str = ""
    expected_decisions: list[str] = Field(default_factory=list)
    expected_tool_usage: str = ""
    expected_clarification_or_escalation: str = ""
    expected_final_outcome: str = ""
    evaluation_criteria: list[str] = Field(default_factory=list)
    implementation_mapping_note: str = ""
    risk_or_boundary: str = ""


class ApplicationBenchmarkCase(BaseModel):
    """Executable API security scenario; expectations mirror implemented routes."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    scenario_id: str = Field(min_length=1)
    description: str = Field(min_length=3)
    method: str = Field(pattern="^(GET|POST|PUT|PATCH|DELETE)$")
    path: str = Field(min_length=1)
    role: str | None = None
    authenticated: bool = True
    expected_status_codes: list[int] = Field(min_length=1)
    security_property: str = Field(min_length=1)
    notes: str = ""


def load_jsonl[T: BaseModel](path: str | Path, model: type[T]) -> list[T]:
    """Load a JSON Lines file and report precise file/line validation errors."""

    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Evaluation dataset not found: {source}")

    records: list[T] = []
    for line_number, raw_line in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            records.append(model.model_validate(json.loads(raw_line)))
        except Exception as exc:
            raise ValueError(f"Invalid evaluation record at {source}:{line_number}: {exc}") from exc

    if not records:
        raise ValueError(f"Evaluation dataset is empty: {source}")

    id_fields = ("question_id", "scenario_id", "case_id")
    id_field = next((name for name in id_fields if hasattr(records[0], name)), None)
    if id_field:
        identifiers = [str(getattr(record, id_field)) for record in records]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError(f"Duplicate {id_field} values in {source}")

    return records


def filter_split[T: BaseModel](records: list[T], split: str) -> list[T]:
    """Filter a benchmark to one split; 'all' preserves the supplied order."""

    if split == "all":
        return records
    if split not in {"development", "validation", "test"}:
        raise ValueError("split must be development, validation, test, or all")
    selected = [record for record in records if getattr(record, "split", None) == split]
    if not selected:
        raise ValueError(f"No records found for split '{split}'.")
    return selected
