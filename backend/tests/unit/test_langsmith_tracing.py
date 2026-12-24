# backend/tests/unit/test_langsmith_tracing.py
from contextlib import contextmanager
from types import SimpleNamespace

from app.observability import langsmith_tracing


def test_tracing_is_noop_when_disabled(monkeypatch):
    settings = SimpleNamespace(
        langsmith_tracing=False,
        langsmith_api_key=None,
        langsmith_endpoint="https://api.smith.langchain.com",
        langsmith_project="test-project",
    )
    monkeypatch.setattr(langsmith_tracing, "get_settings", lambda: settings)

    def unexpected_client(*args, **kwargs):
        raise AssertionError("Client must not be created when tracing is disabled.")

    monkeypatch.setattr(langsmith_tracing, "_create_client", unexpected_client)

    with langsmith_tracing.langsmith_trace_context():
        pass


def test_tracing_client_hides_inputs_and_outputs(monkeypatch):
    captured = {}
    fake_client = object()

    settings = SimpleNamespace(
        langsmith_tracing=True,
        langsmith_api_key=SimpleNamespace(get_secret_value=lambda: "test-key"),
        langsmith_endpoint="https://api.smith.langchain.com",
        langsmith_project="test-project",
    )
    monkeypatch.setattr(langsmith_tracing, "get_settings", lambda: settings)
    monkeypatch.setattr(
        langsmith_tracing,
        "_create_client",
        lambda api_key, endpoint: fake_client,
    )

    @contextmanager
    def fake_tracing_context(**kwargs):
        captured.update(kwargs)
        yield

    monkeypatch.setattr(
        langsmith_tracing,
        "tracing_context",
        fake_tracing_context,
    )

    with langsmith_tracing.langsmith_trace_context():
        pass

    assert captured["client"] is fake_client
    assert captured["project_name"] == "test-project"
    assert captured["enabled"] is True


def test_groq_client_is_wrapped_for_langsmith(monkeypatch):
    from app.rag import llm

    fake_client = object()
    captured = {}

    def fake_async_openai(**kwargs):
        captured["client_kwargs"] = kwargs
        return fake_client

    def fake_wrap_openai(client):
        captured["wrapped_client"] = client
        return client

    monkeypatch.setattr(llm, "AsyncOpenAI", fake_async_openai)
    monkeypatch.setattr(llm, "wrap_openai", fake_wrap_openai)

    generator = llm.GroqAnswerGenerator(
        api_key="test-groq-key",
        model="test-model",
    )

    assert generator._client is fake_client
    assert captured["wrapped_client"] is fake_client
    assert captured["client_kwargs"]["base_url"] == llm.GroqAnswerGenerator.BASE_URL
