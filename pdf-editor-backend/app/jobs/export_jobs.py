from __future__ import annotations

from app.celery_app import celery_app
from app.config import get_settings
from app.core.storage import create_storage
from app.db.session import get_session_local
from app.repositories.user_repository import UserRepository
from app.services.export_service import ExportService


@celery_app.task(name="app.jobs.export_jobs.run_export_job")
def run_export_job(job_id: str, user_id: str):
    settings = get_settings()
    db = get_session_local()()
    try:
        user = UserRepository(db).get(user_id)
        if not user:
            raise ValueError("User not found for export job.")
        service = ExportService(create_storage(settings), db)
        return service.run_export_job(job_id, user)
    finally:
        db.close()
