# backend/app/main.py

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import RequestResponseEndpoint

from app.api.agentic import router as agentic_router
from app.api.assistance import router as assistance_router
from app.api.auth import router as auth_router
from app.api.conversations import router as conversations_router
from app.api.documents import router as documents_router
from app.api.history import router as history_router
from app.api.hitl import router as hitl_router
from app.api.rag import router as rag_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.schemas.health import HealthResponse
from app.security.rate_limit import RateLimitMiddleware

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Release any lazily initialized checkpoint connection on shutdown."""

    try:
        yield
    finally:
        manager = getattr(application.state, "hitl_manager", None)
        if manager is not None:
            try:
                await manager.close()
            except Exception:
                import logging

                logging.getLogger(__name__).exception("HITL manager shutdown failed.")

        engine = getattr(application.state, "database_engine", None)
        if engine is not None:
            try:
                await engine.dispose()
            except Exception:
                import logging

                logging.getLogger(__name__).exception("Database engine shutdown failed.")


app = FastAPI(
    title=settings.app_name,
    description="Agentic RAG school policy and student support assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.api_rate_limit_requests,
    window_seconds=settings.api_rate_limit_window_seconds,
)


@app.middleware("http")
async def enforce_request_origin(request: Request, call_next: RequestResponseEndpoint) -> Response:
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin:
            expected = urlsplit(settings.frontend_url)
            supplied = urlsplit(origin)
            if (supplied.scheme, supplied.netloc) != (expected.scheme, expected.netloc):
                from fastapi.responses import JSONResponse

                return JSONResponse(
                    status_code=403,
                    content={"detail": "Cross-origin request rejected."},
                )
    return await call_next(request)


app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(rag_router, prefix=settings.api_v1_prefix)
app.include_router(agentic_router, prefix=settings.api_v1_prefix)
app.include_router(hitl_router, prefix=settings.api_v1_prefix)
app.include_router(documents_router, prefix=settings.api_v1_prefix)
app.include_router(history_router, prefix=settings.api_v1_prefix)
app.include_router(conversations_router, prefix=settings.api_v1_prefix)
app.include_router(assistance_router, prefix=settings.api_v1_prefix)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        application=settings.app_name,
        environment=settings.app_env,
    )
