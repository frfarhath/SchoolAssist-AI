# backend/app/schemas/conversations.py
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationMessageCreate(BaseModel):
    content: str = Field(min_length=3, max_length=4000)


class ConversationMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    sender_user_id: str | None
    role: str
    content: str
    message_type: str
    metadata_json: dict[str, Any]
    created_at: datetime


class AssistanceRequestSummary(BaseModel):
    id: str
    status: str
    reason: str
    assigned_to_id: str | None
    created_at: datetime


class ConversationDetail(BaseModel):
    conversation: ConversationSummary
    messages: list[ConversationMessageResponse]
    assistance: AssistanceRequestSummary | None = None


class AssistanceSummary(BaseModel):
    id: str
    conversation_id: str
    conversation_title: str
    requester_id: str
    requester_name: str
    requester_role: str
    assigned_to_id: str | None
    assigned_to_name: str | None
    status: str
    reason: str
    created_at: datetime
    updated_at: datetime


class AssistanceAssignment(BaseModel):
    assigned_to_id: str = Field(min_length=1, max_length=36)


class HumanReply(BaseModel):
    content: str = Field(min_length=3, max_length=4000)


class AssistanceDetail(BaseModel):
    request: AssistanceSummary
    conversation: ConversationDetail
