# backend/app/evaluation/metrics.py

"""Deterministic retrieval and answer evaluation metrics."""

from collections.abc import Sequence
from typing import Any


def retrieval_metrics(
    expected_relevant_ids: Sequence[str],
    retrieved_ids: Sequence[str],
    k: int | None = None,
) -> dict[str, float]:
    """Calculate Precision@K, Recall@K, Hit Rate@K and MRR."""

    if k is not None and k <= 0:
        raise ValueError("k must be greater than zero.")

    retrieved = list(retrieved_ids[:k])
    expected = set(expected_relevant_ids)

    if not expected:
        raise ValueError("expected_relevant_ids cannot be empty.")

    relevant_positions = [
        index + 1 for index, chunk_id in enumerate(retrieved) if chunk_id in expected
    ]

    relevant_count = len(set(retrieved) & expected)

    return {
        "precision_at_k": relevant_count / k
        if k
        else (relevant_count / len(retrieved) if retrieved else 0.0),
        "recall_at_k": relevant_count / len(expected),
        "hit_rate_at_k": float(relevant_count > 0),
        "mrr": 1.0 / relevant_positions[0] if relevant_positions else 0.0,
    }


def answer_metrics(
    retrieved_ids: Sequence[str],
    cited_ids: Sequence[str],
    expected_insufficient_evidence: bool,
    actual_insufficient_evidence: bool,
) -> dict[str, float]:
    """Evaluate citation validity, citation coverage and abstention."""

    retrieved = set(retrieved_ids)
    cited = list(cited_ids)
    valid = [citation for citation in cited if citation in retrieved]

    citation_validity = len(valid) / len(cited) if cited else float(not retrieved)
    citation_coverage = len(set(valid)) / len(retrieved) if retrieved else 0.0

    return {
        "citation_validity": citation_validity,
        "citation_coverage": citation_coverage,
        "abstention_accuracy": float(
            expected_insufficient_evidence == actual_insufficient_evidence
        ),
    }


def aggregate_metrics(
    results: Sequence[dict[str, Any]],
) -> dict[str, float]:
    """Calculate arithmetic means for a collection of evaluation results."""

    if not results:
        raise ValueError("At least one evaluation result is required.")

    metric_names = sorted(
        {
            key
            for result in results
            for key, value in result.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
    )

    return {
        name: sum(float(result[name]) for result in results if name in result)
        / sum(name in result for result in results)
        for name in metric_names
    }
