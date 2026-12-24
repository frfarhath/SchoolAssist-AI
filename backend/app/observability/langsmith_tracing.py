# backend/app/observability/langsmith_tracing.py
"""Optional, privacy-conscious LangSmith tracing."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from langsmith import Client, tracing_context

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _create_client(api_key: str, endpoint: str) -> Client:
    """Create one LangSmith client with trace content hidden."""
    return Client(
        api_url=endpoint,
        api_key=api_key,
        hide_inputs=True,
        hide_outputs=True,
    )


@contextmanager
def langsmith_trace_context() -> Iterator[None]:
    """Enable a private LangSmith trace when explicitly configured."""

    settings = get_settings()

    if not settings.langsmith_tracing or settings.langsmith_api_key is None:
        yield
        return

    try:
        client = _create_client(
            settings.langsmith_api_key.get_secret_value(),
            settings.langsmith_endpoint,
        )
    except Exception as exc:
        logger.warning(
            "LangSmith client initialization failed; tracing is disabled for this run (%s).",
            type(exc).__name__,
        )
        yield
        return

    with tracing_context(
        client=client,
        project_name=settings.langsmith_project,
        enabled=True,
    ):
        yield
