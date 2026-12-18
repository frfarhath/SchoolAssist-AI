# backend/app/main.py

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.agentic import router as agentic_router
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

    yield

    manager = getattr(application.state, "hitl_manager", None)
    if manager is not None:
        await manager.close()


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

app.include_router(rag_router, prefix=settings.api_v1_prefix)
app.include_router(agentic_router, prefix=settings.api_v1_prefix)
app.include_router(hitl_router, prefix=settings.api_v1_prefix)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        application=settings.app_name,
        environment=settings.app_env,
    )
