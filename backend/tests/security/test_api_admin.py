from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import app
from app.security import api_admin


def configure_settings(
    monkeypatch: Any,
    token: str | None,
) -> None:
    settings = type(
        "TestSettings",
        (),
        {
            "api_admin_token": SecretStr(token) if token else None,
        },
    )()

    monkeypatch.setattr(
        api_admin,
        "get_settings",
        lambda: settings,
    )


def test_documents_api_fails_closed_without_admin_configuration(
    monkeypatch: Any,
) -> None:
    configure_settings(monkeypatch, None)

    with TestClient(app) as client:
        response = client.get("/api/v1/documents")

    assert response.status_code == 503


def test_history_api_fails_closed_without_admin_configuration(
    monkeypatch: Any,
) -> None:
    configure_settings(monkeypatch, None)

    with TestClient(app) as client:
        response = client.get("/api/v1/history")

    assert response.status_code == 503


def test_documents_api_rejects_missing_admin_token(
    monkeypatch: Any,
) -> None:
    configure_settings(monkeypatch, "test-api-admin-secret")

    with TestClient(app) as client:
        response = client.get("/api/v1/documents")

    assert response.status_code == 403


def test_history_api_rejects_incorrect_admin_token(
    monkeypatch: Any,
) -> None:
    configure_settings(monkeypatch, "test-api-admin-secret")

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/history",
            headers={"X-API-Admin-Token": "incorrect-token"},
        )

    assert response.status_code == 403


def test_documents_api_accepts_admin_token_before_database_check(
    monkeypatch: Any,
) -> None:
    configure_settings(monkeypatch, "test-api-admin-secret")

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/documents",
            headers={"X-API-Admin-Token": "test-api-admin-secret"},
        )

    # The configured token passes authorization. The request then reaches
    # the database dependency, which returns 503 if DATABASE_URL is absent.
    assert response.status_code in {200, 503}
    if response.status_code == 503:
        assert "Database is not configured" in response.json()["detail"]
