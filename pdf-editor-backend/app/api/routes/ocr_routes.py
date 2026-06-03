from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.dependencies import get_current_user, get_ocr_service
from app.models.user import User
from app.schemas.job_schema import ProcessingJobRead
from app.services.ocr_service import OcrService

router = APIRouter(prefix="/ocr", tags=["ocr"])


class OcrRunRequest(BaseModel):
    force: Optional[bool] = False


@router.post("/{document_id}/run", response_model=ProcessingJobRead)
def run_ocr(
    document_id: str,
    payload: Optional[OcrRunRequest] = None,
    service: OcrService = Depends(get_ocr_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_or_run_ocr_job(document_id, current_user, force=bool(payload.force if payload else False))


@router.get("/jobs/{job_id}", response_model=ProcessingJobRead)
def get_ocr_job(
    job_id: str,
    service: OcrService = Depends(get_ocr_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_job(job_id, current_user)
