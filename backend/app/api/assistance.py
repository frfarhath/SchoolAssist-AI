# backend/app/api/assistance.py
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AssistanceRequest, Conversation, ConversationMessage, User
from app.db.session import get_db_session
from app.schemas.conversations import (
    AssistanceAssignment,
    AssistanceDetail,
    AssistanceRequestSummary,
    AssistanceSummary,
    ConversationDetail,
    ConversationMessageResponse,
    ConversationSummary,
    HumanReply,
)
from app.security.session_auth import CurrentUser

router = APIRouter(prefix="/assistance", tags=["Human Assistance"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


async def _summary(item: AssistanceRequest, session: AsyncSession) -> AssistanceSummary:
    requester = await session.get(User, item.requester_id)
    assignee = await session.get(User, item.assigned_to_id) if item.assigned_to_id else None
    conversation = await session.get(Conversation, item.conversation_id)
    if requester is None or conversation is None:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    return AssistanceSummary(
        id=item.id,
        conversation_id=item.conversation_id,
        conversation_title=conversation.title,
        requester_id=requester.id,
        requester_name=requester.full_name,
        requester_role=requester.role,
        assigned_to_id=item.assigned_to_id,
        assigned_to_name=assignee.full_name if assignee else None,
        status=item.status,
        reason=item.reason,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


async def _conversation_detail(
    item: AssistanceRequest, session: AsyncSession
) -> ConversationDetail:
    conversation = await session.get(Conversation, item.conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = (
        await session.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation.id)
            .order_by(ConversationMessage.created_at.asc())
        )
    ).all()
    return ConversationDetail(
        conversation=ConversationSummary.model_validate(conversation),
        messages=[ConversationMessageResponse.model_validate(row) for row in messages],
        assistance=AssistanceRequestSummary(
            id=item.id,
            status=item.status,
            reason=item.reason,
            assigned_to_id=item.assigned_to_id,
            created_at=item.created_at,
        ),
    )


@router.get("", response_model=list[AssistanceSummary])
async def list_assistance(session: Session, user: CurrentUser) -> list[AssistanceSummary]:
    statement = select(AssistanceRequest).order_by(AssistanceRequest.created_at.desc()).limit(200)
    if user.role == "administrator":
        pass
    else:
        statement = statement.where(
            (AssistanceRequest.requester_id == user.id)
            | (AssistanceRequest.assigned_to_id == user.id)
        )
    records = (await session.scalars(statement)).all()
    return [await _summary(item, session) for item in records]


@router.get("/{request_id}", response_model=AssistanceDetail)
async def read_assistance(
    request_id: str, session: Session, user: CurrentUser
) -> AssistanceDetail:
    item = await session.get(AssistanceRequest, request_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    if (
        user.role != "administrator"
        and item.requester_id != user.id
        and item.assigned_to_id != user.id
    ):
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    return AssistanceDetail(
        request=await _summary(item, session),
        conversation=await _conversation_detail(item, session),
    )


@router.post("/{request_id}/assign", response_model=AssistanceSummary)
async def assign_assistance(
    request_id: str,
    payload: AssistanceAssignment,
    session: Session,
    user: CurrentUser,
) -> AssistanceSummary:
    if user.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    item = await session.get(AssistanceRequest, request_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    assignee = await session.get(User, payload.assigned_to_id)
    if assignee is None or not assignee.is_active or assignee.role not in {"staff", "teacher"}:
        raise HTTPException(status_code=422, detail="Choose an active staff member or teacher.")
    item.assigned_to_id = assignee.id
    item.status = "assigned"
    item.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(item)
    return await _summary(item, session)


@router.post("/{request_id}/reply", response_model=AssistanceDetail)
async def reply_to_assistance(
    request_id: str,
    payload: HumanReply,
    session: Session,
    user: CurrentUser,
) -> AssistanceDetail:
    item = await session.get(AssistanceRequest, request_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    if user.role != "administrator" and item.assigned_to_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the administrator or assigned person can reply.",
        )
    content = payload.content.strip()
    if len(content) < 3:
        raise HTTPException(status_code=422, detail="Reply must contain at least three characters.")
    session.add(
        ConversationMessage(
            conversation_id=item.conversation_id,
            sender_user_id=user.id,
            role="human",
            content=content,
            message_type="human",
            metadata_json={"assistance_request_id": item.id},
        )
    )
    item.status = "answered"
    item.answered_at = datetime.now(UTC)
    item.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(item)
    return AssistanceDetail(
        request=await _summary(item, session),
        conversation=await _conversation_detail(item, session),
    )
