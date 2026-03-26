from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileInteraction(Base):
    __tablename__ = "profile_interactions"
    __table_args__ = (
        UniqueConstraint("requester_profile_id", "target_profile_id", name="uq_profile_interaction_pair"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    requester_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    target_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False, default="later")
    priority_score: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
