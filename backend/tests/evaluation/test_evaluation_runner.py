from pathlib import Path

from app.evaluation.cli import validate_datasets
from app.evaluation.config import EvaluationPaths
from app.evaluation.dataset import (
    AnswerBenchmarkCase,
    RetrievalBenchmarkCase,
    WorkflowBenchmarkCase,
    filter_split,
    load_jsonl,
)
from app.evaluation.reporting import build_report, write_report


ROOT = Path(__file__).resolve().parents[3]


def test_committed_benchmark_datasets_are_populated_and_valid() -> None:
    paths = EvaluationPaths(ROOT / "evaluation")
    retrieval = load_jsonl(paths.retrieval_dataset, RetrievalBenchmarkCase)
    answers = load_jsonl(paths.answer_dataset, AnswerBenchmarkCase)
    workflow = load_jsonl(paths.workflow_dataset, WorkflowBenchmarkCase)

    assert len(retrieval) == 30
    assert len(answers) == 30
    assert len(workflow) == 25
    assert len(filter_split(retrieval, "development")) == 18
    assert len(filter_split(answers, "validation")) == 6
    assert len(filter_split(workflow, "test")) == 5


def test_validation_command_checks_split_manifests_and_original_pdfs() -> None:
    result = validate_datasets(EvaluationPaths(ROOT / "evaluation"))
    assert result["status"] == "valid"
    assert result["datasets"] == {
        "retrieval": 30,
        "answers": 30,
        "agentic": 25,
        "application": 12,
    }
    assert result["source_documents"] == 15
    assert result["source_pdf_files"] == 15
    assert result["verified_pdf_sha256"] == 15
    assert result["verified_extracted_text_files"] == 15
    assert result["splits"]["development"] == {
        "retrieval": 18,
        "answers": 18,
        "agentic": 15,
    }
    assert result["splits"]["validation"] == {
        "retrieval": 6,
        "answers": 6,
        "agentic": 5,
    }
    assert result["splits"]["test"] == {
        "retrieval": 6,
        "answers": 6,
        "agentic": 5,
    }


def test_report_writer_creates_json_and_markdown(tmp_path: Path) -> None:
    report = build_report(
        "retrieval",
        "development",
        [
            {
                "case_id": "RET-TEST-001",
                "status": "completed",
                "metrics": {"recall_at_k": 1.0, "mrr": 0.5},
                "details": {"retrieved_page_ids": ["RIS-SH-2026:p4"]},
            }
        ],
        {"top_k": 5},
    )
    json_path, markdown_path = write_report(report, tmp_path / "report")
    assert json_path.is_file()
    assert markdown_path.is_file()
    assert "recall_at_k" in json_path.read_text(encoding="utf-8")
    assert "Retrieval Evaluation" in markdown_path.read_text(encoding="utf-8")
