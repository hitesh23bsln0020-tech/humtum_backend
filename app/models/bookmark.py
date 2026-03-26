from datetime import datetime

from sqlalchemy import DateTime, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileBookmark(Base):
    __tablename__ = "profile_bookmarks"
    __table_args__ = (UniqueConstraint("requester_profile_id", "target_profile_id", name="uq_profile_bookmark_pair"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    requester_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    target_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
