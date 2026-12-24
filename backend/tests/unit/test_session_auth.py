# backend/tests/unit/test_session_auth.py
import pytest

from app.security.session_auth import (
    hash_password,
    issue_session_token,
    verify_password,
)


def test_password_hash_is_salted_and_verifiable() -> None:
    password = "SchoolAssist-Strong-Password-2026!"
    first = hash_password(password)
    second = hash_password(password)

    assert first != second
    assert verify_password(password, first)
    assert verify_password(password, second)
    assert not verify_password("incorrect-password", first)


@pytest.mark.parametrize("password", ["short", ""])
def test_password_hash_rejects_weak_passwords(password: str) -> None:
    with pytest.raises(ValueError):
        hash_password(password)


def test_session_tokens_are_high_entropy_and_unique() -> None:
    first = issue_session_token()
    second = issue_session_token()

    assert len(first) >= 64
    assert first != second
