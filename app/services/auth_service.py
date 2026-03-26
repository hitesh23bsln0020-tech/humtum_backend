from sqlalchemy.orm import Session
import random
import string
from datetime import datetime, timedelta

from app.core.security import create_access_token, hash_password, verify_password
from app.models.profile import Profile
from app.schemas.auth import AuthResponse, PublicProfile, RegisterRequest, RegisterResponse, VerifyOtpResponse

# In-memory OTP storage: {profile_id: (otp_code, expiry_time)}
OTP_STORE = {}

class AuthService:
    @staticmethod
    def _generate_unique_profile_uuid(db: Session) -> str:
        while True:
            code = f"HT{random.randint(100000, 999999)}"
            exists = db.query(Profile).filter(Profile.uuid == code).first()
            if exists is None:
                return code

    @staticmethod
    def _generate_otp(length=6):
        """Generate a random 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def send_otp(db: Session, profile_id: int, mobile: str) -> dict:
        """Generate and send OTP to mobile and email"""
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None:
            return {"success": False, "message": "Profile not found"}
        
        # Generate OTP
        otp = AuthService._generate_otp()
        expiry = datetime.now() + timedelta(minutes=10)
        OTP_STORE[profile_id] = (otp, expiry)
        
        # TODO: Send OTP via SMS to mobile
        # TODO: Send OTP via Email to profile.email
        # For now, just log it
        print(f"[OTP SENT] Profile: {profile_id}, Mobile: {mobile}, Email: {profile.email}, OTP: {otp}")
        
        return {
            "success": True,
            "message": "OTP sent to your mobile and email",
            "otp": otp  # Return for development only
        }

    @staticmethod
    def register(db: Session, payload: RegisterRequest) -> RegisterResponse:
        existing_profile = db.query(Profile).filter(Profile.email == payload.email).first()

        if existing_profile is not None:
            return RegisterResponse(success=False, profile_id=existing_profile.id, message="Email already registered. Please login.")

        full_name = (payload.name or f"{payload.first_name or ''} {payload.last_name or ''}".strip() or "User").strip()
        profile = Profile(
            uuid=AuthService._generate_unique_profile_uuid(db),
            full_name=full_name,
            first_name=(payload.first_name or "").strip() or None,
            last_name=(payload.last_name or "").strip() or None,
            email=payload.email,
            phone=payload.mobile,
            hashed_password=hash_password(payload.password),
            is_verified=False,
            gender=payload.gender,
            date_of_birth=payload.date_of_birth,
            age=payload.age,
            nationality=payload.nationality,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return RegisterResponse(success=True, profile_id=profile.id, message="Registered successfully")

    @staticmethod
    def login(db: Session, email: str, password: str) -> AuthResponse | None:
        profile = db.query(Profile).filter(Profile.email == email).first()
        if not profile or not verify_password(password, profile.hashed_password):
            return None

        if not profile.uuid:
            profile.uuid = AuthService._generate_unique_profile_uuid(db)
            db.commit()
            db.refresh(profile)

        token = create_access_token(str(profile.id))
        return AuthResponse(
            success=True,
            token=token,
            profile=PublicProfile(
                id=profile.id,
                uuid=profile.uuid,
                full_name=profile.full_name,
                email=profile.email,
                phone=profile.phone,
                first_name=profile.first_name,
                last_name=profile.last_name,
                gender=profile.gender,
                city=profile.city,
                bio=profile.bio,
                cover_photo_url=profile.cover_photo_url,
                photo_gallery_json=profile.photo_gallery_json,
                is_verified=profile.is_verified,
            ),
        )

    @staticmethod
    def verify_otp(db: Session, profile_id: int, otp: str) -> VerifyOtpResponse | None:
        profile = db.query(Profile).filter(Profile.id == profile_id).first()
        if profile is None:
            return None

        # Check OTP from store
        if profile_id not in OTP_STORE:
            return None
        
        stored_otp, expiry = OTP_STORE[profile_id]
        
        # Check if OTP expired
        if datetime.now() > expiry:
            del OTP_STORE[profile_id]
            return None
        
        # Check if OTP matches
        if otp != stored_otp:
            return None

        profile.is_verified = True
        db.commit()
        
        # Clean up stored OTP
        del OTP_STORE[profile_id]
        
        return VerifyOtpResponse(success=True, message="OTP verified")
