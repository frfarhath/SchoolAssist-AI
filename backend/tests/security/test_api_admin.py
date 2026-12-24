# backend/tests/security/test_api_admin.py
"""Authorization tests for the current session-cookie security model."""

from fastapi.testclient import TestClient

from app.main import app


def test_documents_api_rejects_anonymous_request(fake_db_session):
    with TestClient(app) as client:
        response = client.get("/api/v1/documents")
    assert response.status_code == 401


def test_teacher_cannot_access_document_management(authenticate):
    authenticate(role="teacher")
    with TestClient(app) as client:
        response = client.get("/api/v1/documents")
    assert response.status_code == 403


def test_staff_cannot_access_document_management(authenticate):
    authenticate(role="staff")
    with TestClient(app) as client:
        response = client.get("/api/v1/documents")
    assert response.status_code == 403


def test_administrator_can_pass_document_authorization(authenticate, fake_db_session):
    authenticate(role="administrator")
    with TestClient(app) as client:
        response = client.get("/api/v1/documents")
    assert response.status_code == 200
    assert response.json() == []


def test_history_api_rejects_anonymous_request(fake_db_session):
    with TestClient(app) as client:
        response = client.get("/api/v1/history")
    assert response.status_code == 401


def test_teacher_history_query_is_scoped_to_current_user(authenticate, fake_db_session):
    authenticate(role="teacher", user_id="teacher-1")
    with TestClient(app) as client:
        response = client.get("/api/v1/history")
    assert response.status_code == 200
    assert len(fake_db_session.statements) == 1
    where_clause = str(fake_db_session.statements[0].whereclause)
    assert "query_history.user_id" in where_clause


def test_administrator_history_query_is_not_restricted_to_one_user(
    authenticate, fake_db_session
):
    authenticate(role="administrator", user_id="admin-1")
    with TestClient(app) as client:
        response = client.get("/api/v1/history")
    assert response.status_code == 200
    assert len(fake_db_session.statements) == 1
    assert fake_db_session.statements[0].whereclause is None
