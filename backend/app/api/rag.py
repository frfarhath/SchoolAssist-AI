# backend/app/api/rag.py

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.rag.exceptions import AnswerGenerationError, RAGConfigurationError
from app.rag.factory import create_rag_service
from app.rag.service import RAGService
from app.schemas.rag import RAGAskRequest, RAGAskResponse

router = APIRouter(prefix="/ask", tags=["RAG"])


@lru_cache
def get_rag_service() -> RAGService:
    """Create and cache the configured RAG service."""

    return create_rag_service()


@router.post(
    "",
    response_model=RAGAskResponse,
    status_code=status.HTTP_200_OK,
)
async def ask_question(
    request: RAGAskRequest,
    service: Annotated[RAGService, Depends(get_rag_service)],
) -> RAGAskResponse:
    """Answer a student question using indexed official school documents."""

    try:
        return await service.ask(request.question)
    except AnswerGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The answer service could not generate a validated response.",
        ) from exc
    except RAGConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The RAG service is not configured.",
        ) from exc
