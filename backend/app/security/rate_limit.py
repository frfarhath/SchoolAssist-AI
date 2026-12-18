# backend/app/security/rate_limit.py

import asyncio
import time

from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-process fixed-window rate limiter.

    This protects a single application process. Multi-worker deployments
    should use a shared store such as Redis for coordinated rate limits.
    """

    def __init__(
        self,
        app: ASGIApp,
        max_requests: int = 60,
        window_seconds: int = 60,
        exempt_paths: tuple[str, ...] = ("/health",),
    ) -> None:
        super().__init__(app)

        if max_requests < 1:
            raise ValueError("max_requests must be positive.")

        if window_seconds < 1:
            raise ValueError("window_seconds must be positive.")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.exempt_paths = exempt_paths
        self._windows: dict[str, tuple[float, int]] = {}
        self._lock = asyncio.Lock()

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.url.path in self.exempt_paths:
            return await call_next(request)

        client = request.client
        client_key = client.host if client is not None else "unknown"
        now = time.monotonic()

        async with self._lock:
            window_start, count = self._windows.get(
                client_key,
                (now, 0),
            )

            if now - window_start >= self.window_seconds:
                window_start = now
                count = 0

            if count >= self.max_requests:
                retry_after = max(
                    1,
                    int(self.window_seconds - (now - window_start)),
                )
                blocked = True
            else:
                count += 1
                self._windows[client_key] = (window_start, count)
                blocked = False
                retry_after = 0

            if len(self._windows) > 10000:
                self._windows = {
                    key: value
                    for key, value in self._windows.items()
                    if now - value[0] < self.window_seconds
                }

        if blocked:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
