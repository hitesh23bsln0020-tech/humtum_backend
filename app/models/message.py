from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileMessage(Base):
    __tablename__ = "profile_messages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    sender_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    receiver_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
