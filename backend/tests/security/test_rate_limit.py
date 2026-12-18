# backend/tests/security/test_rate_limit.py

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.security.rate_limit import RateLimitMiddleware


def test_rate_limit_returns_429_after_configured_limit() -> None:
    app = FastAPI()
    app.add_middleware(
        RateLimitMiddleware,
        max_requests=2,
        window_seconds=60,
        exempt_paths=(),
    )

    @app.get("/resource")
    async def resource() -> dict[str, str]:
        return {"status": "ok"}

    with TestClient(app) as client:
        assert client.get("/resource").status_code == 200
        assert client.get("/resource").status_code == 200

        blocked = client.get("/resource")

        assert blocked.status_code == 429
        assert blocked.json()["detail"] == ("Too many requests. Please try again later.")
        assert "Retry-After" in blocked.headers


def test_exempt_path_is_not_rate_limited() -> None:
    app = FastAPI()
    app.add_middleware(
        RateLimitMiddleware,
        max_requests=1,
        window_seconds=60,
        exempt_paths=("/health",),
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
