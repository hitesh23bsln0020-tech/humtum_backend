from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.lookup import ProfileFormLookupsResponse
from app.services.lookup_service import LookupService

router = APIRouter()


@router.get("/profile-form", response_model=ProfileFormLookupsResponse)
def get_profile_form_lookups(db: Session = Depends(get_db)):
    return LookupService.get_profile_form_lookups(db)
