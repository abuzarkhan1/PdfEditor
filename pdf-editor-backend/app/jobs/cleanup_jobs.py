from __future__ import annotations

from app.celery_app import celery_app
from app.config import get_settings
from app.core.storage import create_storage
from app.db.session import get_session_local
from app.services.cleanup_service import CleanupService


@celery_app.task(name="app.jobs.cleanup_jobs.cleanup_expired_documents")
def cleanup_expired_documents() -> int:
    settings = get_settings()
    db = get_session_local()()
    try:
        return CleanupService(create_storage(settings), db).cleanup_all_expired()["deleted_count"]
    finally:
        db.close()
