from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.schemas.profile import (
    BookmarkToggleResponse,
    DiscoverProfileItem,
    MatchInteractionRequest,
    MatchInteractionResponse,
    ProfileDetail,
    ProfileListItem,
    ProfileUpdateRequest,
    ProfileWalletResponse,
    UnlockProfileResponse,
)
from app.services.profile_service import ProfileService

router = APIRouter()

ALLOWED_IMAGE_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _get_profile_id_from_auth_header(authorization: str | None) -> int:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization header")

    parts = authorization.split(" ", 1)
    token = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else authorization
    subject = decode_access_token(token)
    if not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    try:
        return int(subject)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")


@router.get("", response_model=list[ProfileListItem])
def list_profiles(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id: int | None = None
    if authorization:
        requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return ProfileService.list_profiles(db, requester_profile_id=requester_profile_id)


@router.get("/discover/feed", response_model=list[DiscoverProfileItem])
def discover_profiles(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return ProfileService.list_discover_profiles(db, requester_profile_id)


@router.post("/{profile_id}/match-interaction", response_model=MatchInteractionResponse)
def match_interaction(
    profile_id: int,
    payload: MatchInteractionRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    result = ProfileService.record_match_interaction(db, requester_profile_id, profile_id, payload.action)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return result


@router.get("/me/wallet", response_model=ProfileWalletResponse)
def get_my_wallet(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    return ProfileService.get_wallet(db, requester_profile_id)


@router.post("/{profile_id}/unlock", response_model=UnlockProfileResponse)
def unlock_profile(
    profile_id: int,
    authorization: str | None = Header(default=None),
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    try:
        result = ProfileService.unlock_profile_idempotent(
            db,
            requester_profile_id,
            profile_id,
            idempotency_key=idempotency_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc

    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return result


@router.post("/{profile_id}/bookmark", response_model=BookmarkToggleResponse)
def toggle_bookmark(
    profile_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    result = ProfileService.toggle_bookmark(db, requester_profile_id, profile_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return result


@router.get("/{profile_id}", response_model=ProfileDetail)
def get_profile(
    profile_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    profile = ProfileService.get_profile_for_requester(db, requester_profile_id, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@router.put("/{profile_id}", response_model=ProfileDetail)
def update_profile(profile_id: int, payload: ProfileUpdateRequest, db: Session = Depends(get_db)):
    profile = ProfileService.update_profile(db, profile_id, payload)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@router.post("/{profile_id}/upload-image")
async def upload_profile_image(
    profile_id: int,
    request: Request,
    image: UploadFile = File(...),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    requester_profile_id = _get_profile_id_from_auth_header(authorization)
    if requester_profile_id != profile_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to upload for this profile")

    profile = ProfileService.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    ext = ALLOWED_IMAGE_CONTENT_TYPES.get((image.content_type or "").lower())
    if not ext:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only JPG, PNG, or WEBP images are allowed")

    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)

    file_name = f"profile_{profile_id}_{uuid4().hex}{ext}"
    file_path = uploads_dir / file_name
    content = await image.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image file is empty")

    file_path.write_bytes(content)

    image_url = str(request.base_url).rstrip("/") + f"/uploads/{file_name}"
    return {"url": image_url}
