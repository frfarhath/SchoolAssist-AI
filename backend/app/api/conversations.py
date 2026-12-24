# backend/app/api/conversations.py
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agentic.factory import create_agentic_rag_workflow
from app.agentic.workflow import AgenticRAGWorkflow
from app.db.models import AssistanceRequest, Conversation, ConversationMessage
from app.db.session import get_db_session
from app.schemas.conversations import (
    AssistanceRequestSummary,
    ConversationCreate,
    ConversationDetail,
    ConversationMessageCreate,
    ConversationMessageResponse,
    ConversationSummary,
)
from app.security.session_auth import CurrentUser

router = APIRouter(prefix="/conversations", tags=["Conversations"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@lru_cache
def get_workflow() -> AgenticRAGWorkflow:
    return create_agentic_rag_workflow()


Workflow = Annotated[AgenticRAGWorkflow, Depends(get_workflow)]


async def _accessible_conversation(
    conversation_id: str, user: Any, session: AsyncSession
) -> Conversation:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conversation.owner_id == user.id:
        return conversation
    assistance = await session.scalar(
        select(AssistanceRequest).where(
            AssistanceRequest.conversation_id == conversation.id
        )
    )
    if assistance is not None and (
        user.role == "administrator" or assistance.assigned_to_id == user.id
    ):
        return conversation
    raise HTTPException(status_code=404, detail="Conversation not found.")


async def _detail(
    conversation: Conversation, session: AsyncSession
) -> ConversationDetail:
    messages = (
        await session.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation.id)
            .order_by(ConversationMessage.created_at.asc())
        )
    ).all()
    assistance = await session.scalar(
        select(AssistanceRequest).where(
            AssistanceRequest.conversation_id == conversation.id
        )
    )
    assistance_summary = (
        AssistanceRequestSummary.model_validate(assistance, from_attributes=True)
        if assistance is not None
        else None
    )
    return ConversationDetail(
        conversation=ConversationSummary.model_validate(conversation),
        messages=[
            ConversationMessageResponse.model_validate(message) for message in messages
        ],
        assistance=assistance_summary,
    )


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(session: Session, user: CurrentUser) -> list[ConversationSummary]:
    records = (
        await session.scalars(
            select(Conversation)
            .where(Conversation.owner_id == user.id)
            .order_by(Conversation.updated_at.desc())
            .limit(200)
        )
    ).all()
    return [ConversationSummary.model_validate(item) for item in records]


@router.post("", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate, session: Session, user: CurrentUser
) -> ConversationSummary:
    conversation = Conversation(
        owner_id=user.id,
        title=(payload.title or "New conversation").strip(),
    )
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return ConversationSummary.model_validate(conversation)


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def read_conversation(
    conversation_id: str, session: Session, user: CurrentUser
) -> ConversationDetail:
    conversation = await _accessible_conversation(conversation_id, user, session)
    return await _detail(conversation, session)


@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationDetail,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    conversation_id: str,
    payload: ConversationMessageCreate,
    session: Session,
    user: CurrentUser,
    workflow: Workflow,
) -> ConversationDetail:
    conversation = await _accessible_conversation(conversation_id, user, session)
    if conversation.owner_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the conversation owner can message the AI.",
        )
    content = payload.content.strip()
    if len(content) < 3:
        raise HTTPException(
            status_code=422,
            detail="Message must contain at least three characters.",
        )

    session.add(
        ConversationMessage(
            conversation_id=conversation.id,
            sender_user_id=user.id,
            role="user",
            content=content,
            message_type="chat",
            metadata_json={},
        )
    )
    if conversation.title == "New conversation":
        conversation.title = content[:77] + ("..." if len(content) > 80 else "")
    await session.commit()

    try:
        answer = await workflow.ask(content)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "SchoolAssist could not complete this response. "
                "Your message is saved; please retry."
            ),
        ) from exc

    answer_data: dict[str, Any] = answer.model_dump(mode="json")
    session.add(
        ConversationMessage(
            conversation_id=conversation.id,
            sender_user_id=None,
            role="assistant",
            content=answer.answer,
            message_type="ai",
            metadata_json=answer_data,
        )
    )

    if answer.escalation_required:
        existing = await session.scalar(
            select(AssistanceRequest).where(
                AssistanceRequest.conversation_id == conversation.id
            )
        )
        if existing is None:
            session.add(
                AssistanceRequest(
                    conversation_id=conversation.id,
                    requester_id=user.id,
                    status="pending",
                    reason=(
                        answer.escalation_reason
                        or "The AI could not verify an answer from school documents."
                    ),
                )
            )
        elif existing.status in {"answered", "closed"}:
            existing.status = "pending"
            existing.assigned_to_id = None
            existing.reason = (
                answer.escalation_reason
                or "The AI could not verify an answer from school documents."
            )
            existing.answered_at = None
            existing.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(conversation)
    return await _detail(conversation, session)
