from __future__ import annotations

from app.celery_app import celery_app
from app.config import get_settings
from app.core.storage import create_storage
from app.db.session import get_session_local
from app.repositories.user_repository import UserRepository
from app.services.ocr_service import OcrService


@celery_app.task(name="app.jobs.ocr_jobs.run_ocr_job")
def run_ocr_job(job_id: str, user_id: str):
    settings = get_settings()
    db = get_session_local()()
    try:
        user = UserRepository(db).get(user_id)
        if not user:
            raise ValueError("User not found for OCR job.")
        service = OcrService(create_storage(settings), settings, db)
        return service.run_ocr_job(job_id, user)
    finally:
        db.close()
