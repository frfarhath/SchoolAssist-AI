# backend/app/api/hitl.py

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agentic.factory import create_agentic_rag_workflow
from app.agentic.hitl import HumanInTheLoopManager
from app.core.config import get_settings
from app.db.models import HumanRunOwner
from app.db.session import get_db_session
from app.security.session_auth import CurrentUser
from app.schemas.hitl import (
    HumanClarificationRequest,
    HumanReviewRequest,
    HumanRunCreate,
    HumanRunResponse,
)
from app.security.prompt_safety import PromptInjectionError

router = APIRouter(prefix="/agentic/runs", tags=["Human-in-the-Loop"])


AccessDependency = CurrentUser
SessionDependency = Annotated[AsyncSession, Depends(get_db_session)]

async def get_hitl_manager(request: Request) -> HumanInTheLoopManager:
    """Lazily initialize one checkpointed workflow manager per application."""

    lock = getattr(request.app.state, "hitl_manager_lock", None)

    if lock is None:
        lock = asyncio.Lock()
        request.app.state.hitl_manager_lock = lock

    async with lock:
        manager = getattr(request.app.state, "hitl_manager", None)

        if manager is None:
            settings = get_settings()
            manager = HumanInTheLoopManager(
                workflow=create_agentic_rag_workflow(),
                database_path=settings.hitl_checkpoint_path,
                max_clarifications=settings.hitl_max_clarifications,
            )
            await manager.open()
            request.app.state.hitl_manager = manager

    return manager


ManagerDependency = Annotated[HumanInTheLoopManager, Depends(get_hitl_manager)]


@router.post("", response_model=HumanRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    request: HumanRunCreate,
    _access: AccessDependency,
    manager: ManagerDependency,
    session: SessionDependency,
) -> HumanRunResponse:
    try:
        run_id = await manager.start(request.question)
        session.add(HumanRunOwner(run_id=run_id, user_id=_access.id))
        await session.commit()
        return HumanRunResponse.model_validate(await manager.get_run(run_id))
    except PromptInjectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The question contains instruction-like content that cannot be processed.",
        ) from exc


@router.get("/{run_id}", response_model=HumanRunResponse)
async def read_run(
    run_id: str,
    _access: AccessDependency,
    manager: ManagerDependency,
) -> HumanRunResponse:
    try:
        owner = await session.get(HumanRunOwner, run_id)
        if owner is None or (owner.user_id != _access.id and _access.role != "administrator"):
            raise HTTPException(status_code=404, detail="Workflow run not found.")
        return HumanRunResponse.model_validate(await manager.get_run(run_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow run not found.") from exc


@router.post("/{run_id}/clarification", response_model=HumanRunResponse)
async def submit_clarification(
    run_id: str,
    request: HumanClarificationRequest,
    _access: AccessDependency,
    manager: ManagerDependency,
) -> HumanRunResponse:
    try:
        owner = await session.get(HumanRunOwner, run_id)
        if owner is None or owner.user_id != _access.id:
            raise HTTPException(status_code=404, detail="Workflow run not found.")
        result = await manager.resume(
            run_id,
            "clarification",
            {"clarification": request.clarification},
        )
        return HumanRunResponse.model_validate(result)
    except PromptInjectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The clarification contains instruction-like content that cannot be processed.",
        ) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow run not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{run_id}/review", response_model=HumanRunResponse)
async def submit_review(
    run_id: str,
    request: HumanReviewRequest,
    _access: AccessDependency,
    manager: ManagerDependency,
    session: SessionDependency,
) -> HumanRunResponse:
    """Require both HITL access and administrator authorization."""

    if _access.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    owner = await session.get(HumanRunOwner, run_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="Workflow run not found.")

    try:
        result = await manager.resume(
            run_id,
            "administrator_review",
            request.model_dump(mode="json"),
        )
        return HumanRunResponse.model_validate(result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow run not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
