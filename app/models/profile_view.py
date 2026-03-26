from datetime import datetime

from sqlalchemy import DateTime, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileViewEvent(Base):
    __tablename__ = "profile_view_events"
    __table_args__ = (
        UniqueConstraint("viewer_profile_id", "target_profile_id", name="uq_profile_view_pair"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    viewer_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    target_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())