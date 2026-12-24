# backend/app/api/history.py
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import QueryHistory
from app.db.session import get_db_session
from app.schemas.documents import QueryHistoryCreate, QueryHistoryResponse
from app.security.session_auth import CurrentUser

router = APIRouter(prefix="/history", tags=["Query History"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.get("", response_model=list[QueryHistoryResponse])
async def list_history(
    session: Session,
    user: CurrentUser,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[QueryHistoryResponse]:
    statement = select(QueryHistory)
    if user.role != "administrator":
        statement = statement.where(QueryHistory.user_id == user.id)
    records = (
        await session.scalars(
            statement.order_by(QueryHistory.created_at.desc()).limit(limit).offset(offset)
        )
    ).all()
    return [QueryHistoryResponse.model_validate(item) for item in records]


@router.post("", response_model=QueryHistoryResponse, status_code=201)
async def create_history(
    payload: QueryHistoryCreate,
    session: Session,
    user: CurrentUser,
) -> QueryHistoryResponse:
    record = QueryHistory(
        question=payload.question,
        answer=payload.answer,
        mode=payload.mode,
        user_id=user.id,
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return QueryHistoryResponse.model_validate(record)
