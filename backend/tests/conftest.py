# backend/tests/conftest.py
"""Shared API fixtures for session-authenticated integration tests."""

from collections.abc import Generator
from typing import Any

import pytest

from app.db.models import HumanRunOwner, User
from app.db.session import get_db_session
from app.main import app
from app.security.session_auth import get_current_user


class FakeScalarResult:
    def __init__(self, values: list[Any]) -> None:
        self.values = values

    def all(self) -> list[Any]:
        return self.values


class FakeAsyncSession:
    def __init__(self) -> None:
        self.owners: dict[str, HumanRunOwner] = {}
        self.statements: list[Any] = []
        self.added: list[Any] = []

    async def get(self, model: type[Any], identifier: str) -> Any:
        if model is HumanRunOwner:
            return self.owners.get(identifier)
        return None

    async def scalars(self, statement: Any) -> FakeScalarResult:
        self.statements.append(statement)
        return FakeScalarResult([])

    async def scalar(self, statement: Any) -> Any:
        self.statements.append(statement)
        return None

    def add(self, value: Any) -> None:
        self.added.append(value)

    async def commit(self) -> None:
        return None

    async def refresh(self, value: Any) -> None:
        return None


@pytest.fixture(autouse=True)
def reset_dependency_overrides() -> Generator[None, None, None]:
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def authenticate() -> Generator[Any, None, None]:
    def override(role: str = "teacher", user_id: str = "test-user") -> User:
        user = User(
            id=user_id,
            email=f"{user_id}@example.test",
            full_name="Test User",
            role=role,
            is_active=True,
            password_hash="test-password-hash",
            invitation_status="accepted",
        )
        app.dependency_overrides[get_current_user] = lambda: user
        return user

    yield override


@pytest.fixture
def fake_db_session() -> Generator[FakeAsyncSession, None, None]:
    session = FakeAsyncSession()

    async def override_session() -> Generator[FakeAsyncSession, None, None]:
        yield session

    app.dependency_overrides[get_db_session] = override_session
    yield session
