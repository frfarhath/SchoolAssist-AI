# backend/app/observability/events.py

"""Privacy-conscious structured JSON logging for execution telemetry."""

import json
import logging
import math
import re
from collections.abc import Mapping
from typing import Any

logger = logging.getLogger("schoolassist.observability")

_ALLOWED_NUMERIC_FIELDS = {
    "duration_ms",
    "candidate_count",
    "retrieved_count",
    "evidence_count",
    "retry_count",
    "retrieval_attempts",
    "confidence",
}

_ALLOWED_OUTCOMES = {
    "completed",
    "insufficient_evidence",
    "failed",
}

_ALLOWED_ERROR_TYPES = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_ALLOWED_EVENT_NAMES = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")


def log_event(
    event_name: str,
    attributes: Mapping[str, Any] | None = None,
) -> None:
    """Emit allowlisted telemetry without accepting arbitrary user content."""

    if not _ALLOWED_EVENT_NAMES.fullmatch(event_name):
        raise ValueError("event_name must be a valid internal event identifier.")

    safe_attributes: dict[str, int | float | str] = {}

    for key, value in (attributes or {}).items():
        if key in _ALLOWED_NUMERIC_FIELDS:
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            ):
                safe_attributes[key] = value
        elif key == "outcome" and isinstance(value, str) and value in _ALLOWED_OUTCOMES:
            safe_attributes[key] = value
        elif (
            key == "error_type" and isinstance(value, str) and _ALLOWED_ERROR_TYPES.fullmatch(value)
        ):
            safe_attributes[key] = value

    payload = {
        "event": event_name,
        "attributes": safe_attributes,
    }

    logger.info(
        "%s",
        json.dumps(payload, ensure_ascii=True, sort_keys=True),
    )
