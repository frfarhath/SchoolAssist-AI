from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import QueryHistory
from app.db.session import get_db_session
from app.schemas.documents import QueryHistoryCreate, QueryHistoryResponse
from app.security.api_admin import require_api_admin

router = APIRouter(
    prefix="/history",
    tags=["Query History"],
    dependencies=[Depends(require_api_admin)],
)

Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.get("", response_model=list[QueryHistoryResponse])
async def list_history(
    session: Session,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[QueryHistoryResponse]:
    records = (
        await session.scalars(
            select(QueryHistory)
            .order_by(QueryHistory.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()

    return [QueryHistoryResponse.model_validate(item) for item in records]


@router.post(
    "",
    response_model=QueryHistoryResponse,
    status_code=201,
)
async def create_history(
    payload: QueryHistoryCreate,
    session: Session,
) -> QueryHistoryResponse:
    record = QueryHistory(
        question=payload.question,
        answer=payload.answer,
        mode=payload.mode,
    )

    session.add(record)
    await session.commit()
    await session.refresh(record)

    return QueryHistoryResponse.model_validate(record)
