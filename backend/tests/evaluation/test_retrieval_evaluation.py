# backend/tests/evaluation/test_retrieval_evaluation.py
from pathlib import Path

from app.evaluation.dataset import EvidencePassage, RetrievalBenchmarkCase
from app.evaluation.evaluators.retrieval import (
    evaluate_retrieval_case,
    load_document_register,
)
from app.schemas.chunk import RetrievedChunk


def test_document_register_maps_stable_ids_to_uploaded_filenames(tmp_path: Path) -> None:
    register = tmp_path / "register.csv"
    register.write_text(
        "document_id,title,source_pdf\nRIS-SH-2026,Student Handbook,01_Student_Handbook.pdf\n",
        encoding="utf-8",
    )
    assert load_document_register(register) == {
        "RIS-SH-2026": "01_Student_Handbook.pdf"
    }


def test_retrieval_evaluation_uses_original_pdf_page_not_chunk_id() -> None:
    evidence = "Regular school days run Monday through Friday from 7:50 AM to 2:55 PM."
    case = RetrievalBenchmarkCase(
        question_id="RET-TEST-001",
        question="When does the school day end?",
        question_type="direct_factual",
        expected_relevant_document_ids=["RIS-SH-2026"],
        expected_original_pdf_pages=["RIS-SH-2026:p4"],
        expected_relevant_passages=[
            EvidencePassage(
                document_id="RIS-SH-2026",
                document_title="Student Handbook",
                original_pdf_page=4,
                policy_section="2.1 Instructional Day",
                supporting_evidence=evidence,
            )
        ],
        split="development",
        canonical_rule_group="schedule",
    )
    chunks = [
        RetrievedChunk(
            chunk_id="unstable-runtime-chunk-id",
            document_id="db-generated-uuid",
            document_hash="hash",
            content=evidence,
            similarity=0.91,
            chunk_index=0,
            page_number=4,
            source_file="01_Student_Handbook.pdf",
        )
    ]

    result = evaluate_retrieval_case(
        case,
        chunks,
        {"RIS-SH-2026": "01_Student_Handbook.pdf"},
    )

    assert result["recall_at_k"] == 1.0
    assert result["mrr"] == 1.0
    assert result["evidence_coverage"] == 1.0
    assert result["retrieved_page_ids"] == ["RIS-SH-2026:p4"]


def test_unanswerable_retrieval_is_not_counted_as_zero_recall() -> None:
    case = RetrievalBenchmarkCase(
        question_id="RET-TEST-002",
        question="Does the supplied policy name a bus stop on this street?",
        question_type="unanswerable",
        expected_relevant_document_ids=[],
        expected_original_pdf_pages=[],
        abstention_expected=True,
        split="test",
        canonical_rule_group="unanswerable-route",
    )
    result = evaluate_retrieval_case(case, [], {}, k=5)
    assert result["retrieval_evaluable"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert "excluded" in result["notes"]
