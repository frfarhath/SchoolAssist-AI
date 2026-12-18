# backend/tests/unit/test_evaluation_metrics.py

"""Tests for deterministic evaluation metrics."""

import pytest

from app.evaluation.dataset import EvaluationCase, EvaluationDataset
from app.evaluation.metrics import aggregate_metrics, answer_metrics, retrieval_metrics
from app.evaluation.runner import create_report, evaluate_case


def test_retrieval_metrics_calculate_expected_values():
    result = retrieval_metrics(
        expected_relevant_ids=["a", "b"],
        retrieved_ids=["x", "b", "a"],
    )

    assert result["precision_at_k"] == pytest.approx(2 / 3)
    assert result["recall_at_k"] == 1.0
    assert result["hit_rate_at_k"] == 1.0
    assert result["mrr"] == pytest.approx(0.5)


def test_retrieval_metrics_support_k():
    result = retrieval_metrics(
        expected_relevant_ids=["a"],
        retrieved_ids=["a", "b", "c"],
        k=2,
    )

    assert result["precision_at_k"] == 0.5
    assert result["recall_at_k"] == 1.0


def test_retrieval_metrics_handle_no_relevant_results():
    result = retrieval_metrics(["a"], ["x", "y"])

    assert result["recall_at_k"] == 0.0
    assert result["hit_rate_at_k"] == 0.0
    assert result["mrr"] == 0.0


def test_retrieval_metrics_reject_invalid_inputs():
    with pytest.raises(ValueError):
        retrieval_metrics([], ["a"])

    with pytest.raises(ValueError):
        retrieval_metrics(["a"], ["a"], k=0)


def test_answer_metrics_detect_forged_citations():
    result = answer_metrics(
        retrieved_ids=["chunk-1"],
        cited_ids=["chunk-1", "invented"],
        expected_insufficient_evidence=False,
        actual_insufficient_evidence=False,
    )

    assert result["citation_validity"] == 0.5
    assert result["citation_coverage"] == 1.0
    assert result["abstention_accuracy"] == 1.0


def test_answer_metrics_check_abstention():
    result = answer_metrics(
        retrieved_ids=[],
        cited_ids=[],
        expected_insufficient_evidence=True,
        actual_insufficient_evidence=False,
    )

    assert result["abstention_accuracy"] == 0.0


def test_evaluate_case_calculates_keyword_coverage():
    result = evaluate_case(
        expected_ids=["chunk-1"],
        retrieved_ids=["chunk-1"],
        cited_ids=["chunk-1"],
        expected_insufficient_evidence=False,
        actual_insufficient_evidence=False,
        expected_answer_keywords=["leave", "teacher"],
        answer="Submit leave requests to your teacher.",
    )

    assert result["answer_keyword_coverage"] == 1.0
    assert result["citation_validity"] == 1.0


def test_aggregate_metrics_calculate_means():
    result = aggregate_metrics(
        [
            {"recall": 1.0, "mrr": 0.5},
            {"recall": 0.5, "mrr": 1.0},
        ]
    )

    assert result["recall"] == 0.75
    assert result["mrr"] == 0.75


def test_aggregate_metrics_reject_empty_results():
    with pytest.raises(ValueError):
        aggregate_metrics([])


def test_report_contains_dataset_and_case_results():
    dataset = EvaluationDataset(
        name="school-policy",
        version="1.0",
        cases=[
            EvaluationCase(
                case_id="leave-001",
                question="How do I request leave?",
                expected_relevant_chunk_ids=["chunk-1"],
            )
        ],
    )

    report = create_report(
        dataset,
        [{"recall_at_k": 1.0, "mrr": 1.0}],
    )

    assert report["total_cases"] == 1
    assert report["dataset"] == "school-policy"
    assert report["cases"][0]["case_id"] == "leave-001"


def test_report_rejects_missing_case_results():
    dataset = EvaluationDataset(
        name="school-policy",
        version="1.0",
        cases=[
            EvaluationCase(
                case_id="case-1",
                question="What is the school policy?",
            )
        ],
    )

    with pytest.raises(ValueError):
        create_report(dataset, [])


def test_dataset_rejects_duplicate_case_ids():
    with pytest.raises(ValueError):
        EvaluationDataset(
            name="school-policy",
            version="1.0",
            cases=[
                EvaluationCase(case_id="duplicate", question="First question?"),
                EvaluationCase(case_id="duplicate", question="Second question?"),
            ],
        )


def test_case_rejects_duplicate_expected_chunk_ids():
    with pytest.raises(ValueError):
        EvaluationCase(
            case_id="case-1",
            question="What is the leave policy?",
            expected_relevant_chunk_ids=["chunk-1", "chunk-1"],
        )


def test_case_rejects_empty_expected_chunk_ids():
    with pytest.raises(ValueError):
        EvaluationCase(
            case_id="case-1",
            question="What is the leave policy?",
            expected_relevant_chunk_ids=[" "],
        )


def test_load_dataset_validates_json_file(tmp_path):
    from app.evaluation.runner import load_dataset

    dataset_file = tmp_path / "dataset.json"
    dataset_file.write_text(
        """
        {
          "name": "school-policy",
          "version": "1.0",
          "cases": [
            {
              "case_id": "leave-001",
              "question": "How do I request leave?",
              "expected_relevant_chunk_ids": ["chunk-1"]
            }
          ]
        }
        """,
        encoding="utf-8",
    )

    dataset = load_dataset(dataset_file)

    assert dataset.name == "school-policy"
    assert dataset.cases[0].case_id == "leave-001"


def test_load_dataset_rejects_missing_file(tmp_path):
    from app.evaluation.runner import load_dataset

    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.json")


@pytest.mark.asyncio
async def test_run_evaluation_executes_rag_and_saves_report(tmp_path):
    import json
    from types import SimpleNamespace

    from app.evaluation.runner import run_evaluation
    from app.schemas.chunk import RetrievedChunk

    class FakeVectorStore:
        def __init__(self):
            self.queries = []

        def search(self, query, top_k=5):
            self.queries.append(query)
            return [
                RetrievedChunk(
                    chunk_id="chunk-1",
                    document_id="handbook",
                    document_hash="hash-1",
                    content="Students submit leave requests to their class teacher.",
                    similarity=0.95,
                    chunk_index=0,
                    page_number=4,
                    title="Student Handbook",
                    source_file="handbook.pdf",
                )
            ]

    class FakeService:
        def __init__(self):
            self.vector_store = FakeVectorStore()
            self.top_k = 5
            self.minimum_similarity = 0.25
            self.answered_questions = []

        async def answer_from_evidence(self, question, evidence):
            self.answered_questions.append(question)
            assert [chunk.chunk_id for chunk in evidence] == ["chunk-1"]

            return SimpleNamespace(
                answer="Submit leave requests to your class teacher.",
                citations=[SimpleNamespace(chunk_id="chunk-1")],
                insufficient_evidence=False,
            )

    service = FakeService()
    dataset = EvaluationDataset(
        name="school-policy",
        version="1.0",
        cases=[
            EvaluationCase(
                case_id="leave-001",
                question="How do I request leave?",
                expected_relevant_chunk_ids=["chunk-1"],
                expected_answer_keywords=["leave", "teacher"],
            )
        ],
    )
    report_path = tmp_path / "reports" / "evaluation.json"

    report = await run_evaluation(service, dataset, report_path)

    assert service.vector_store.queries == ["How do I request leave?"]
    assert service.answered_questions == ["How do I request leave?"]
    assert report["total_cases"] == 1
    assert report["metrics"]["recall_at_k"] == 1.0
    assert report["metrics"]["citation_validity"] == 1.0
    assert report["metrics"]["answer_keyword_coverage"] == 1.0
    assert report["cases"][0]["retrieved_chunk_ids"] == ["chunk-1"]
    assert report_path.is_file()

    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved_report["dataset_version"] == "1.0"


@pytest.mark.asyncio
async def test_run_evaluation_filters_low_similarity_evidence():
    from types import SimpleNamespace

    from app.evaluation.runner import run_evaluation

    class FakeVectorStore:
        def search(self, query, top_k=5):
            from app.schemas.chunk import RetrievedChunk

            return [
                RetrievedChunk(
                    chunk_id="low-score",
                    document_id="handbook",
                    document_hash="hash-1",
                    content="Unrelated evidence.",
                    similarity=0.10,
                    chunk_index=0,
                    page_number=1,
                )
            ]

    class FakeService:
        vector_store = FakeVectorStore()
        top_k = 5
        minimum_similarity = 0.25

        async def answer_from_evidence(self, question, evidence):
            assert evidence == []
            return SimpleNamespace(
                answer="I do not have enough information.",
                citations=[],
                insufficient_evidence=True,
            )

    dataset = EvaluationDataset(
        name="school-policy",
        version="1.0",
        cases=[
            EvaluationCase(
                case_id="unknown-001",
                question="What is the unknown policy?",
                expected_insufficient_evidence=True,
            )
        ],
    )

    report = await run_evaluation(FakeService(), dataset)

    assert report["cases"][0]["retrieved_chunk_ids"] == []
    assert report["cases"][0]["actual_insufficient_evidence"] is True
    assert report["metrics"]["abstention_accuracy"] == 1.0


def test_evaluate_case_precision_uses_configured_retrieval_k() -> None:
    """Precision@K must use the configured retrieval cutoff as denominator."""
    from app.evaluation.runner import evaluate_case

    result = evaluate_case(
        expected_ids=["chunk-a", "chunk-b"],
        retrieved_ids=["chunk-a", "chunk-b"],
        cited_ids=["chunk-a", "chunk-b"],
        expected_insufficient_evidence=False,
        actual_insufficient_evidence=False,
        retrieval_k=5,
    )

    assert result["precision_at_k"] == 0.4
    assert result["recall_at_k"] == 1.0
