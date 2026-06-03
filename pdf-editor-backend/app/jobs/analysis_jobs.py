from __future__ import annotations

from app.celery_app import celery_app
from app.config import get_settings
from app.core.storage import create_storage
from app.db.session import get_session_local
from app.repositories.user_repository import UserRepository
from app.services.document_service import DocumentService


@celery_app.task(name="app.jobs.analysis_jobs.run_analysis_job")
def run_analysis_job(job_id: str, user_id: str):
    settings = get_settings()
    db = get_session_local()()
    try:
        user = UserRepository(db).get(user_id)
        if not user:
            raise ValueError("User not found for analysis job.")
        service = DocumentService(create_storage(settings), settings, db)
        return service.run_analysis_job(job_id, user)
    finally:
        db.close()
