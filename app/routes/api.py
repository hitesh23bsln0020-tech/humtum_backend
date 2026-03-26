from fastapi import APIRouter

from app.http.controllers.engagement_controller import router as engagement_router
from app.http.controllers.auth_controller import router as auth_router
from app.http.controllers.lookup_admin_controller import router as lookup_admin_router
from app.http.controllers.lookup_controller import router as lookup_router
from app.http.controllers.profile_controller import router as profile_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(profile_router, prefix="/profiles", tags=["profiles"])
api_router.include_router(engagement_router, prefix="/engagement", tags=["engagement"])
api_router.include_router(engagement_router, prefix="", tags=["engagement-compat"])
api_router.include_router(lookup_router, prefix="/lookups", tags=["lookups"])
api_router.include_router(lookup_admin_router, prefix="/admin/lookups", tags=["admin-lookups"])
