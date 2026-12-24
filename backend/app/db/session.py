# backend/app/db/session.py
import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any, cast

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def get_engine(request: Request) -> AsyncEngine:
    """Create one database engine per application, safely under concurrency."""

    engine = getattr(request.app.state, "database_engine", None)
    if engine is not None:
        return cast(AsyncEngine, engine)

    lock = getattr(request.app.state, "database_engine_lock", None)
    if lock is None:
        lock = asyncio.Lock()
        request.app.state.database_engine_lock = lock

    async with lock:
        engine = getattr(request.app.state, "database_engine", None)
        if engine is not None:
            return cast(AsyncEngine, engine)

        settings = get_settings()
        if not settings.database_url:
            raise HTTPException(
                status_code=503,
                detail="Database is not configured. Set DATABASE_URL.",
            )

        engine = create_async_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
        )

        request.app.state.database_engine = engine
        request.app.state.database_session_factory = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        return engine


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    await get_engine(request)
    factory: async_sessionmaker[AsyncSession] = request.app.state.database_session_factory

    async with factory() as session:
        yield session


async def record_query(
    request: Request,
    question: str,
    answer: dict[str, Any],
    mode: str,
    user_id: str | None = None,
) -> None:
    """Persist history without making successful RAG answers depend on the DB."""

    from app.db.models import QueryHistory

    try:
        await get_engine(request)
        factory: async_sessionmaker[AsyncSession] = request.app.state.database_session_factory

        async with factory() as session:
            session.add(
                QueryHistory(
                    question=question,
                    answer=answer,
                    mode=mode,
                    user_id=user_id,
                )
            )
            await session.commit()

    except Exception:
        logger.exception("Query history persistence failed.")
