from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.unlock import ProfileUnlock
from app.workers.celery_app import celery_app


def expire_profile_unlocks(db: Session | None = None) -> int:
    own_session = db is None
    session = db or SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.PROFILE_UNLOCK_VALID_HOURS)
        deleted = (
            session.query(ProfileUnlock)
            .filter(ProfileUnlock.created_at < cutoff)
            .delete(synchronize_session=False)
        )
        session.commit()
        return int(deleted)
    finally:
        if own_session:
            session.close()


@celery_app.task(name="app.workers.expire_profile_unlocks")
def expire_profile_unlocks_task() -> int:
    return expire_profile_unlocks()
