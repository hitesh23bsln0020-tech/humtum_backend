from celery import Celery

from app.core.config import settings


celery_app = Celery(
    "matrimonial_workers",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)

# Keep import explicit so workers are discoverable.
celery_app.autodiscover_tasks(["app.workers"])
