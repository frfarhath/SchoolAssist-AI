# backend/tests/unit/test_health.py
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_success() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_endpoint_contains_application_name() -> None:
    response = client.get("/health")

    assert response.json()["application"] == "SchoolAssist AI"


def test_health_endpoint_contains_environment() -> None:
    response = client.get("/health")

    assert response.json()["environment"] == "development"
