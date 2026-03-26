from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileMatchRequest(Base):
    __tablename__ = "profile_match_requests"
    __table_args__ = (UniqueConstraint("sender_profile_id", "receiver_profile_id", name="uq_match_request_pair"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    sender_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    receiver_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
