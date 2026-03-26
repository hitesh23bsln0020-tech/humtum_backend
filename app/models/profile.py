from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uuid: Mapped[str] = mapped_column(String(8), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    date_of_birth: Mapped[str | None] = mapped_column(String(20), nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nationality: Mapped[str | None] = mapped_column(String(60), nullable=True)

    profile_managed_by: Mapped[str | None] = mapped_column(String(50), nullable=True)
    time_of_birth: Mapped[str | None] = mapped_column(String(20), nullable=True)
    height: Mapped[str | None] = mapped_column(String(20), nullable=True)
    mother_tongue: Mapped[str | None] = mapped_column(String(50), nullable=True)
    religion: Mapped[str | None] = mapped_column(String(50), nullable=True)
    community: Mapped[str | None] = mapped_column(String(80), nullable=True)
    marital_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    blood_group: Mapped[str | None] = mapped_column(String(10), nullable=True)
    self_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    disability: Mapped[str | None] = mapped_column(String(10), nullable=True)
    disability_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    education: Mapped[str | None] = mapped_column(String(120), nullable=True)
    college: Mapped[str | None] = mapped_column(String(150), nullable=True)
    occupation: Mapped[str | None] = mapped_column(String(80), nullable=True)
    designation: Mapped[str | None] = mapped_column(String(80), nullable=True)
    company: Mapped[str | None] = mapped_column(String(120), nullable=True)
    work_location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    income: Mapped[str | None] = mapped_column(String(60), nullable=True)

    diet: Mapped[str | None] = mapped_column(String(30), nullable=True)
    drink: Mapped[str | None] = mapped_column(String(20), nullable=True)
    smoke: Mapped[str | None] = mapped_column(String(20), nullable=True)

    family_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    family_status: Mapped[str | None] = mapped_column(String(60), nullable=True)
    father_occupation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    mother_occupation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    siblings: Mapped[str | None] = mapped_column(String(100), nullable=True)
    family_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    manglik_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    manglik_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    country_of_birth: Mapped[str | None] = mapped_column(String(80), nullable=True)
    state_of_birth: Mapped[str | None] = mapped_column(String(80), nullable=True)
    city_of_birth: Mapped[str | None] = mapped_column(String(80), nullable=True)
    currently_living_same_as_birth: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    home_country: Mapped[str | None] = mapped_column(String(80), nullable=True)
    home_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    home_city: Mapped[str | None] = mapped_column(String(80), nullable=True)

    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    photo_gallery_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
