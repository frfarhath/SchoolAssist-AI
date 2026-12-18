from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.schemas.health import HealthResponse

settings = get_settings()

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    description="Agentic RAG school policy and student support assistant",
    version="0.1.0",
)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        application=settings.app_name,
        environment=settings.app_env,
    )
