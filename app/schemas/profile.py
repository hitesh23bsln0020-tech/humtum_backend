from pydantic import BaseModel, field_validator, model_validator
from typing import Literal


class ProfileListItem(BaseModel):
    id: int
    uuid: str
    full_name: str
    email: str
    phone: str | None
    age: int | None
    city: str | None
    gender: str | None
    bio: str | None
    cover_photo_url: str | None = None


class DiscoverProfileItem(BaseModel):
    id: int
    uuid: str
    profile_id_display: str
    age: int | None
    city: str | None
    occupation: str | None
    cover_photo_url: str | None
    rating: float
    is_bookmarked: bool
    is_new: bool
    is_unlocked: bool
    unlock_cost: int
    priority_bucket: Literal["high", "medium", "low"] = "medium"
    priority_score: int = 60


class MatchInteractionRequest(BaseModel):
    action: Literal["like", "later", "cross"]


class MatchInteractionResponse(BaseModel):
    target_profile_id: int
    action: Literal["like", "later", "cross"]
    priority_bucket: Literal["high", "medium", "low"]
    priority_score: int
    interest_sent: bool = False


class ProfileWalletResponse(BaseModel):
    profile_id: int
    coin_balance: int


class UnlockProfileResponse(BaseModel):
    target_profile_id: int
    unlocked: bool
    already_unlocked: bool = False
    coins_spent: int
    remaining_coins: int


class BookmarkToggleResponse(BaseModel):
    target_profile_id: int
    is_bookmarked: bool


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    gender: str | None = None
    date_of_birth: str | None = None
    age: int | None = None
    nationality: str | None = None
    profile_managed_by: str | None = None
    time_of_birth: str | None = None
    height: str | None = None
    mother_tongue: str | None = None
    religion: str | None = None
    community: str | None = None
    marital_status: str | None = None
    blood_group: str | None = None
    self_description: str | None = None
    disability: str | None = None
    disability_description: str | None = None
    education_level: str | None = None
    degree: str | None = None
    custom_degree: str | None = None
    education: str | None = None
    college: str | None = None
    custom_occupation: str | None = None
    occupation: str | None = None
    custom_designation: str | None = None
    designation: str | None = None
    company: str | None = None
    work_location: str | None = None
    income: str | None = None
    diet: str | None = None
    drink: str | None = None
    smoke: str | None = None
    family_type: str | None = None
    family_status: str | None = None
    father_occupation: str | None = None
    mother_occupation: str | None = None
    siblings: str | None = None
    family_description: str | None = None
    manglik_status: str | None = None
    manglik_type: str | None = None
    country_of_birth: str | None = None
    state_of_birth: str | None = None
    city_of_birth: str | None = None
    currently_living_same_as_birth: bool | None = None
    home_country: str | None = None
    home_state: str | None = None
    home_city: str | None = None
    city: str | None = None
    bio: str | None = None
    cover_photo_url: str | None = None
    photo_gallery_json: str | None = None

    @field_validator("custom_degree", "custom_occupation", "custom_designation", mode="before")
    @classmethod
    def normalize_custom_text(cls, value):
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @model_validator(mode="after")
    def validate_other_requirements(self):
        if (self.education_level == "Other" or self.degree == "Other") and not self.custom_degree:
            raise ValueError("Please provide custom degree when selecting Other")

        if self.occupation == "Other" and not self.custom_occupation:
            raise ValueError("Please provide custom occupation when selecting Other")

        if self.designation == "Other" and not self.custom_designation:
            raise ValueError("Please provide custom designation when selecting Other")

        return self


class ProfileDetail(BaseModel):
    id: int
    uuid: str
    full_name: str
    first_name: str | None
    last_name: str | None
    email: str
    phone: str | None
    gender: str | None
    date_of_birth: str | None
    age: int | None
    nationality: str | None
    profile_managed_by: str | None
    time_of_birth: str | None
    height: str | None
    mother_tongue: str | None
    religion: str | None
    community: str | None
    marital_status: str | None
    blood_group: str | None
    self_description: str | None
    disability: str | None
    disability_description: str | None
    education: str | None
    college: str | None
    occupation: str | None
    designation: str | None
    company: str | None
    work_location: str | None
    income: str | None
    diet: str | None
    drink: str | None
    smoke: str | None
    family_type: str | None
    family_status: str | None
    father_occupation: str | None
    mother_occupation: str | None
    siblings: str | None
    family_description: str | None
    manglik_status: str | None
    manglik_type: str | None
    country_of_birth: str | None
    state_of_birth: str | None
    city_of_birth: str | None
    currently_living_same_as_birth: bool | None
    home_country: str | None
    home_state: str | None
    home_city: str | None
    city: str | None
    bio: str | None
    cover_photo_url: str | None
    photo_gallery_json: str | None
    is_verified: bool
