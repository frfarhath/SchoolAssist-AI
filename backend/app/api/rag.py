# backend/app/api/rag.py

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.db.session import record_query
from app.rag.exceptions import AnswerGenerationError, RAGConfigurationError
from app.rag.factory import create_rag_service
from app.rag.service import RAGService
from app.schemas.rag import RAGAskRequest, RAGAskResponse
from app.security.prompt_safety import PromptInjectionError
from app.security.session_auth import CurrentUser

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
    request_scope: Request,
    service: Annotated[RAGService, Depends(get_rag_service)],
    user: CurrentUser,
) -> RAGAskResponse:
    """Answer a student question using indexed official school documents."""

    try:
        response = await service.ask(request.question)
        await record_query(
            request=request_scope,
            question=request.question,
            answer=response.model_dump(mode="json"),
            mode="rag",
            user_id=user.id,
        )
        return response
    except PromptInjectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The question contains instruction-like content that cannot be processed.",
        ) from exc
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
