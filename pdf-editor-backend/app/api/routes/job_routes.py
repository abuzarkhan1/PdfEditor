from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_user, get_document_service, get_job_service, get_ocr_service
from app.models.user import User
from app.schemas.job_schema import ProcessingJobListRead, ProcessingJobRead
from app.services.document_service import DocumentService
from app.services.job_service import JobService
from app.services.ocr_service import OcrService

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=ProcessingJobListRead)
def list_jobs(service: JobService = Depends(get_job_service), current_user: User = Depends(get_current_user)):
    return {"jobs": service.list_jobs(current_user)}


@router.get("/{job_id}", response_model=ProcessingJobRead)
def get_job(job_id: str, service: JobService = Depends(get_job_service), current_user: User = Depends(get_current_user)):
    return service.get_job(job_id, current_user)


@router.post("/{job_id}/run", response_model=ProcessingJobRead)
def run_job(
    job_id: str,
    service: JobService = Depends(get_job_service),
    documents: DocumentService = Depends(get_document_service),
    ocr: OcrService = Depends(get_ocr_service),
    current_user: User = Depends(get_current_user),
):
    job = service.get_job(job_id, current_user)
    if job["job_type"] == "analysis":
        documents.run_analysis_job(job_id, current_user)
        return service.get_job(job_id, current_user)
    if job["job_type"] == "ocr":
        ocr.run_ocr_job(job_id, current_user)
        return service.get_job(job_id, current_user)
    return job
