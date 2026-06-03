from __future__ import annotations

from app.celery_app import celery_app
from app.config import get_settings
from app.core.storage import create_storage
from app.db.session import get_session_local
from app.models.user import User
from app.services.converter_service import ConverterService


@celery_app.task(name="converter.run_conversion_job")
def run_conversion_job(job_id: str, user_id: str):
    settings = get_settings()
    db = get_session_local()()
    try:
        user = db.query(User).filter(User.id == user_id).one()
        service = ConverterService(create_storage(settings), settings, db)
        return service.run_conversion_job(job_id, user)
    finally:
        db.close()


@celery_app.task(name="converter.run_conversion_batch")
def run_conversion_batch(batch_id: str, user_id: str):
    settings = get_settings()
    db = get_session_local()()
    try:
        user = db.query(User).filter(User.id == user_id).one()
        service = ConverterService(create_storage(settings), settings, db)
        return service.run_conversion_batch(batch_id, user)
    finally:
        db.close()
