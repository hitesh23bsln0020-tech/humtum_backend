from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    name: str | None = None
    email: EmailStr
    password: str = Field(min_length=6)
    mobile: str | None = None
    gender: str | None = None
    date_of_birth: str | None = None
    age: int | None = None
    nationality: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class VerifyOtpRequest(BaseModel):
    profile_id: int
    otp: str = Field(min_length=4, max_length=8)


class PublicProfile(BaseModel):
    id: int
    uuid: str
    full_name: str
    email: str
    phone: str | None
    first_name: str | None = None
    last_name: str | None = None
    gender: str | None
    city: str | None
    bio: str | None
    cover_photo_url: str | None = None
    photo_gallery_json: str | None = None
    is_verified: bool


class AuthResponse(BaseModel):
    success: bool
    token: str
    profile: PublicProfile


class RegisterResponse(BaseModel):
    success: bool
    profile_id: int
    message: str


class VerifyOtpResponse(BaseModel):
    success: bool
    message: str
