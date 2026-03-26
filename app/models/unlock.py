from datetime import datetime

from sqlalchemy import DateTime, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProfileWallet(Base):
    __tablename__ = "profile_wallets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    profile_id: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    coin_balance: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ProfileUnlock(Base):
    __tablename__ = "profile_unlocks"
    __table_args__ = (UniqueConstraint("requester_profile_id", "target_profile_id", name="uq_profile_unlock_pair"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    requester_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    target_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    unlock_cost: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
