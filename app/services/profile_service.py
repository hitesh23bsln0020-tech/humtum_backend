from datetime import datetime, timedelta, timezone
import json

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.bookmark import ProfileBookmark
from app.models.idempotency import IdempotencyRecord
from app.models.interaction import ProfileInteraction
from app.models.match_request import ProfileMatchRequest
from app.models.profile import Profile
from app.models.profile_view import ProfileViewEvent
from app.models.unlock import ProfileUnlock, ProfileWallet
from app.core.config import settings
from app.schemas.profile import (
    BookmarkToggleResponse,
    DiscoverProfileItem,
    MatchInteractionResponse,
    ProfileDetail,
    ProfileListItem,
    ProfileUpdateRequest,
    ProfileWalletResponse,
    UnlockProfileResponse,
)


DEFAULT_COIN_BALANCE = 250
PROFILE_UNLOCK_COST = 25


class ProfileService:
    @staticmethod
    def _unlock_expiry_cutoff() -> datetime:
        return datetime.now(timezone.utc) - timedelta(hours=settings.PROFILE_UNLOCK_VALID_HOURS)

    @staticmethod
    def _calculate_rating(profile: Profile) -> float:
        fields = [
            profile.gender,
            profile.age,
            profile.city,
            profile.education,
            profile.occupation,
            profile.income,
            profile.religion,
            profile.community,
            profile.bio,
            profile.cover_photo_url,
        ]
        filled = sum(1 for item in fields if item is not None and str(item).strip() != "")
        base = 1.5 + (filled / max(len(fields), 1)) * 3.2
        if profile.is_verified:
            base += 0.3
        return round(max(1.0, min(5.0, base)), 1)

    @staticmethod
    def _ensure_wallet(db: Session, profile_id: int) -> ProfileWallet:
        wallet = db.query(ProfileWallet).filter(ProfileWallet.profile_id == profile_id).first()
        if wallet is None:
            wallet = ProfileWallet(profile_id=profile_id, coin_balance=DEFAULT_COIN_BALANCE)
            db.add(wallet)
            db.commit()
            db.refresh(wallet)
        return wallet

    @staticmethod
    def _interaction_priority(action: str) -> int:
        mapping = {
            "like": 95,
            "later": 60,
            "cross": 10,
        }
        return mapping.get(action, 60)

    @staticmethod
    def _priority_bucket(priority_score: int) -> str:
        if priority_score >= 80:
            return "high"
        if priority_score >= 40:
            return "medium"
        return "low"

    @staticmethod
    def _is_unlocked(db: Session, requester_profile_id: int, target_profile_id: int) -> bool:
        if requester_profile_id == target_profile_id:
            return True

        cutoff = ProfileService._unlock_expiry_cutoff()

        row = (
            db.query(ProfileUnlock)
            .filter(
                ProfileUnlock.requester_profile_id == requester_profile_id,
                ProfileUnlock.target_profile_id == target_profile_id,
                ProfileUnlock.created_at >= cutoff,
            )
            .first()
        )
        return row is not None

    @staticmethod
    def get_wallet(db: Session, profile_id: int) -> ProfileWalletResponse:
        wallet = ProfileService._ensure_wallet(db, profile_id)
        return ProfileWalletResponse(profile_id=profile_id, coin_balance=wallet.coin_balance)

    @staticmethod
    def list_discover_profiles(db: Session, requester_profile_id: int) -> list[DiscoverProfileItem]:
        blocked_target_ids = {
            row.receiver_profile_id
            for row in db.query(ProfileMatchRequest)
            .filter(
                ProfileMatchRequest.sender_profile_id == requester_profile_id,
                ProfileMatchRequest.status.in_(["pending", "accepted"]),
            )
            .all()
        }

        accepted_other_side_ids = {
            row.sender_profile_id
            for row in db.query(ProfileMatchRequest)
            .filter(
                ProfileMatchRequest.receiver_profile_id == requester_profile_id,
                ProfileMatchRequest.status == "accepted",
            )
            .all()
        }

        excluded_ids = blocked_target_ids.union(accepted_other_side_ids)

        rows = (
            db.query(Profile)
            .filter(Profile.id != requester_profile_id)
            .order_by(Profile.created_at.desc())
            .limit(100)
            .all()
        )

        if excluded_ids:
            rows = [profile for profile in rows if profile.id not in excluded_ids]

        bookmarked_ids = {
            row.target_profile_id
            for row in (
                db.query(ProfileBookmark)
                .filter(ProfileBookmark.requester_profile_id == requester_profile_id)
                .all()
            )
        }

        interactions = {
            row.target_profile_id: row
            for row in (
                db.query(ProfileInteraction)
                .filter(ProfileInteraction.requester_profile_id == requester_profile_id)
                .all()
            )
        }

        recent_threshold = datetime.now(timezone.utc) - timedelta(days=7)

        items = []
        for profile in rows:
            interaction = interactions.get(profile.id)
            priority_score = interaction.priority_score if interaction is not None else 60
            priority_bucket = ProfileService._priority_bucket(priority_score)

            items.append(
                DiscoverProfileItem(
                    id=profile.id,
                    uuid=profile.uuid,
                    profile_id_display=profile.uuid,
                    age=profile.age,
                    city=profile.city,
                    occupation=profile.occupation,
                    cover_photo_url=profile.cover_photo_url,
                    rating=ProfileService._calculate_rating(profile),
                    is_bookmarked=profile.id in bookmarked_ids,
                    is_new=bool(profile.created_at and profile.created_at >= recent_threshold),
                    is_unlocked=True,
                    unlock_cost=0,
                    priority_bucket=priority_bucket,
                    priority_score=priority_score,
                )
            )

        items.sort(
            key=lambda item: (
                item.priority_score,
                int(item.is_new),
                item.rating,
            ),
            reverse=True,
        )
        return items

    @staticmethod
    def record_match_interaction(
        db: Session,
        requester_profile_id: int,
        target_profile_id: int,
        action: str,
    ) -> MatchInteractionResponse | None:
        if requester_profile_id == target_profile_id:
            return None

        target = db.query(Profile).filter(Profile.id == target_profile_id).first()
        if target is None:
            return None

        priority_score = ProfileService._interaction_priority(action)

        row = (
            db.query(ProfileInteraction)
            .filter(
                ProfileInteraction.requester_profile_id == requester_profile_id,
                ProfileInteraction.target_profile_id == target_profile_id,
            )
            .first()
        )
        if row is None:
            row = ProfileInteraction(
                requester_profile_id=requester_profile_id,
                target_profile_id=target_profile_id,
                action=action,
                priority_score=priority_score,
            )
            db.add(row)
        else:
            row.action = action
            row.priority_score = priority_score

        # Keep "like" action aligned with request-sending business flow.
        if action == "like":
            existing_request = (
                db.query(ProfileMatchRequest)
                .filter(
                    ProfileMatchRequest.sender_profile_id == requester_profile_id,
                    ProfileMatchRequest.receiver_profile_id == target_profile_id,
                )
                .first()
            )
            if existing_request is None:
                db.add(
                    ProfileMatchRequest(
                        sender_profile_id=requester_profile_id,
                        receiver_profile_id=target_profile_id,
                        status="pending",
                    )
                )
            elif existing_request.status == "declined":
                existing_request.status = "pending"
                existing_request.responded_at = None

        db.commit()

        return MatchInteractionResponse(
            target_profile_id=target_profile_id,
            action=action,
            priority_bucket=ProfileService._priority_bucket(priority_score),
            priority_score=priority_score,
            interest_sent=action == "like",
        )

    @staticmethod
    def toggle_bookmark(db: Session, requester_profile_id: int, target_profile_id: int) -> BookmarkToggleResponse | None:
        if requester_profile_id == target_profile_id:
            return BookmarkToggleResponse(target_profile_id=target_profile_id, is_bookmarked=False)

        target = db.query(Profile).filter(Profile.id == target_profile_id).first()
        if target is None:
            return None

        existing = (
            db.query(ProfileBookmark)
            .filter(
                ProfileBookmark.requester_profile_id == requester_profile_id,
                ProfileBookmark.target_profile_id == target_profile_id,
            )
            .first()
        )
        if existing is not None:
            db.delete(existing)
            db.commit()
            return BookmarkToggleResponse(target_profile_id=target_profile_id, is_bookmarked=False)

        bookmark = ProfileBookmark(requester_profile_id=requester_profile_id, target_profile_id=target_profile_id)
        db.add(bookmark)
        db.commit()
        return BookmarkToggleResponse(target_profile_id=target_profile_id, is_bookmarked=True)

    @staticmethod
    def unlock_profile(db: Session, requester_profile_id: int, target_profile_id: int) -> UnlockProfileResponse | None:
        if requester_profile_id == target_profile_id:
            wallet = ProfileService._ensure_wallet(db, requester_profile_id)
            return UnlockProfileResponse(
                target_profile_id=target_profile_id,
                unlocked=True,
                already_unlocked=True,
                coins_spent=0,
                remaining_coins=wallet.coin_balance,
            )

        target = db.query(Profile).filter(Profile.id == target_profile_id).first()
        if target is None:
            return None

        cutoff = ProfileService._unlock_expiry_cutoff()

        existing_unlock = (
            db.query(ProfileUnlock)
            .filter(
                ProfileUnlock.requester_profile_id == requester_profile_id,
                ProfileUnlock.target_profile_id == target_profile_id,
                ProfileUnlock.created_at >= cutoff,
            )
            .first()
        )
        if existing_unlock is not None:
            wallet = ProfileService._ensure_wallet(db, requester_profile_id)
            return UnlockProfileResponse(
                target_profile_id=target_profile_id,
                unlocked=True,
                already_unlocked=True,
                coins_spent=0,
                remaining_coins=wallet.coin_balance,
            )

        try:
            existing_unlock_locked = (
                db.query(ProfileUnlock)
                .filter(
                    ProfileUnlock.requester_profile_id == requester_profile_id,
                    ProfileUnlock.target_profile_id == target_profile_id,
                    ProfileUnlock.created_at >= cutoff,
                )
                .with_for_update()
                .first()
            )
            if existing_unlock_locked is not None:
                wallet = (
                    db.query(ProfileWallet)
                    .filter(ProfileWallet.profile_id == requester_profile_id)
                    .with_for_update()
                    .first()
                )
                if wallet is None:
                    wallet = ProfileWallet(profile_id=requester_profile_id, coin_balance=DEFAULT_COIN_BALANCE)
                    db.add(wallet)
                    db.flush()

                return UnlockProfileResponse(
                    target_profile_id=target_profile_id,
                    unlocked=True,
                    already_unlocked=True,
                    coins_spent=0,
                    remaining_coins=wallet.coin_balance,
                )

            wallet = (
                db.query(ProfileWallet)
                .filter(ProfileWallet.profile_id == requester_profile_id)
                .with_for_update()
                .first()
            )
            if wallet is None:
                wallet = ProfileWallet(profile_id=requester_profile_id, coin_balance=DEFAULT_COIN_BALANCE)
                db.add(wallet)
                db.flush()

            if wallet.coin_balance < PROFILE_UNLOCK_COST:
                raise ValueError("Insufficient coins to unlock this profile")

            wallet.coin_balance -= PROFILE_UNLOCK_COST
            unlock = ProfileUnlock(
                requester_profile_id=requester_profile_id,
                target_profile_id=target_profile_id,
                unlock_cost=PROFILE_UNLOCK_COST,
            )
            db.add(unlock)

            remaining_coins = wallet.coin_balance
            db.commit()

            return UnlockProfileResponse(
                target_profile_id=target_profile_id,
                unlocked=True,
                already_unlocked=False,
                coins_spent=PROFILE_UNLOCK_COST,
                remaining_coins=remaining_coins,
            )
        except ValueError:
            db.rollback()
            raise
        except IntegrityError:
            db.rollback()
            wallet = ProfileService._ensure_wallet(db, requester_profile_id)
            return UnlockProfileResponse(
                target_profile_id=target_profile_id,
                unlocked=True,
                already_unlocked=True,
                coins_spent=0,
                remaining_coins=wallet.coin_balance,
            )

    @staticmethod
    def unlock_profile_idempotent(
        db: Session,
        requester_profile_id: int,
        target_profile_id: int,
        idempotency_key: str | None,
    ) -> UnlockProfileResponse | None:
        if not idempotency_key:
            return ProfileService.unlock_profile(db, requester_profile_id, target_profile_id)

        endpoint = f"unlock:{target_profile_id}"
        existing = (
            db.query(IdempotencyRecord)
            .filter(
                IdempotencyRecord.requester_profile_id == requester_profile_id,
                IdempotencyRecord.idem_key == idempotency_key,
                IdempotencyRecord.endpoint == endpoint,
            )
            .first()
        )
        if existing is not None:
            return UnlockProfileResponse(**json.loads(existing.response_json))

        result = ProfileService.unlock_profile(db, requester_profile_id, target_profile_id)
        if result is None:
            return None

        record = IdempotencyRecord(
            requester_profile_id=requester_profile_id,
            idem_key=idempotency_key,
            endpoint=endpoint,
            response_json=json.dumps(result.model_dump()),
        )
        db.add(record)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing_after_race = (
                db.query(IdempotencyRecord)
                .filter(
                    IdempotencyRecord.requester_profile_id == requester_profile_id,
                    IdempotencyRecord.idem_key == idempotency_key,
                    IdempotencyRecord.endpoint == endpoint,
                )
                .first()
            )
            if existing_after_race is not None:
                return UnlockProfileResponse(**json.loads(existing_after_race.response_json))

        return result

    @staticmethod
    def _to_profile_detail(profile: Profile) -> ProfileDetail:
        return ProfileDetail(
            id=profile.id,
            full_name=profile.full_name,
            first_name=profile.first_name,
            last_name=profile.last_name,
            email=profile.email,
            phone=profile.phone,
            gender=profile.gender,
            date_of_birth=profile.date_of_birth,
            age=profile.age,
            nationality=profile.nationality,
            profile_managed_by=profile.profile_managed_by,
            time_of_birth=profile.time_of_birth,
            height=profile.height,
            mother_tongue=profile.mother_tongue,
            religion=profile.religion,
            community=profile.community,
            marital_status=profile.marital_status,
            blood_group=profile.blood_group,
            self_description=profile.self_description,
            disability=profile.disability,
            disability_description=profile.disability_description,
            education=profile.education,
            college=profile.college,
            occupation=profile.occupation,
            designation=profile.designation,
            company=profile.company,
            work_location=profile.work_location,
            income=profile.income,
            diet=profile.diet,
            drink=profile.drink,
            smoke=profile.smoke,
            family_type=profile.family_type,
            family_status=profile.family_status,
            father_occupation=profile.father_occupation,
            mother_occupation=profile.mother_occupation,
            siblings=profile.siblings,
            family_description=profile.family_description,
            manglik_status=profile.manglik_status,
            manglik_type=profile.manglik_type,
            country_of_birth=profile.country_of_birth,
            state_of_birth=profile.state_of_birth,
            city_of_birth=profile.city_of_birth,
            currently_living_same_as_birth=profile.currently_living_same_as_birth,
            home_country=profile.home_country,
            home_state=profile.home_state,
            home_city=profile.home_city,
            city=profile.city,
            bio=profile.bio,
            cover_photo_url=profile.cover_photo_url,
            photo_gallery_json=profile.photo_gallery_json,
            is_verified=profile.is_verified,
            uuid=profile.uuid,
        )

    @staticmethod
    def list_profiles(db: Session, requester_profile_id: int | None = None) -> list[ProfileListItem]:
        query = db.query(Profile)
        if requester_profile_id is not None:
            query = query.filter(Profile.id != requester_profile_id)

        rows = query.order_by(Profile.created_at.desc()).limit(100).all()

        return [
            ProfileListItem(
                id=profile.id,
                full_name=profile.full_name,
                email=profile.email,
                phone=profile.phone,
                age=profile.age,
                city=profile.city,
                gender=profile.gender,
                bio=profile.bio,
                uuid=profile.uuid,
                cover_photo_url=profile.cover_photo_url,
            )
            for profile in rows
        ]

    @staticmethod
    def get_profile(db: Session, profile_id: int) -> ProfileDetail | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None:
            return None

        return ProfileService._to_profile_detail(profile)

    @staticmethod
    def get_profile_for_requester(db: Session, requester_profile_id: int, profile_id: int) -> ProfileDetail | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None:
            return None

        if requester_profile_id != profile_id:
            event = (
                db.query(ProfileViewEvent)
                .filter(
                    ProfileViewEvent.viewer_profile_id == requester_profile_id,
                    ProfileViewEvent.target_profile_id == profile_id,
                )
                .first()
            )
            now = datetime.now(timezone.utc)
            if event is None:
                event = ProfileViewEvent(
                    viewer_profile_id=requester_profile_id,
                    target_profile_id=profile_id,
                    view_count=1,
                    last_viewed_at=now,
                )
                db.add(event)
            else:
                event.view_count = int(event.view_count or 0) + 1
                event.last_viewed_at = now
            db.commit()

        return ProfileService._to_profile_detail(profile)

    @staticmethod
    def update_profile(db: Session, profile_id: int, payload: ProfileUpdateRequest) -> ProfileDetail | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None:
            return None

        data = payload.model_dump(exclude_unset=True)

        education_level = data.pop("education_level", None)
        degree = data.pop("degree", None)
        custom_degree = data.pop("custom_degree", None)
        custom_occupation = data.pop("custom_occupation", None)
        custom_designation = data.pop("custom_designation", None)

        if custom_degree is not None:
            text = custom_degree.strip()
            data["education"] = text or "Other"
        elif degree is not None:
            text = degree.strip()
            data["education"] = text or None
        elif education_level is not None:
            text = education_level.strip()
            data["education"] = text or None

        if custom_occupation is not None:
            text = custom_occupation.strip()
            data["occupation"] = text or "Other"

        if custom_designation is not None:
            text = custom_designation.strip()
            data["designation"] = text or "Other"

        for field, value in data.items():
            setattr(profile, field, value)

        if payload.first_name is not None or payload.last_name is not None:
            first = (profile.first_name or "").strip()
            last = (profile.last_name or "").strip()
            derived_name = f"{first} {last}".strip()
            if derived_name:
                profile.full_name = derived_name

        db.commit()
        db.refresh(profile)
        return ProfileService._to_profile_detail(profile)
