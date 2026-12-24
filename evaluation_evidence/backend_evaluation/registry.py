# evaluation_evidence/backend_evaluation/registry.py
"""Small explicit registry for supported evaluation task types."""

from collections.abc import Callable
from typing import Any

Evaluator = Callable[..., Any]

_EVALUATORS: dict[str, Evaluator] = {}


def register_evaluator(name: str) -> Callable[[Evaluator], Evaluator]:
    if not name.strip():
        raise ValueError("Evaluator name cannot be empty.")

    def decorator(evaluator: Evaluator) -> Evaluator:
        if name in _EVALUATORS:
            raise ValueError(f"Evaluator '{name}' is already registered.")
        _EVALUATORS[name] = evaluator
        return evaluator

    return decorator


def get_evaluator(name: str) -> Evaluator:
    try:
        return _EVALUATORS[name]
    except KeyError as exc:
        raise KeyError(f"Unknown evaluator '{name}'. Available: {sorted(_EVALUATORS)}") from exc


def registered_evaluators() -> tuple[str, ...]:
    return tuple(sorted(_EVALUATORS))
