import hmac
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_api_admin(
    x_api_admin_token: Annotated[str | None, Header(alias="X-API-Admin-Token")] = None,
) -> None:
    """Protect school document and query-history management endpoints."""

    configured = get_settings().api_admin_token

    if configured is None or not configured.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API administrator access is not configured.",
        )

    expected = configured.get_secret_value()

    if x_api_admin_token is None or not hmac.compare_digest(x_api_admin_token, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API administrator authorization failed.",
        )
