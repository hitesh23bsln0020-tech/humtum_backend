from datetime import datetime, timezone

from sqlalchemy import and_, desc, func, or_
from sqlalchemy.orm import Session

from app.models.match_request import ProfileMatchRequest
from app.models.message import ProfileMessage
from app.models.profile import Profile
from app.models.profile_view import ProfileViewEvent
from app.schemas.engagement import ConversationItem, ConversationThreadResponse, MatchRequestItem, MessageItem, UpdateFeedItem


class EngagementService:
    AUTO_REPLY_TEMPLATES = [
        "Thanks for your message. Nice to connect with you.",
        "Glad to hear from you. Let us continue this conversation.",
        "That sounds great. We can talk more about this.",
        "Appreciate your message. I will share more details soon.",
    ]

    @staticmethod
    def _display_name(profile: Profile) -> str:
        first = (profile.first_name or "").strip()
        last = (profile.last_name or "").strip()
        full = f"{first} {last}".strip()
        return full or profile.full_name or "Profile"

    @staticmethod
    def _profile_label(profile: Profile | None, profile_id: int | None = None) -> str:
        if profile is not None:
            if profile.uuid and str(profile.uuid).strip():
                return str(profile.uuid).strip()
            if profile.id is not None:
                return f"HT{int(profile.id):06d}"
        if profile_id is not None:
            return f"HT{int(profile_id):06d}"
        return "HT000000"

    @staticmethod
    def _format_relative_time(value: datetime | None) -> str:
        if value is None:
            return "Now"

        now = datetime.now(timezone.utc)
        dt = value
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        seconds = int(max((now - dt).total_seconds(), 0))
        if seconds < 60:
            return "Now"
        if seconds < 3600:
            minutes = seconds // 60
            return f"{minutes}m ago"
        if seconds < 86400:
            hours = seconds // 3600
            return f"{hours}h ago"
        days = seconds // 86400
        return f"{days}d ago"

    @staticmethod
    def _has_accepted_match(db: Session, left_profile_id: int, right_profile_id: int) -> bool:
        row = (
            db.query(ProfileMatchRequest.id)
            .filter(
                ProfileMatchRequest.status == "accepted",
                or_(
                    and_(
                        ProfileMatchRequest.sender_profile_id == left_profile_id,
                        ProfileMatchRequest.receiver_profile_id == right_profile_id,
                    ),
                    and_(
                        ProfileMatchRequest.sender_profile_id == right_profile_id,
                        ProfileMatchRequest.receiver_profile_id == left_profile_id,
                    ),
                ),
            )
            .first()
        )
        return row is not None

    @staticmethod
    def list_conversations(db: Session, requester_profile_id: int) -> list[ConversationItem]:
        accepted_rows = (
            db.query(ProfileMatchRequest)
            .filter(
                ProfileMatchRequest.status == "accepted",
                or_(
                    ProfileMatchRequest.sender_profile_id == requester_profile_id,
                    ProfileMatchRequest.receiver_profile_id == requester_profile_id,
                ),
            )
            .all()
        )

        matched_profile_ids: set[int] = set()
        for row in accepted_rows:
            if row.sender_profile_id == requester_profile_id:
                matched_profile_ids.add(row.receiver_profile_id)
            else:
                matched_profile_ids.add(row.sender_profile_id)

        if not matched_profile_ids:
            return []

        profiles = (
            db.query(Profile)
            .filter(Profile.id.in_(list(matched_profile_ids)))
            .order_by(Profile.updated_at.desc())
            .all()
        )
        items: list[ConversationItem] = []

        for profile in profiles:
            last_message_row = (
                db.query(ProfileMessage)
                .filter(
                    or_(
                        and_(
                            ProfileMessage.sender_profile_id == requester_profile_id,
                            ProfileMessage.receiver_profile_id == profile.id,
                        ),
                        and_(
                            ProfileMessage.sender_profile_id == profile.id,
                            ProfileMessage.receiver_profile_id == requester_profile_id,
                        ),
                    )
                )
                .order_by(desc(ProfileMessage.created_at))
                .first()
            )

            unread_count = (
                db.query(func.count(ProfileMessage.id))
                .filter(
                    ProfileMessage.sender_profile_id == profile.id,
                    ProfileMessage.receiver_profile_id == requester_profile_id,
                    ProfileMessage.is_read.is_(False),
                )
                .scalar()
                or 0
            )

            items.append(
                ConversationItem(
                    profile_id=profile.id,
                    name=EngagementService._display_name(profile),
                    image=profile.cover_photo_url,
                    online=bool(profile.is_verified),
                    last_message=last_message_row.body if last_message_row else "Say hello to start the conversation.",
                    last_message_at=last_message_row.created_at if last_message_row else profile.updated_at,
                    unread_count=int(unread_count),
                )
            )

        items.sort(
            key=lambda item: item.last_message_at or datetime(1970, 1, 1, tzinfo=timezone.utc),
            reverse=True,
        )
        return items

    @staticmethod
    def get_conversation_thread(db: Session, requester_profile_id: int, profile_id: int) -> ConversationThreadResponse | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None or profile_id == requester_profile_id:
            return None

        if not EngagementService._has_accepted_match(db, requester_profile_id, profile_id):
            return None

        messages = (
            db.query(ProfileMessage)
            .filter(
                or_(
                    and_(
                        ProfileMessage.sender_profile_id == requester_profile_id,
                        ProfileMessage.receiver_profile_id == profile_id,
                    ),
                    and_(
                        ProfileMessage.sender_profile_id == profile_id,
                        ProfileMessage.receiver_profile_id == requester_profile_id,
                    ),
                )
            )
            .order_by(ProfileMessage.created_at.asc())
            .limit(500)
            .all()
        )

        unread_rows = (
            db.query(ProfileMessage)
            .filter(
                ProfileMessage.sender_profile_id == profile_id,
                ProfileMessage.receiver_profile_id == requester_profile_id,
                ProfileMessage.is_read.is_(False),
            )
            .all()
        )
        if unread_rows:
            for row in unread_rows:
                row.is_read = True
            db.commit()

        return ConversationThreadResponse(
            profile_id=profile.id,
            profile_name=EngagementService._display_name(profile),
            profile_image=profile.cover_photo_url,
            messages=[
                MessageItem(
                    id=item.id,
                    sender_profile_id=item.sender_profile_id,
                    receiver_profile_id=item.receiver_profile_id,
                    body=item.body,
                    is_read=item.is_read,
                    created_at=item.created_at,
                )
                for item in messages
            ],
        )

    @staticmethod
    def send_message(db: Session, requester_profile_id: int, profile_id: int, text: str) -> MessageItem | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None or profile_id == requester_profile_id:
            return None

        if not EngagementService._has_accepted_match(db, requester_profile_id, profile_id):
            return None

        row = ProfileMessage(
            sender_profile_id=requester_profile_id,
            receiver_profile_id=profile_id,
            body=text,
            is_read=False,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

        sent_count = (
            db.query(func.count(ProfileMessage.id))
            .filter(
                ProfileMessage.sender_profile_id == requester_profile_id,
                ProfileMessage.receiver_profile_id == profile_id,
            )
            .scalar()
            or 0
        )
        if sent_count % 2 == 1:
            reply_text = EngagementService.AUTO_REPLY_TEMPLATES[sent_count % len(EngagementService.AUTO_REPLY_TEMPLATES)]
            auto_reply = ProfileMessage(
                sender_profile_id=profile_id,
                receiver_profile_id=requester_profile_id,
                body=reply_text,
                is_read=False,
            )
            db.add(auto_reply)
            db.commit()

        return MessageItem(
            id=row.id,
            sender_profile_id=row.sender_profile_id,
            receiver_profile_id=row.receiver_profile_id,
            body=row.body,
            is_read=row.is_read,
            created_at=row.created_at,
        )

    @staticmethod
    def list_updates(db: Session, requester_profile_id: int) -> list[UpdateFeedItem]:
        updates: list[UpdateFeedItem] = []

        request_rows = (
            db.query(ProfileMatchRequest)
            .filter(
                or_(
                    ProfileMatchRequest.sender_profile_id == requester_profile_id,
                    ProfileMatchRequest.receiver_profile_id == requester_profile_id,
                )
            )
            .order_by(ProfileMatchRequest.created_at.desc())
            .limit(200)
            .all()
        )

        profile_ids = {requester_profile_id}
        for row in request_rows:
            profile_ids.add(row.sender_profile_id)
            profile_ids.add(row.receiver_profile_id)

        view_rows = (
            db.query(ProfileViewEvent)
            .filter(ProfileViewEvent.target_profile_id == requester_profile_id)
            .order_by(ProfileViewEvent.last_viewed_at.desc())
            .limit(200)
            .all()
        )
        for view in view_rows:
            profile_ids.add(view.viewer_profile_id)

        profiles = db.query(Profile).filter(Profile.id.in_(list(profile_ids))).all()
        profile_map = {p.id: p for p in profiles}

        for row in request_rows:
            sender = profile_map.get(row.sender_profile_id)
            receiver = profile_map.get(row.receiver_profile_id)
            if sender is None or receiver is None:
                continue

            if row.status == "pending" and row.receiver_profile_id == requester_profile_id:
                sender_label = EngagementService._profile_label(sender, row.sender_profile_id)
                updates.append(
                    UpdateFeedItem(
                        id=f"match-pending-{row.id}",
                        request_id=row.id,
                        profile_id=sender.id,
                        profile_name=sender_label,
                        profile_image=sender.cover_photo_url,
                        type="incoming_match_request",
                        category="Pending",
                        title="New Match Request",
                        message=f"Profile ID {sender_label} sent you a match request.",
                        time=EngagementService._format_relative_time(row.created_at),
                        icon="favorite",
                        color="#E91E63",
                        unread=True,
                    )
                )
                continue

            if row.status == "pending" and row.sender_profile_id == requester_profile_id:
                receiver_label = EngagementService._profile_label(receiver, row.receiver_profile_id)
                updates.append(
                    UpdateFeedItem(
                        id=f"match-sent-{row.id}",
                        profile_id=receiver.id,
                        profile_name=receiver_label,
                        profile_image=receiver.cover_photo_url,
                        type="sent_match_request",
                        category="Sent",
                        title="Request Sent",
                        message=f"You sent a match request to Profile ID {receiver_label}.",
                        time=EngagementService._format_relative_time(row.created_at),
                        icon="send",
                        color="#3B82F6",
                        unread=False,
                    )
                )
                continue

            if row.status == "accepted" and row.receiver_profile_id == requester_profile_id:
                sender_label = EngagementService._profile_label(sender, row.sender_profile_id)
                updates.append(
                    UpdateFeedItem(
                        id=f"match-accepted-me-{row.id}",
                        profile_id=sender.id,
                        profile_name=sender_label,
                        profile_image=sender.cover_photo_url,
                        type="accepted_by_me",
                        category="Accepted",
                        title="You Accepted",
                        message=f"You accepted Profile ID {sender_label}.",
                        time=EngagementService._format_relative_time(row.responded_at or row.created_at),
                        icon="done-all",
                        color="#16A34A",
                        unread=False,
                    )
                )
                continue

            if row.status == "accepted" and row.sender_profile_id == requester_profile_id:
                receiver_label = EngagementService._profile_label(receiver, row.receiver_profile_id)
                updates.append(
                    UpdateFeedItem(
                        id=f"match-accepted-other-{row.id}",
                        profile_id=receiver.id,
                        profile_name=receiver_label,
                        profile_image=receiver.cover_photo_url,
                        type="accepted_by_other",
                        category="Accepted",
                        title="Accepted By Her/Him",
                        message=f"Profile ID {receiver_label} accepted your request.",
                        time=EngagementService._format_relative_time(row.responded_at or row.created_at),
                        icon="people",
                        color="#10B981",
                        unread=False,
                    )
                )

        for view in view_rows:
            viewer = profile_map.get(view.viewer_profile_id)
            viewer_label = EngagementService._profile_label(viewer, view.viewer_profile_id)
            updates.append(
                UpdateFeedItem(
                    id=f"profile-seen-{view.id}",
                    profile_id=view.viewer_profile_id,
                    profile_name=viewer_label,
                    profile_image=viewer.cover_photo_url if viewer else None,
                    type="profile_seen",
                    category="Profile Seen",
                    title="Profile Seen",
                    message=f"Profile ID {viewer_label} viewed your profile.",
                    time=EngagementService._format_relative_time(view.last_viewed_at),
                    icon="visibility",
                    color="#F59E0B",
                    unread=False,
                )
            )

        unread_messages = (
            db.query(func.count(ProfileMessage.id))
            .filter(
                ProfileMessage.receiver_profile_id == requester_profile_id,
                ProfileMessage.is_read.is_(False),
            )
            .scalar()
            or 0
        )
        latest_unread = (
            db.query(ProfileMessage)
            .filter(
                ProfileMessage.receiver_profile_id == requester_profile_id,
                ProfileMessage.is_read.is_(False),
            )
            .order_by(desc(ProfileMessage.created_at))
            .first()
        )
        latest_sender = None
        if latest_unread is not None:
            latest_sender = db.query(Profile).filter(Profile.id == latest_unread.sender_profile_id).first()

        if unread_messages:
            updates.insert(
                0,
                UpdateFeedItem(
                    id="unread-messages",
                    profile_id=latest_unread.sender_profile_id if latest_unread else None,
                    profile_name=EngagementService._profile_label(latest_sender, latest_unread.sender_profile_id if latest_unread else None),
                    profile_image=latest_sender.cover_photo_url if latest_sender else None,
                    type="message",
                    category="Pending",
                    title="New Messages",
                    message=f"You have {unread_messages} unread message(s).",
                    time="Now",
                    icon="chat",
                    color="#6366F1",
                    unread=True,
                ),
            )

        return updates

    @staticmethod
    def send_match_request(
        db: Session,
        requester_profile_id: int,
        target_profile_id: int,
        message: str | None = None,
    ) -> MatchRequestItem | None:
        if requester_profile_id == target_profile_id:
            return None

        sender = db.query(Profile).filter(Profile.id == requester_profile_id).first()
        receiver = db.query(Profile).filter(Profile.id == target_profile_id).first()
        if sender is None or receiver is None:
            return None

        row = (
            db.query(ProfileMatchRequest)
            .filter(
                ProfileMatchRequest.sender_profile_id == requester_profile_id,
                ProfileMatchRequest.receiver_profile_id == target_profile_id,
            )
            .first()
        )

        if row is None:
            row = ProfileMatchRequest(
                sender_profile_id=requester_profile_id,
                receiver_profile_id=target_profile_id,
                status="pending",
                message=message,
            )
            db.add(row)
        else:
            row.status = "pending"
            row.message = message
            row.responded_at = None

        db.commit()
        db.refresh(row)

        return MatchRequestItem(
            id=row.id,
            sender_profile_id=row.sender_profile_id,
            receiver_profile_id=row.receiver_profile_id,
            sender_name=EngagementService._display_name(sender),
            sender_image=sender.cover_photo_url,
            receiver_name=EngagementService._display_name(receiver),
            receiver_image=receiver.cover_photo_url,
            status=row.status,
            message=row.message,
            created_at=row.created_at,
            responded_at=row.responded_at,
            is_incoming=False,
        )

    @staticmethod
    def list_match_requests(db: Session, requester_profile_id: int) -> list[MatchRequestItem]:
        rows = (
            db.query(ProfileMatchRequest)
            .filter(
                or_(
                    ProfileMatchRequest.sender_profile_id == requester_profile_id,
                    ProfileMatchRequest.receiver_profile_id == requester_profile_id,
                )
            )
            .order_by(ProfileMatchRequest.created_at.desc())
            .all()
        )

        profile_ids = {requester_profile_id}
        for row in rows:
            profile_ids.add(row.sender_profile_id)
            profile_ids.add(row.receiver_profile_id)

        profiles = (
            db.query(Profile)
            .filter(Profile.id.in_(list(profile_ids)))
            .all()
        )
        profile_map = {profile.id: profile for profile in profiles}

        items: list[MatchRequestItem] = []
        for row in rows:
            sender = profile_map.get(row.sender_profile_id)
            receiver = profile_map.get(row.receiver_profile_id)
            if sender is None or receiver is None:
                continue

            items.append(
                MatchRequestItem(
                    id=row.id,
                    sender_profile_id=row.sender_profile_id,
                    receiver_profile_id=row.receiver_profile_id,
                    sender_name=EngagementService._display_name(sender),
                    sender_image=sender.cover_photo_url,
                    receiver_name=EngagementService._display_name(receiver),
                    receiver_image=receiver.cover_photo_url,
                    status=row.status,
                    message=row.message,
                    created_at=row.created_at,
                    responded_at=row.responded_at,
                    is_incoming=row.receiver_profile_id == requester_profile_id,
                )
            )

        return items

    @staticmethod
    def respond_match_request(
        db: Session,
        requester_profile_id: int,
        request_id: int,
        action: str,
    ) -> MatchRequestItem | None:
        row = db.query(ProfileMatchRequest).filter(ProfileMatchRequest.id == request_id).first()
        if row is None:
            return None

        if row.receiver_profile_id != requester_profile_id:
            return None

        if row.status != "pending":
            return None

        row.status = "accepted" if action == "accept" else "declined"
        row.responded_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)

        sender = db.query(Profile).filter(Profile.id == row.sender_profile_id).first()
        receiver = db.query(Profile).filter(Profile.id == row.receiver_profile_id).first()
        if sender is None or receiver is None:
            return None

        return MatchRequestItem(
            id=row.id,
            sender_profile_id=row.sender_profile_id,
            receiver_profile_id=row.receiver_profile_id,
            sender_name=EngagementService._display_name(sender),
            sender_image=sender.cover_photo_url,
            receiver_name=EngagementService._display_name(receiver),
            receiver_image=receiver.cover_photo_url,
            status=row.status,
            message=row.message,
            created_at=row.created_at,
            responded_at=row.responded_at,
            is_incoming=True,
        )

    @staticmethod
    def list_received_interests(db: Session, requester_profile_id: int) -> list[MatchRequestItem]:
        return [
            item
            for item in EngagementService.list_match_requests(db, requester_profile_id)
            if item.is_incoming and item.status == "pending"
        ]

    @staticmethod
    def list_sent_interests(db: Session, requester_profile_id: int) -> list[MatchRequestItem]:
        return [
            item
            for item in EngagementService.list_match_requests(db, requester_profile_id)
            if (not item.is_incoming) and item.status == "pending"
        ]

    @staticmethod
    def list_matches(db: Session, requester_profile_id: int) -> list[MatchRequestItem]:
        return [
            item
            for item in EngagementService.list_match_requests(db, requester_profile_id)
            if item.status == "accepted"
        ]

    @staticmethod
    def withdraw_interest(db: Session, requester_profile_id: int, request_id: int) -> bool:
        row = db.query(ProfileMatchRequest).filter(ProfileMatchRequest.id == request_id).first()
        if row is None:
            return False
        if row.sender_profile_id != requester_profile_id:
            return False
        if row.status != "pending":
            return False

        db.delete(row)
        db.commit()
        return True
