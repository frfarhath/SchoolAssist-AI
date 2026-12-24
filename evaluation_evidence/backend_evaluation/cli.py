# evaluation_evidence/backend_evaluation/cli.py
"""Command-line entry point for SchoolAssist AI benchmark evaluation."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.config import EvaluationPaths
from app.evaluation.dataset import (
    AnswerBenchmarkCase,
    ApplicationBenchmarkCase,
    BenchmarkCase,
    RetrievalBenchmarkCase,
    WorkflowBenchmarkCase,
    filter_split,
    load_jsonl,
)
from app.evaluation.evaluators.retrieval import load_document_register
from app.evaluation.reporting import write_report


def _validate_group_splits(
    records: Sequence[BenchmarkCase],
    group_splits: dict[str, str],
) -> None:
    """Reject canonical policy rules that leak between benchmark partitions."""

    for record in records:
        previous = group_splits.setdefault(
            record.canonical_rule_group,
            record.split,
        )
        if previous != record.split:
            raise ValueError(
                f"Canonical rule group '{record.canonical_rule_group}' leaks across "
                f"{previous} and {record.split}."
            )


def _validate_document_references(
    retrieval_cases: Sequence[RetrievalBenchmarkCase],
    answer_cases: Sequence[AnswerBenchmarkCase],
    workflow_cases: Sequence[WorkflowBenchmarkCase],
    document_ids: set[str],
    page_counts: dict[str, int],
) -> None:
    """Validate RIS IDs and original PDF page references against the source corpus."""

    for retrieval_case in retrieval_cases:
        referenced = set(retrieval_case.expected_relevant_document_ids)
        referenced.update(
            passage.document_id
            for passage in retrieval_case.expected_relevant_passages
        )
        if not referenced.issubset(document_ids):
            raise ValueError(
                f"Unknown document ID in retrieval case {retrieval_case.question_id}"
            )

    for answer_case in answer_cases:
        referenced = set(answer_case.supporting_document_ids)
        referenced.update(
            passage.document_id for passage in answer_case.supporting_evidence
        )
        if not referenced.issubset(document_ids):
            raise ValueError(
                f"Unknown document ID in answer case {answer_case.question_id}"
            )

    for workflow_case in workflow_cases:
        referenced = {
            passage.document_id
            for passage in workflow_case.relevant_policy_evidence
        }
        if not referenced.issubset(document_ids):
            raise ValueError(
                f"Unknown document ID in workflow case {workflow_case.scenario_id}"
            )

    page_references = [
        page_id
        for retrieval_case in retrieval_cases
        for page_id in retrieval_case.expected_original_pdf_pages
    ]
    page_references.extend(
        page_id
        for answer_case in answer_cases
        for page_id in answer_case.supporting_original_pdf_pages
    )
    for page_id in page_references:
        try:
            document_id, page_text = page_id.rsplit(":p", 1)
            page_number = int(page_text)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Invalid original PDF page reference: {page_id}") from exc
        if document_id not in page_counts or not 1 <= page_number <= page_counts[document_id]:
            raise ValueError(f"Page reference is outside its source PDF: {page_id}")

    for workflow_case in workflow_cases:
        for passage in workflow_case.relevant_policy_evidence:
            if passage.original_pdf_page > page_counts[passage.document_id]:
                raise ValueError(
                    "Workflow evidence page is outside its source PDF: "
                    f"{workflow_case.scenario_id}"
                )


def validate_datasets(paths: EvaluationPaths) -> dict[str, Any]:
    """Validate benchmark records, source files, gold references and split manifests."""

    retrieval_cases = load_jsonl(
        paths.retrieval_dataset,
        RetrievalBenchmarkCase,
    )
    answer_cases = load_jsonl(paths.answer_dataset, AnswerBenchmarkCase)
    workflow_cases = load_jsonl(paths.workflow_dataset, WorkflowBenchmarkCase)
    application_cases = load_jsonl(
        paths.application_dataset,
        ApplicationBenchmarkCase,
    )
    document_files = load_document_register(paths.document_register)

    source_directory = paths.root / "documents" / "source_documents"
    missing_files = [
        filename
        for filename in document_files.values()
        if not (source_directory / filename).is_file()
    ]
    if missing_files:
        raise ValueError(
            f"Source PDFs missing from source_documents/: {missing_files}"
        )

    manifest_path = paths.root / "documents" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_documents = manifest.get("documents", [])
    if len(manifest_documents) != len(document_files):
        raise ValueError(
            "PDF manifest and document register have different document counts."
        )

    verified_hashes = 0
    page_counts: dict[str, int] = {}
    for entry in manifest_documents:
        pdf_path = source_directory / entry["source_pdf"]
        actual_hash = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        if actual_hash != entry["sha256"]:
            raise ValueError(f"Source PDF SHA-256 mismatch: {entry['source_pdf']}")
        document_id = entry["document_id"]
        if document_id not in document_files:
            raise ValueError(f"Unknown document ID in PDF manifest: {document_id}")
        if entry["source_pdf"] != document_files[document_id]:
            raise ValueError(f"Document register filename mismatch: {document_id}")
        extracted_path = paths.root.parent / entry["extracted_text_file"]
        if not extracted_path.is_file():
            raise ValueError(
                f"Extracted text file missing: {entry['extracted_text_file']}"
            )
        page_counts[document_id] = int(entry["page_count"])
        verified_hashes += 1

    document_ids = set(document_files)
    _validate_document_references(
        retrieval_cases,
        answer_cases,
        workflow_cases,
        document_ids,
        page_counts,
    )

    split_sources: dict[str, tuple[Sequence[BenchmarkCase], str]] = {
        "retrieval": (retrieval_cases, "question_id"),
        "answers": (answer_cases, "question_id"),
        "agentic": (workflow_cases, "scenario_id"),
    }
    group_splits: dict[str, str] = {}
    for records, _ in split_sources.values():
        _validate_group_splits(records, group_splits)

    split_summary: dict[str, Any] = {}
    for split in ("development", "validation", "test"):
        manifest_file = paths.splits / f"{split}.json"
        if not manifest_file.is_file():
            raise FileNotFoundError(f"Missing split manifest: {manifest_file}")
        split_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        for dataset_name, (records, id_field) in split_sources.items():
            expected = [
                str(getattr(record, id_field))
                for record in records
                if record.split == split
            ]
            actual = split_manifest.get("datasets", {}).get(dataset_name, [])
            if set(expected) != set(actual):
                raise ValueError(
                    f"{split} split mismatch for {dataset_name}: "
                    f"expected {len(expected)} IDs, found {len(actual)}."
                )
        split_summary[split] = {
            name: len(split_manifest["datasets"][name])
            for name in split_sources
        }

    return {
        "status": "valid",
        "datasets": {
            "retrieval": len(retrieval_cases),
            "answers": len(answer_cases),
            "agentic": len(workflow_cases),
            "application": len(application_cases),
        },
        "source_documents": len(document_files),
        "source_pdf_files": len(document_files) - len(missing_files),
        "verified_pdf_sha256": verified_hashes,
        "verified_extracted_text_files": len(page_counts),
        "canonical_rule_groups": len(group_splits),
        "splits": split_summary,
        "application_scenarios": [
            case.scenario_id for case in application_cases
        ],
    }


def _output_prefix(paths: EvaluationPaths, name: str, split: str) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return paths.reports / f"{name}_{split}_{stamp}"


def _write(
    paths: EvaluationPaths,
    report: dict[str, Any],
    name: str,
    split: str,
) -> None:
    json_path, markdown_path = write_report(
        report,
        _output_prefix(paths, name, split),
    )
    print(f"JSON report: {json_path}")
    print(f"Markdown report: {markdown_path}")


async def _run_async(args: argparse.Namespace, paths: EvaluationPaths) -> None:
    document_files = load_document_register(paths.document_register)
    requested = args.command

    if requested in {"retrieval", "all"}:
        retrieval_cases = filter_split(
            load_jsonl(paths.retrieval_dataset, RetrievalBenchmarkCase),
            args.split,
        )
        from app.evaluation.runners.retrieval_runner import run_retrieval_evaluation
        from app.vectorstore.factory import create_vector_store

        report = run_retrieval_evaluation(
            create_vector_store(),
            retrieval_cases,
            document_files,
            args.split,
            args.top_k,
        )
        _write(paths, report, "retrieval", args.split)

    if requested in {"answers", "all"}:
        answer_cases = filter_split(
            load_jsonl(paths.answer_dataset, AnswerBenchmarkCase),
            args.split,
        )
        from app.evaluation.runners.answer_runner import run_answer_evaluation
        from app.rag.factory import create_rag_service

        service = create_rag_service()
        judge: Any | None = None
        if args.llm_judge:
            from app.evaluation.judges.llm_judge import LLMJudge

            judge = LLMJudge(service.answer_generator)
        report = await run_answer_evaluation(
            service,
            answer_cases,
            document_files,
            args.split,
            judge=judge,
        )
        _write(paths, report, "answers", args.split)

    if requested in {"agentic", "all"}:
        workflow_cases = filter_split(
            load_jsonl(paths.workflow_dataset, WorkflowBenchmarkCase),
            args.split,
        )
        from app.agentic.factory import create_agentic_rag_workflow
        from app.evaluation.runners.agentic_runner import run_agentic_evaluation

        checkpoint_path = (
            paths.reports / "checkpoints" / f"agentic_{args.split}.checkpoint.json"
        )
        report = await run_agentic_evaluation(
            create_agentic_rag_workflow(),
            workflow_cases,
            args.split,
            checkpoint_path=checkpoint_path,
        )
        _write(paths, report, "agentic", args.split)


def main() -> int:
    parser = argparse.ArgumentParser(description="SchoolAssist AI evaluation runner")
    parser.add_argument(
        "command",
        choices=("validate", "retrieval", "answers", "agentic", "all", "application"),
        nargs="?",
        default="validate",
    )
    parser.add_argument("--root", type=Path, default=Path("evaluation"))
    parser.add_argument(
        "--split",
        choices=("development", "validation", "test", "all"),
        default="development",
    )
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--observations", type=Path)
    parser.add_argument(
        "--llm-judge",
        action="store_true",
        help="Use the configured answer model as a rubric judge (additional model calls).",
    )
    args = parser.parse_args()
    if args.top_k <= 0:
        parser.error("--top-k must be greater than zero")

    paths = EvaluationPaths(args.root)
    try:
        if args.command == "validate":
            print(json.dumps(validate_datasets(paths), indent=2))
            return 0
        if args.command == "application":
            if args.observations is None:
                raise ValueError(
                    "application requires --observations containing a JSON object "
                    "mapping scenario IDs to observed HTTP status codes."
                )
            observations = json.loads(
                args.observations.read_text(encoding="utf-8")
            )
            application_cases = load_jsonl(
                paths.application_dataset,
                ApplicationBenchmarkCase,
            )
            from app.evaluation.runners.application_runner import (
                run_application_evaluation,
            )

            report = run_application_evaluation(application_cases, observations)
            _write(paths, report, "application", "all")
            return 0
        asyncio.run(_run_async(args, paths))
        return 0
    except Exception as exc:
        print(
            f"Evaluation failed: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
