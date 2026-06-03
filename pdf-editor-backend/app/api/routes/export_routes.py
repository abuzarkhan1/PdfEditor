from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.config import get_settings
from app.api.dependencies import get_current_user, get_export_service
from app.core.security import verify_file_token_resource
from app.models.user import User
from app.schemas.export_schema import ExportJobRead, ExportPreviewRead
from app.services.export_service import ExportService

router = APIRouter(prefix="/export", tags=["export"])


@router.post("/{document_id}", response_model=ExportJobRead)
def export_document(
    document_id: str,
    service: ExportService = Depends(get_export_service),
    current_user: User = Depends(get_current_user),
):
    return service.export_document(document_id, current_user)


@router.post("/{document_id}/preview-quality", response_model=ExportPreviewRead)
def preview_quality(
    document_id: str,
    service: ExportService = Depends(get_export_service),
    current_user: User = Depends(get_current_user),
):
    return service.preview_quality(document_id, current_user)


@router.get("/jobs/{job_id}", response_model=ExportJobRead)
def get_export_job(
    job_id: str,
    service: ExportService = Depends(get_export_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_job(job_id, current_user)


@router.get("/jobs/{job_id}/download")
def download_export(
    job_id: str,
    file_token: Optional[str] = Query(default=None),
    service: ExportService = Depends(get_export_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(file_token, f"exports/{job_id}/download", get_settings().jwt_secret_key)
    return FileResponse(
        service.get_download_path(job_id, current_user),
        media_type="application/pdf",
        filename=f"exactpdf-export-{job_id}.pdf",
    )
