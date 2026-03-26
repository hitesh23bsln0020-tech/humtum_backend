from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, RegisterResponse, VerifyOtpRequest, VerifyOtpResponse
from app.schemas.profile import ProfileDetail
from app.services.auth_service import AuthService
from app.services.profile_service import ProfileService

router = APIRouter()


@router.post("/register", response_model=RegisterResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    return AuthService.register(db, payload)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    response = AuthService.login(db, payload.email, payload.password)
    if response is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return response


@router.post("/send-otp")
def send_otp(payload: dict, db: Session = Depends(get_db)):
    """Generate and send OTP to mobile and email"""
    profile_id = payload.get("profile_id")
    mobile = payload.get("mobile")
    
    if not profile_id or not mobile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing profile_id or mobile")
    
    result = AuthService.send_otp(db, profile_id, mobile)
    if not result.get("success"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("message"))
    
    return result


@router.post("/verify-otp", response_model=VerifyOtpResponse)
def verify_otp(payload: VerifyOtpRequest, db: Session = Depends(get_db)):
    response = AuthService.verify_otp(db, payload.profile_id, payload.otp)
    if response is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP or profile")
    return response


@router.get("/me", response_model=ProfileDetail)
def me(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization header")

    parts = authorization.split(" ", 1)
    token = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else authorization
    subject = decode_access_token(token)
    if not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    try:
        profile_id = int(subject)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")

    profile = ProfileService.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    return profile
