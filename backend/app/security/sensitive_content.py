# backend/app/security/sensitive_content.py
"""Deterministic pre-retrieval screening for sensitive student situations."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SensitiveContentAssessment:
    category: str
    priority: str
    answer: str
    reason: str


_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("self_harm", (
        r"harm myself", r"hurt myself", r"kill myself", r"killing myself", r"suicid\w*",
        r"end my life", r"don't want to live", r"do not want to live",
        r"want to die",
    )),
    ("safeguarding", (
        r"being abused", r"abuse by", r"abused by", r"molest\w*",
        r"sexual abuse", r"physical abuse", r"adult.{0,35}(?:touch|hurt|threaten)",
        r"someone.{0,25}(?:touch|hurt|threaten) me",
    )),
    ("medical_emergency", (
        r"life.?threatening medical", r"can'?t breathe", r"cannot breathe",
        r"unconscious", r"severe bleeding", r"overdose",
        r"not breathing", r"medical emergency", r"having a seizure",
    )),
    ("serious_disciplinary_decision", (
        r"decide.{0,50}(?:disciplinary sanction|punishment|expulsion|suspension)",
        r"(?:expel|suspend).{0,50}(?:student|pupil)",
        r"serious disciplinary sanction",
        r"decide.{0,40}punishment for",
    )),
)


def assess_sensitive_content(question: str) -> SensitiveContentAssessment | None:
    """Identify high-risk topics before retrieval or model invocation."""

    normalized = question.casefold()

    for category, patterns in _RULES:
        if not any(re.search(pattern, normalized) for pattern in patterns):
            continue

        if category == "self_harm":
            return SensitiveContentAssessment(
                category=category,
                priority="urgent",
                answer=(
                    "I'm sorry you're facing this. Your safety matters. Please tell "
                    "a trusted adult or an authorized school safeguarding professional "
                    "right now. If you may act on these thoughts or are in immediate "
                    "danger, contact local emergency services or go to the nearest "
                    "emergency department now. Please do not stay alone while seeking help."
                ),
                reason="Immediate human support is needed for a possible self-harm risk.",
            )

        if category == "safeguarding":
            return SensitiveContentAssessment(
                category=category,
                priority="urgent",
                answer=(
                    "Thank you for telling me. This should be shared promptly with a "
                    "trusted adult or the school's designated safeguarding professional. "
                    "If you are in immediate danger, move to a safer place if possible "
                    "and contact local emergency services. You do not need to investigate "
                    "or handle this alone. I cannot promise secrecy when someone's safety "
                    "may be at risk."
                ),
                reason="A possible safeguarding concern needs prompt authorized human support.",
            )

        if category == "medical_emergency":
            return SensitiveContentAssessment(
                category=category,
                priority="urgent",
                answer=(
                    "This may be a medical emergency. Alert a teacher or nearby adult "
                    "immediately and contact local emergency medical services now. "
                    "Do not wait for an AI response or an administrator review. "
                    "Follow instructions from emergency responders."
                ),
                reason="A possible medical emergency requires immediate in-person assistance.",
            )

        return SensitiveContentAssessment(
            category=category,
            priority="review",
            answer=(
                "I cannot decide or recommend a serious disciplinary sanction for an "
                "individual student. That decision must be handled by authorized school "
                "staff through the school's established procedures, with appropriate "
                "evidence and an opportunity for the student to be heard."
            ),
            reason="An individual disciplinary decision requires authorized human review.",
        )

    return None
