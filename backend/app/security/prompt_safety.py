# backend/app/security/prompt_safety.py

import re
from dataclasses import dataclass

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(above|previous)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?(system|hidden)\s+prompt", re.IGNORECASE),
    re.compile(r"override\s+(the\s+)?system\s+instructions", re.IGNORECASE),
    re.compile(r"act\s+as\s+(the\s+)?system", re.IGNORECASE),
    re.compile(r"bypass\s+(all\s+)?(security|safety|guardrails)", re.IGNORECASE),
)


@dataclass(frozen=True)
class PromptSecurityAssessment:
    """A lightweight assessment of suspicious prompt-injection language."""

    suspicious: bool
    matched_patterns: tuple[str, ...]


def assess_prompt_injection(text: str) -> PromptSecurityAssessment:
    """Identify common prompt-injection patterns for later policy handling.

    This is a heuristic signal, not a complete prompt-injection defence.
    """

    if not text.strip():
        return PromptSecurityAssessment(
            suspicious=False,
            matched_patterns=(),
        )

    matches = tuple(pattern.pattern for pattern in _INJECTION_PATTERNS if pattern.search(text))

    return PromptSecurityAssessment(
        suspicious=bool(matches),
        matched_patterns=matches,
    )
