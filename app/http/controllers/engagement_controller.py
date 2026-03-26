from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.schemas.engagement import (
    ChatReadResponse,
    ConversationItem,
    ConversationThreadResponse,
    InterestSendRequest,
    MatchRequestActionRequest,
    MatchRequestItem,
    MatchRequestSendRequest,
    MessageItem,
    NotificationReadResponse,
    SendMessageRequest,
    UpdateFeedItem,
)
from app.services.engagement_service import EngagementService

router = APIRouter()


def _get_profile_id_from_auth_header(authorization: str | None) -> int:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization header")

    parts = authorization.split(" ", 1)
    token = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else authorization
    subject = decode_access_token(token)
    if not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    try:
        return int(subject)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")


@router.get("/messages/conversations", response_model=list[ConversationItem])
def list_conversations(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_conversations(db, requester_profile_id)


@router.get("/messages/conversations/{profile_id}", response_model=ConversationThreadResponse)
def get_conversation(
    profile_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    thread = EngagementService.get_conversation_thread(db, requester_profile_id, profile_id)
    if thread is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return thread


@router.post("/messages/conversations/{profile_id}", response_model=MessageItem)
def send_conversation_message(
    profile_id: int,
    payload: SendMessageRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.send_message(db, requester_profile_id, profile_id, payload.message)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return row


@router.get("/chat/conversations", response_model=list[ConversationItem])
def list_chat_conversations(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_conversations(db, requester_profile_id)


@router.get("/chat/{profile_id}/messages", response_model=ConversationThreadResponse)
def get_chat_messages(
    profile_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    thread = EngagementService.get_conversation_thread(db, requester_profile_id, profile_id)
    if thread is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return thread


@router.post("/chat/{profile_id}/messages", response_model=MessageItem)
def send_chat_message(
    profile_id: int,
    payload: SendMessageRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.send_message(db, requester_profile_id, profile_id, payload.message)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return row


@router.put("/chat/{profile_id}/read", response_model=ChatReadResponse)
def mark_chat_read(
    profile_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    thread = EngagementService.get_conversation_thread(db, requester_profile_id, profile_id)
    if thread is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return ChatReadResponse(conversation_id=profile_id, read=True)


@router.get("/updates/feed", response_model=list[UpdateFeedItem])
def list_updates(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_updates(db, requester_profile_id)


@router.get("/match-requests", response_model=list[MatchRequestItem])
def list_match_requests(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_match_requests(db, requester_profile_id)


@router.post("/match-requests/{profile_id}", response_model=MatchRequestItem)
def send_match_request(
    profile_id: int,
    payload: MatchRequestSendRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.send_match_request(db, requester_profile_id, profile_id, payload.message)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return row


@router.put("/match-requests/{request_id}", response_model=MatchRequestItem)
def respond_match_request(
    request_id: int,
    payload: MatchRequestActionRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.respond_match_request(db, requester_profile_id, request_id, payload.action)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match request not found")
    return row


@router.post("/interests/send", response_model=MatchRequestItem)
def send_interest(
    payload: InterestSendRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.send_match_request(db, requester_profile_id, payload.receiver_id, payload.message)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return row


@router.get("/interests/received", response_model=list[MatchRequestItem])
def list_received_interests(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_received_interests(db, requester_profile_id)


@router.get("/interests/sent", response_model=list[MatchRequestItem])
def list_sent_interests(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_sent_interests(db, requester_profile_id)


@router.put("/interests/{interest_id}/accept", response_model=MatchRequestItem)
def accept_interest(
    interest_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.respond_match_request(db, requester_profile_id, interest_id, "accept")
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interest not found")
    return row


@router.put("/interests/{interest_id}/decline", response_model=MatchRequestItem)
def decline_interest(
    interest_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    row = EngagementService.respond_match_request(db, requester_profile_id, interest_id, "decline")
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interest not found")
    return row


@router.delete("/interests/{interest_id}")
def withdraw_interest(
    interest_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    ok = EngagementService.withdraw_interest(db, requester_profile_id, interest_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interest not found")
    return {"success": True}


@router.get("/matches", response_model=list[MatchRequestItem])
def list_matches(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_matches(db, requester_profile_id)


@router.get("/notifications", response_model=list[UpdateFeedItem])
def list_notifications(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return EngagementService.list_updates(db, requester_profile_id)


@router.put("/notifications/{notification_id}/read", response_model=NotificationReadResponse)
def mark_notification_read(
    notification_id: str,
    authorization: str | None = Header(default=None),
):
    _get_profile_id_from_auth_header(authorization)
    return NotificationReadResponse(id=notification_id, read=True)
