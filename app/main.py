from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from redis import from_url as redis_from_url
from sqlalchemy import text
import logging

from app.admin.setup import setup_admin
from app.core.config import settings
from app.core.logging import setup_structured_logging, set_request_id, get_request_id
from app.db.base import Base
from app.db.session import SessionLocal, engine
import app.models  # noqa: F401
from app.routes.api import api_router
from app.services.lookup_seed_service import seed_default_lookups

logger = logging.getLogger(__name__)

# Configure structured logging at module import time
setup_structured_logging(level=logging.INFO if not settings.APP_DEBUG else logging.DEBUG)


app = FastAPI(title=settings.APP_NAME, debug=settings.APP_DEBUG)

uploads_dir = Path("uploads")
uploads_dir.mkdir(parents=True, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id_middleware(request: Request, call_next):
    """Middleware to add request-id correlation to all requests."""
    # Try to get request ID from header, or generate new one
    request_id = request.headers.get("X-Request-ID")
    request_id = set_request_id(request_id)
    
    # Add to response headers for tracing
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


setup_admin(app)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")


@app.on_event("startup")
def init_database() -> None:
    settings.validate_runtime()

    # Keep implicit schema creation limited to development.
    if settings.APP_ENV.lower() == "development":
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        seed_default_lookups(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.APP_NAME}


@app.get("/ready")
def ready():
    db_ok = False
    redis_ok = False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    try:
        client = redis_from_url(settings.REDIS_URL, decode_responses=True)
        redis_ok = bool(client.ping())
    except Exception:
        redis_ok = False

    status_text = "ok" if db_ok and redis_ok else "degraded"
    return {
        "status": status_text,
        "service": settings.APP_NAME,
        "checks": {
            "database": "ok" if db_ok else "error",
            "redis": "ok" if redis_ok else "error",
        },
    }
