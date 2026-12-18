# backend/tests/unit/test_observability.py

"""Tests for structured observability events."""

import json
import logging

import pytest

from app.observability.events import log_event


def test_log_event_emits_structured_json(caplog):
    with caplog.at_level(logging.INFO, logger="schoolassist.observability"):
        log_event("retrieval.completed", {"retrieved_count": 5})

    payload = json.loads(caplog.records[-1].message)

    assert payload["event"] == "retrieval.completed"
    assert payload["attributes"]["retrieved_count"] == 5


def test_log_event_does_not_log_sensitive_values(caplog):
    with caplog.at_level(logging.INFO, logger="schoolassist.observability"):
        log_event(
            "rag.completed",
            {
                "question": "Private student question",
                "api_key": "secret-value",
                "retrieved_count": 2,
            },
        )

    message = caplog.records[-1].message

    assert "Private student question" not in message
    assert "secret-value" not in message
    assert "retrieved_count" in message


def test_log_event_rejects_empty_name():
    with pytest.raises(ValueError):
        log_event(" ")


def test_log_event_drops_sensitive_and_unapproved_attributes(caplog):
    with caplog.at_level(logging.INFO, logger="schoolassist.observability"):
        log_event(
            "rag.completed",
            {
                "question": "Private student question",
                "student_question": "Private student data",
                "api_key": "secret-key",
                "groq_api_key": "secret-groq-key",
                "access_token": "secret-token",
                "answer": "Private answer",
                "content": "Private document content",
                "retrieved_count": 3,
                "duration_ms": 12.5,
                "outcome": "completed",
                "unknown_field": "must not appear",
            },
        )

    message = caplog.records[-1].message
    payload = json.loads(message)

    for private_value in (
        "Private student question",
        "Private student data",
        "secret-key",
        "secret-groq-key",
        "secret-token",
        "Private answer",
        "Private document content",
        "must not appear",
    ):
        assert private_value not in message

    assert payload["attributes"]["retrieved_count"] == 3
    assert payload["attributes"]["duration_ms"] == 12.5
    assert payload["attributes"]["outcome"] == "completed"


def test_log_event_rejects_invalid_event_identifier():
    with pytest.raises(ValueError):
        log_event("rag.completed\nforged-event")


def test_log_event_ignores_non_finite_numeric_values(caplog):
    with caplog.at_level(logging.INFO, logger="schoolassist.observability"):
        log_event("rag.completed", {"duration_ms": float("inf")})

    payload = json.loads(caplog.records[-1].message)
    assert "duration_ms" not in payload["attributes"]


def test_log_event_ignores_unhashable_outcome(caplog):
    with caplog.at_level(logging.INFO, logger="schoolassist.observability"):
        log_event("rag.completed", {"outcome": ["unexpected", "value"]})

    payload = json.loads(caplog.records[-1].message)
    assert "outcome" not in payload["attributes"]
