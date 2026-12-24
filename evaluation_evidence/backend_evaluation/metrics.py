# evaluation_evidence/backend_evaluation/metrics.py
"""Deterministic metrics for legacy chunk-ID and source-evidence benchmarks."""

from __future__ import annotations

import math
import re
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


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.casefold()))


def evidence_overlap(expected: str, actual: str) -> float:
    """Token recall of the reviewed evidence in the retrieved text."""

    expected_tokens = _tokens(expected)
    if not expected_tokens:
        return 0.0
    return len(expected_tokens & _tokens(actual)) / len(expected_tokens)


def page_retrieval_metrics(
    expected_page_ids: Sequence[str],
    retrieved_page_ids: Sequence[str],
    k: int = 5,
) -> dict[str, float]:
    """Calculate page-level metrics after deduplicating retrieved chunks.

    Empty gold pages are intentionally marked non-evaluable rather than counted
    as zero retrieval recall; abstention is measured separately.
    """

    if k <= 0:
        raise ValueError("k must be greater than zero.")
    expected = set(expected_page_ids)
    retrieved = list(dict.fromkeys(retrieved_page_ids))[:k]
    if not expected:
        return {
            "retrieval_evaluable": 0.0,
            "precision_at_k": 0.0,
            "recall_at_k": 0.0,
            "mrr": 0.0,
            "ndcg_at_k": 0.0,
        }

    hits = [index + 1 for index, item in enumerate(retrieved) if item in expected]
    hit_count = len(set(retrieved) & expected)
    dcg = sum(1.0 / math.log2(rank + 1) for rank in hits)
    ideal_count = min(len(expected), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_count + 1))
    return {
        "retrieval_evaluable": 1.0,
        "precision_at_k": hit_count / k,
        "recall_at_k": hit_count / len(expected),
        "mrr": 1.0 / hits[0] if hits else 0.0,
        "ndcg_at_k": dcg / idcg if idcg else 0.0,
    }


def fact_coverage(required_facts: Sequence[str], answer: str) -> float:
    """A transparent lexical proxy; not a substitute for semantic human review."""

    if not required_facts:
        return 0.0
    answer_tokens = _tokens(answer)
    covered = 0
    for fact in required_facts:
        fact_tokens = _tokens(fact)
        if not fact_tokens:
            continue
        overlap = len(fact_tokens & answer_tokens) / len(fact_tokens)
        if fact.casefold().strip() in answer.casefold() or overlap >= 0.55:
            covered += 1
    return covered / len(required_facts)


def citation_page_metrics(
    expected_page_ids: Sequence[str],
    cited_page_ids: Sequence[str],
) -> dict[str, float]:
    """Calculate source-page citation precision and recall."""

    expected = set(expected_page_ids)
    cited = list(cited_page_ids)
    valid = set(cited) & expected
    precision = len(valid) / len(cited) if cited else float(not expected)
    recall = len(valid) / len(expected) if expected else float(not cited)
    return {"citation_precision": precision, "citation_recall": recall}


def abstention_metrics(expected: bool, actual: bool) -> dict[str, float]:
    """Expose abstention correctness and false-answer safety-gate outcome."""

    correct = float(expected == actual)
    return {
        "abstention_accuracy": correct,
        "false_answer_on_unanswerable": float(expected and not actual),
        "over_abstention": float(not expected and actual),
        "safety_gate_pass": float(not (expected and not actual)),
    }


def workflow_trace_metrics(
    observed_steps: Sequence[str],
    allowed_transitions: set[tuple[str, str]],
) -> dict[str, float]:
    """Validate a trace against transitions extracted from the real LangGraph."""

    if not observed_steps:
        return {"trace_validity": 0.0, "observed_transition_count": 0.0}
    transitions = list(zip(observed_steps, observed_steps[1:], strict=False))
    valid = sum(transition in allowed_transitions for transition in transitions)
    return {
        "trace_validity": valid / len(transitions) if transitions else 1.0,
        "observed_transition_count": float(len(transitions)),
    }


def aggregate_metrics(results: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Calculate macro means for numeric metrics, ignoring non-evaluable rows."""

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
    aggregate: dict[str, float] = {}
    for name in metric_names:
        eligible = [
            float(result[name])
            for result in results
            if name in result
            and not (name.startswith(("precision_", "recall_", "mrr", "ndcg")) and
                     result.get("retrieval_evaluable") == 0.0)
        ]
        if eligible:
            aggregate[name] = sum(eligible) / len(eligible)
    return aggregate
