from datetime import datetime

from pydantic import BaseModel, field_validator
from typing import Literal


class ConversationItem(BaseModel):
    profile_id: int
    name: str
    image: str | None
    online: bool
    last_message: str
    last_message_at: datetime | None
    unread_count: int


class MessageItem(BaseModel):
    id: int
    sender_profile_id: int
    receiver_profile_id: int
    body: str
    is_read: bool
    created_at: datetime


class ConversationThreadResponse(BaseModel):
    profile_id: int
    profile_name: str
    profile_image: str | None
    messages: list[MessageItem]


class SendMessageRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Message cannot be empty")
        if len(text) > 2000:
            raise ValueError("Message is too long")
        return text


class UpdateFeedItem(BaseModel):
    id: str
    request_id: int | None = None
    profile_id: int | None = None
    profile_name: str | None = None
    profile_image: str | None = None
    type: str
    category: str
    title: str
    message: str
    time: str
    icon: str
    color: str
    unread: bool


class MatchRequestSendRequest(BaseModel):
    message: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        if len(text) > 500:
            raise ValueError("Message is too long")
        return text or None


class MatchRequestActionRequest(BaseModel):
    action: Literal["accept", "decline"]


class InterestSendRequest(BaseModel):
    receiver_id: int
    message: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        if len(text) > 500:
            raise ValueError("Message is too long")
        return text or None


class NotificationReadResponse(BaseModel):
    id: str
    read: bool


class ChatReadResponse(BaseModel):
    conversation_id: int
    read: bool


class MatchRequestItem(BaseModel):
    id: int
    sender_profile_id: int
    receiver_profile_id: int
    sender_name: str
    sender_image: str | None
    receiver_name: str
    receiver_image: str | None
    status: Literal["pending", "accepted", "declined"]
    message: str | None
    created_at: datetime
    responded_at: datetime | None
    is_incoming: bool
