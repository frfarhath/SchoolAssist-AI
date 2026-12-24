# backend/tests/unit/test_email.py
import asyncio
import smtplib
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from app.services import email


def smtp_settings():
    return SimpleNamespace(
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_username="sender@gmail.com",
        smtp_password=SecretStr("test-app-password"),
        smtp_from_email="sender@gmail.com",
        smtp_timeout_seconds=20,
    )


class FakeSMTP:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.started_tls = False
        self.logged_in = False
        self.sent_message = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def ehlo(self):
        return None

    def starttls(self, **kwargs):
        self.started_tls = True

    def login(self, username, password):
        self.logged_in = True
        assert username == "sender@gmail.com"
        assert password == "test-app-password"

    def send_message(self, message):
        self.sent_message = message


def test_send_smtp_sends_secure_invitation(monkeypatch):
    fake_smtp = FakeSMTP()

    monkeypatch.setattr(email, "get_settings", smtp_settings)
    monkeypatch.setattr(
        email.smtplib,
        "SMTP",
        lambda *args, **kwargs: fake_smtp,
    )

    message_id = email._send_smtp(
        "teacher@example.com",
        "Test Teacher",
        "teacher",
        "https://example.com/setup/test-token",
    )

    assert message_id
    assert fake_smtp.started_tls is True
    assert fake_smtp.logged_in is True

    message = fake_smtp.sent_message
    assert message["To"] == "teacher@example.com"
    assert message["From"] == "sender@gmail.com"
    assert message["Subject"] == "Your SchoolAssist account invitation"
    assert "24 hours" in message.get_body(preferencelist=("plain",)).get_content()

    html = message.get_body(preferencelist=("html",)).get_content()
    assert "Test Teacher" in html
    assert "https://example.com/setup/test-token" in html


def test_send_smtp_rejects_refused_recipient(monkeypatch):
    class RefusingSMTP(FakeSMTP):
        def send_message(self, message):
            self.sent_message = message
            return {
                "teacher@example.com": (550, b"Mailbox unavailable")
            }

    monkeypatch.setattr(email, "get_settings", smtp_settings)
    monkeypatch.setattr(
        email.smtplib,
        "SMTP",
        lambda *args, **kwargs: RefusingSMTP(),
    )

    with pytest.raises(RuntimeError, match="could not be sent"):
        email._send_smtp(
            "teacher@example.com",
            "Test Teacher",
            "teacher",
            "https://example.com/setup/token",
        )

def test_send_smtp_rejects_missing_configuration(monkeypatch):
    settings = smtp_settings()
    settings.smtp_password = None

    monkeypatch.setattr(email, "get_settings", lambda: settings)

    with pytest.raises(RuntimeError, match="not configured"):
        email._send_smtp(
            "teacher@example.com",
            "Test Teacher",
            "teacher",
            "https://example.com/setup/token",
        )


def test_send_smtp_wraps_smtp_authentication_failure(monkeypatch):
    class FailingSMTP(FakeSMTP):
        def login(self, username, password):
            raise smtplib.SMTPAuthenticationError(535, b"Authentication failed")

    monkeypatch.setattr(email, "get_settings", smtp_settings)
    monkeypatch.setattr(
        email.smtplib,
        "SMTP",
        lambda *args, **kwargs: FailingSMTP(),
    )

    with pytest.raises(RuntimeError, match="could not be sent"):
        email._send_smtp(
            "teacher@example.com",
            "Test Teacher",
            "teacher",
            "https://example.com/setup/token",
        )


def test_send_invitation_runs_smtp_in_thread(monkeypatch):
    captured = {}

    def fake_send_smtp(to_email, full_name, role, setup_url):
        captured["args"] = (to_email, full_name, role, setup_url)
        return "test-message-id"

    monkeypatch.setattr(email, "_send_smtp", fake_send_smtp)

    result = asyncio.run(
        email.send_invitation(
            "staff@example.com",
            "Test Staff",
            "staff",
            "https://example.com/setup/token",
        )
    )

    assert result == "test-message-id"
    assert captured["args"] == (
        "staff@example.com",
        "Test Staff",
        "staff",
        "https://example.com/setup/token",
    )

