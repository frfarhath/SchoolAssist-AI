# backend/tests/unit/test_prompt_schemas.py

import pytest
from pydantic import ValidationError

from app.schemas.prompt import (
    CitationReference,
    EvidenceEvaluationResult,
    GroundedAnswerResult,
    QueryAnalysisResult,
)


def test_query_analysis_schema_accepts_valid_result() -> None:
    result = QueryAnalysisResult(
        intent="policy_information",
        search_query="student examination policy",
        requires_clarification=False,
    )

    assert result.intent == "policy_information"


def test_query_analysis_rejects_unknown_intent() -> None:
    with pytest.raises(ValidationError):
        QueryAnalysisResult(
            intent="unknown",
            search_query="school policy",
        )


def test_evidence_evaluation_validates_confidence() -> None:
    result = EvidenceEvaluationResult(
        sufficient=True,
        confidence=0.92,
        reasoning="Official policy evidence supports the answer.",
    )

    assert result.confidence == 0.92

    with pytest.raises(ValidationError):
        EvidenceEvaluationResult(
            sufficient=True,
            confidence=1.5,
            reasoning="Invalid confidence.",
        )


def test_grounded_answer_supports_citations() -> None:
    result = GroundedAnswerResult(
        answer="Students must follow the published examination policy.",
        citations=[
            CitationReference(
                chunk_id="chunk-1",
                document_id="examination-policy",
                page_number=3,
            )
        ],
    )

    assert len(result.citations) == 1
    assert result.citations[0].page_number == 3


def test_structured_outputs_reject_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        QueryAnalysisResult(
            intent="unclear",
            search_query="school information",
            unexpected_field="not allowed",
        )
