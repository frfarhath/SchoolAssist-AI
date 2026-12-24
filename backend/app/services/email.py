# backend/app/services/email.py
import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid
from html import escape

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _send_smtp(to_email: str, full_name: str, role: str, setup_url: str) -> str:
    settings = get_settings()

    if (
        not settings.smtp_username
        or not settings.smtp_password
        or not settings.smtp_from_email
    ):
        raise RuntimeError(
            "Gmail SMTP is not configured. Set SMTP_USERNAME, "
            "SMTP_PASSWORD and SMTP_FROM_EMAIL."
        )

    message = EmailMessage()
    message["Subject"] = "Your SchoolAssist account invitation"
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message_id = make_msgid()
    message["Message-ID"] = message_id

    message.set_content(
        f"""Welcome to SchoolAssist AI

Hello {full_name},

Your school has created a {role.title()} account for {to_email}.

Use the following secure link to set your password and activate your account:

{setup_url}

This one-time link expires in 24 hours. If you did not expect this invitation,
contact your school administrator.

SchoolAssist AI
"""
    )

    message.add_alternative(
        f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;color:#24364b">
          <h2>Welcome to SchoolAssist AI</h2>
          <p>Hello {escape(full_name)},</p>
          <p>Your school has created a <strong>{escape(role.title())}</strong>
          account for {escape(to_email)}.</p>
          <p>Use the secure button below to set your password and activate your account.</p>
          <p><a href="{escape(setup_url, quote=True)}"
          style="display:inline-block;padding:12px 20px;
          background:#3975a8;color:white;text-decoration:none;border-radius:6px">
          Set up your account</a></p>
          <p>This one-time link expires in 24 hours. If you did not expect this
          invitation, contact your school administrator.</p>
          <p>SchoolAssist AI</p>
        </div>
        """,
        subtype="html",
    )

    try:
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=settings.smtp_timeout_seconds,
        ) as server:
            server.ehlo()
            server.starttls(context=ssl.create_default_context())
            server.ehlo()
            server.login(
                settings.smtp_username,
                settings.smtp_password.get_secret_value(),
            )
            refused = server.send_message(message)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)

        logger.info(
            "Gmail SMTP accepted invitation message_id=%s",
            message_id,
        )
        return message_id

    except (smtplib.SMTPException, OSError) as exc:
        logger.exception("Gmail SMTP invitation delivery failed.")
        raise RuntimeError("Invitation email could not be sent.") from exc


async def send_invitation(
    to_email: str,
    full_name: str,
    role: str,
    setup_url: str,
) -> str:
    return await asyncio.to_thread(
        _send_smtp,
        to_email,
        full_name,
        role,
        setup_url,
    )


