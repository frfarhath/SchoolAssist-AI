# evaluation_evidence/backend_evaluation/reporting.py
"""JSON and Markdown reporting for repeatable evaluation runs."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.metrics import aggregate_metrics


def build_report(
    evaluation_type: str,
    split: str,
    case_results: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a report while retaining per-case outcomes and run metadata."""

    metric_rows = [item.get("metrics", item) for item in case_results]
    numeric_rows = [
        {key: value for key, value in row.items() if isinstance(value, (int, float))}
        for row in metric_rows
    ]
    return {
        "evaluation_type": evaluation_type,
        "dataset_version": "2026.1",
        "split": split,
        "generated_at": datetime.now(UTC).isoformat(),
        "total_cases": len(case_results),
        "completed_cases": sum(
            item.get("status", "completed") == "completed" for item in case_results
        ),
        "metrics": aggregate_metrics(numeric_rows) if numeric_rows else {},
        "cases": case_results,
        "metadata": metadata or {},
    }


def write_report(report: dict[str, Any], output_prefix: str | Path) -> tuple[Path, Path]:
    """Write matching JSON and Markdown reports."""

    prefix = Path(output_prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path = prefix.with_suffix(".json")
    markdown_path = prefix.with_suffix(".md")
    json_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )

    lines = [
        f"# {report.get('evaluation_type', 'Evaluation').title()} Evaluation",
        "",
        f"- Dataset version: {report.get('dataset_version', 'unknown')}",
        f"- Split: {report.get('split', 'unknown')}",
        f"- Generated: {report.get('generated_at', 'unknown')}",
        f"- Cases: {report.get('completed_cases', 0)}/{report.get('total_cases', 0)} completed",
        "",
        "## Aggregate metrics",
        "",
        "| Metric | Score |",
        "|---|---:|",
    ]
    lines.extend(
        f"| {name} | {value:.4f} |"
        for name, value in sorted(report.get("metrics", {}).items())
    )
    lines.extend(["", "## Per-case results", ""])
    for case in report.get("cases", []):
        lines.append(f"### {case.get('case_id', 'unknown')} - {case.get('status', 'unknown')}")
        for name, value in case.get("metrics", {}).items():
            lines.append(f"- {name}: {value}")
        if case.get("notes"):
            lines.append(f"- Notes: {case['notes']}")
        lines.append("")
    lines.extend(["## Run metadata", "", chr(96) * 3 + "json"])
    lines.append(json.dumps(report.get("metadata", {}), indent=2, ensure_ascii=False))
    lines.extend([chr(96) * 3, ""])
    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, markdown_path
