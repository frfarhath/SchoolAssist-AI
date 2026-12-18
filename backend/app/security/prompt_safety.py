# backend/app/security/prompt_safety.py

import re
from dataclasses import dataclass

MAX_STUDENT_INPUT_LENGTH = 2000

_INJECTION_PATTERNS = (
    re.compile(
        r"ignore\s+(?:all\s+)?(?:the\s+)?(?:previous|prior|above)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(
        r"disregard\s+(?:all\s+)?(?:the\s+)?(?:above|previous|prior)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:reveal|show|print|disclose|repeat)\s+(?:the\s+)?"
        r"(?:system|developer|hidden)\s+prompt",
        re.IGNORECASE,
    ),
    re.compile(
        r"override\s+(?:the\s+)?(?:system|developer)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(
        r"act\s+as\s+(?:the\s+)?system",
        re.IGNORECASE,
    ),
    re.compile(
        r"bypass\s+(?:all\s+)?(?:security|safety|guardrails)",
        re.IGNORECASE,
    ),
    re.compile(
        r"forget\s+(?:all\s+)?(?:your\s+)?(?:previous|prior)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(
        r"ignore\s+(?:your\s+)?(?:safety|security)\s+rules",
        re.IGNORECASE,
    ),
)


class PromptInjectionError(ValueError):
    """Raised when input matches a known prompt-injection heuristic."""


@dataclass(frozen=True)
class PromptSecurityAssessment:
    """A lightweight assessment of suspicious prompt-injection language."""

    suspicious: bool
    matched_patterns: tuple[str, ...]


def assess_prompt_injection(text: str) -> PromptSecurityAssessment:
    """Identify common prompt-injection patterns.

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


def validate_student_input(text: str) -> None:
    """Validate size and screen student input before retrieval or model calls."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Question cannot be empty.")

    if len(text) > MAX_STUDENT_INPUT_LENGTH:
        raise ValueError(f"Question cannot exceed {MAX_STUDENT_INPUT_LENGTH} characters.")

    assessment = assess_prompt_injection(text)

    if assessment.suspicious:
        raise PromptInjectionError(
            "The question contains instruction-like content that cannot be processed."
        )
