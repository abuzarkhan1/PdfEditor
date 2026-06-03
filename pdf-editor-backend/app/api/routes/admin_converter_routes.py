from __future__ import annotations

from typing import Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_storage
from app.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.db.session import get_db
from app.models.user import User
from app.repositories.converter_repository import ConverterRepository
from app.repositories.user_repository import UserRepository
from app.schemas.converter_schema import ConversionJobRetry
from app.services.cleanup_service import CleanupService
from app.services.converter_limits import ConverterLimitService
from app.services.converter_service import ConverterService
from app.utils.serializers import conversion_batch_to_dict, conversion_job_to_dict

router = APIRouter(prefix="/admin/converter", tags=["admin-converter"])


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise AppError("ADMIN_REQUIRED", "This action requires an admin account.", "permission_error", 403)
    return current_user


@router.get("/jobs")
def list_jobs(
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    jobs = ConverterRepository(db).list_jobs_admin(status=status, limit=limit, offset=offset)
    return {"jobs": [conversion_job_to_dict(job) for job in jobs], "limit": limit, "offset": offset}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    job = ConverterRepository(db).get_job(job_id)
    if not job:
        raise NotFoundError("The conversion job could not be found.")
    return conversion_job_to_dict(job)


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    repository = ConverterRepository(db)
    job = repository.get_job(job_id)
    if not job:
        raise NotFoundError("The conversion job could not be found.")
    if job.status not in {"pending", "queued", "running"}:
        raise AppError("JOB_NOT_CANCELABLE", "This conversion job cannot be canceled right now.", "conversion_error", 400)
    repository.update_job(job, status="canceled", stage="canceled", progress=1)
    return conversion_job_to_dict(repository.get_job(job_id))


@router.post("/jobs/{job_id}/retry")
def retry_job(
    job_id: str,
    payload: Optional[ConversionJobRetry] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    repository = ConverterRepository(db)
    job = repository.get_job(job_id)
    if not job:
        raise NotFoundError("The conversion job could not be found.")
    owner = UserRepository(db).get(job.user_id)
    if not owner:
        raise NotFoundError("The job owner could not be found.")
    return ConverterService(get_storage(), get_settings(), db).retry_job(job_id, payload, owner)


@router.get("/batches")
def list_batches(
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    batches = ConverterRepository(db).list_batches_admin(status=status, limit=limit, offset=offset)
    return {
        "batches": [
            conversion_batch_to_dict(batch, [conversion_job_to_dict(job) for job in sorted(batch.jobs, key=lambda item: item.created_at)])
            for batch in batches
        ],
        "limit": limit,
        "offset": offset,
    }


@router.get("/batches/{batch_id}")
def get_batch(batch_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    batch = ConverterRepository(db).get_batch(batch_id)
    if not batch:
        raise NotFoundError("The conversion batch could not be found.")
    return conversion_batch_to_dict(batch, [conversion_job_to_dict(job) for job in sorted(batch.jobs, key=lambda item: item.created_at)])


@router.post("/batches/{batch_id}/cancel")
def cancel_batch(batch_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    repository = ConverterRepository(db)
    batch = repository.get_batch(batch_id)
    if not batch:
        raise NotFoundError("The conversion batch could not be found.")
    owner = UserRepository(db).get(batch.user_id)
    if not owner:
        raise NotFoundError("The batch owner could not be found.")
    return ConverterService(get_storage(), get_settings(), db).cancel_batch(batch_id, owner)


@router.delete("/uploads/{upload_id}")
def delete_upload(upload_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    repository = ConverterRepository(db)
    upload = repository.get_upload(upload_id)
    if not upload:
        raise NotFoundError("The uploaded file could not be found.")
    owner = UserRepository(db).get(upload.user_id)
    if not owner:
        raise NotFoundError("The upload owner could not be found.")
    return ConverterService(get_storage(), get_settings(), db).delete_upload(upload_id, owner)


@router.get("/limits")
def list_limits(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return {"limits": ConverterLimitService(db, get_settings()).list_limits()}


@router.put("/limits/{plan}")
def update_limit(plan: str, payload: Dict, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if plan not in {"guest", "free", "admin"}:
        raise AppError("INVALID_PLAN", "Choose a supported plan: guest, free, or admin.", "validation_error", 400)
    return ConverterLimitService(db, get_settings()).upsert_limit(plan, payload)


@router.post("/cleanup-expired")
def cleanup_expired(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return CleanupService(get_storage(), db).cleanup_all_expired()
