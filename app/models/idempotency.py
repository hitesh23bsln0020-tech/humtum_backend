from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"
    __table_args__ = (
        UniqueConstraint("requester_profile_id", "idem_key", "endpoint", name="uq_idem_requester_key_endpoint"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    requester_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    idem_key: Mapped[str] = mapped_column(String(128), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(120), nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
