import asyncio
import json
import logging
from html import escape
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _send_resend(to_email: str, full_name: str, role: str, setup_url: str) -> str:
    settings = get_settings()
    if not settings.resend_api_key or not settings.resend_from_email:
        raise RuntimeError(
            "Resend is not configured. Set RESEND_API_KEY and RESEND_FROM_EMAIL."
        )
    payload = {
        "from": settings.resend_from_email,
        "to": [to_email],
        "subject": "Your SchoolAssist account invitation",
        "html": f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;color:#24364b">
          <h2>Welcome to SchoolAssist AI</h2>
          <p>Hello {escape(full_name)},</p>
          <p>Your school has created a <strong>{escape(role.title())}</strong>
          account for {escape(to_email)}.</p>
          <p>Use the secure button below to set your password and activate your account.</p>
          <p><a href="{setup_url}" style="display:inline-block;padding:12px 20px;
          background:#3975a8;color:white;text-decoration:none;border-radius:6px">
          Set up your account</a></p>
          <p>This one-time link expires in 24 hours. If you did not expect this
          invitation, contact your school administrator.</p>
          <p>SchoolAssist AI</p>
        </div>""",
    }
    request = Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {settings.resend_api_key.get_secret_value()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read())
            return str(result.get("id", "accepted"))
    except (HTTPError, URLError, TimeoutError) as exc:
        logger.exception("Resend invitation delivery failed.")
        raise RuntimeError("Invitation email could not be sent.") from exc


async def send_invitation(
    to_email: str, full_name: str, role: str, setup_url: str
) -> str:
    return await asyncio.to_thread(_send_resend, to_email, full_name, role, setup_url)
