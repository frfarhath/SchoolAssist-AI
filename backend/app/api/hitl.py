import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agentic.factory import create_agentic_rag_workflow
from app.agentic.hitl import HumanInTheLoopManager
from app.core.config import get_settings
from app.db.models import HumanRunOwner, User
from app.db.session import get_db_session
from app.schemas.hitl import (
    HumanClarificationRequest,
    HumanReviewRequest,
    HumanRunCreate,
    HumanRunResponse,
)
from app.security.prompt_safety import PromptInjectionError
from app.security.session_auth import CurrentUser

router = APIRouter(prefix="/agentic/runs", tags=["Human-in-the-Loop"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


async def get_hitl_manager(request: Request) -> HumanInTheLoopManager:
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


Manager = Annotated[HumanInTheLoopManager, Depends(get_hitl_manager)]


async def _owned_run(
    run_id: str,
    user: User,
    session: AsyncSession,
    *,
    administrator_read: bool = False,
) -> None:
    owner = await session.get(HumanRunOwner, run_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="Workflow run not found.")
    if owner.user_id != user.id and not (
        administrator_read and user.role == "administrator"
    ):
        raise HTTPException(status_code=404, detail="Workflow run not found.")


@router.get("", response_model=list[HumanRunResponse])
async def list_runs(
    user: CurrentUser,
    manager: Manager,
    session: Session,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[HumanRunResponse]:
    statement = select(HumanRunOwner)
    if user.role != "administrator":
        statement = statement.where(HumanRunOwner.user_id == user.id)
    owners = (
        await session.scalars(
            statement.order_by(HumanRunOwner.created_at.desc()).limit(limit)
        )
    ).all()
    runs: list[HumanRunResponse] = []
    for owner in owners:
        try:
            runs.append(
                HumanRunResponse.model_validate(await manager.get_run(owner.run_id))
            )
        except KeyError:
            continue
    return runs


@router.post("", response_model=HumanRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: HumanRunCreate,
    user: CurrentUser,
    manager: Manager,
    session: Session,
) -> HumanRunResponse:
    try:
        run_id = await manager.start(payload.question)
        session.add(HumanRunOwner(run_id=run_id, user_id=user.id))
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
    user: CurrentUser,
    manager: Manager,
    session: Session,
) -> HumanRunResponse:
    await _owned_run(run_id, user, session, administrator_read=True)
    try:
        return HumanRunResponse.model_validate(await manager.get_run(run_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow run not found.") from exc


@router.post("/{run_id}/clarification", response_model=HumanRunResponse)
async def submit_clarification(
    run_id: str,
    payload: HumanClarificationRequest,
    user: CurrentUser,
    manager: Manager,
    session: Session,
) -> HumanRunResponse:
    await _owned_run(run_id, user, session)
    try:
        result = await manager.resume(
            run_id,
            "clarification",
            {"clarification": payload.clarification},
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
    payload: HumanReviewRequest,
    user: CurrentUser,
    manager: Manager,
    session: Session,
) -> HumanRunResponse:
    if user.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    await _owned_run(run_id, user, session, administrator_read=True)
    try:
        result = await manager.resume(
            run_id,
            "administrator_review",
            payload.model_dump(mode="json"),
        )
        return HumanRunResponse.model_validate(result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Workflow run not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
