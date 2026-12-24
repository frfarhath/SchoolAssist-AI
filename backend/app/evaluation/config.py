# backend/app/evaluation/config.py
"""Filesystem configuration for reproducible benchmark runs."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvaluationPaths:
    root: Path

    def __post_init__(self) -> None:
        """Support both the evaluation directory and its nested dataset directory."""
        root = Path(self.root)
        nested_root = root / "dataset"

        if (nested_root / "datasets").is_dir() and not (root / "datasets").exists():
            object.__setattr__(self, "root", nested_root)

    @property
    def retrieval_dataset(self) -> Path:
        return self.root / "datasets" / "retrieval" / "retrieval_golden.jsonl"

    @property
    def answer_dataset(self) -> Path:
        return self.root / "datasets" / "answers" / "answer_golden.jsonl"

    @property
    def workflow_dataset(self) -> Path:
        return self.root / "datasets" / "agentic" / "workflow_scenarios.jsonl"

    @property
    def application_dataset(self) -> Path:
        return self.root / "datasets" / "application" / "application_scenarios.jsonl"

    @property
    def document_register(self) -> Path:
        return self.root / "benchmark_reference" / "document_register.csv"

    @property
    def reports(self) -> Path:
        return self.root / "reports"

    @property
    def splits(self) -> Path:
        return self.root / "splits"


DEFAULT_EVALUATION_ROOT = Path("evaluation")
