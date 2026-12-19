# backend/app/api/agentic.py

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.agentic.factory import create_agentic_rag_workflow
from app.agentic.workflow import AgenticRAGWorkflow
from app.db.session import record_query
from app.rag.exceptions import AnswerGenerationError, RAGConfigurationError
from app.schemas.agentic import AgenticRAGResponse
from app.schemas.rag import RAGAskRequest
from app.security.prompt_safety import PromptInjectionError
from app.security.session_auth import CurrentUser

router = APIRouter(prefix="/agentic/ask", tags=["Agentic RAG"])


@lru_cache
def get_agentic_workflow() -> AgenticRAGWorkflow:
    """Create and cache the configured agentic workflow."""

    return create_agentic_rag_workflow()


@router.post(
    "",
    response_model=AgenticRAGResponse,
    status_code=status.HTTP_200_OK,
)
async def ask_agentic_question(
    request: RAGAskRequest,
    request_scope: Request,
    workflow: Annotated[AgenticRAGWorkflow, Depends(get_agentic_workflow)],
    user: CurrentUser,
) -> AgenticRAGResponse:
    """Answer a student question using the LangGraph workflow."""

    try:
        response = await workflow.ask(request.question)
        await record_query(
            request=request_scope,
            question=request.question,
            answer=response.model_dump(mode="json"),
            mode="agentic",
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
            detail="The Agentic RAG workflow could not generate a validated response.",
        ) from exc
    except RAGConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The Agentic RAG service is not configured.",
        ) from exc
