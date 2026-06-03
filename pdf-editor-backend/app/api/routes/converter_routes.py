from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse

from app.api.dependencies import get_converter_service, get_current_user
from app.config import get_settings
from app.core.security import verify_file_token_resource
from app.models.user import User
from app.schemas.converter_schema import (
    ConversionHistoryRead,
    ConversionBatchRead,
    ConversionJobCreate,
    ConversionJobEnvelopeRead,
    ConversionJobRetry,
    ConversionJobRead,
    ConverterFormatsRead,
    ConverterPreviewRead,
    ConverterUploadListRead,
    DeleteUploadRead,
)
from app.services.converter_service import ConverterService

router = APIRouter(prefix="/converter", tags=["converter"])


@router.get("/formats", response_model=ConverterFormatsRead)
def supported_formats(service: ConverterService = Depends(get_converter_service)):
    return service.supported_formats()


@router.post("/uploads", response_model=ConverterUploadListRead)
async def upload_files(
    files: List[UploadFile] = File(...),
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return await service.upload_files(files, current_user)


@router.get("/uploads/{upload_id}/preview", response_model=ConverterPreviewRead)
def preview_upload(
    upload_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.preview_upload(upload_id, current_user)


@router.get("/previews/{upload_id}", response_model=ConverterPreviewRead)
def preview_upload_alias(
    upload_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.preview_upload(upload_id, current_user)


@router.delete("/uploads/{upload_id}", response_model=DeleteUploadRead)
def delete_upload(
    upload_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.delete_upload(upload_id, current_user)


@router.post("/jobs", response_model=ConversionJobEnvelopeRead)
def create_job(
    payload: ConversionJobCreate,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_job(payload, current_user)


@router.get("/jobs/{job_id}", response_model=ConversionJobRead)
def get_job(
    job_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_job(job_id, current_user)


@router.post("/jobs/{job_id}/run", response_model=ConversionJobRead)
def run_job(
    job_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.run_conversion_job(job_id, current_user)


@router.post("/jobs/{job_id}/cancel", response_model=ConversionJobRead)
def cancel_job(
    job_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.cancel_job(job_id, current_user)


@router.post("/jobs/{job_id}/retry", response_model=ConversionJobEnvelopeRead)
def retry_job(
    job_id: str,
    payload: Optional[ConversionJobRetry] = None,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.retry_job(job_id, payload, current_user)


@router.get("/batches/{batch_id}", response_model=ConversionBatchRead)
def get_batch(
    batch_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_batch(batch_id, current_user)


@router.post("/batches/{batch_id}/run", response_model=ConversionBatchRead)
def run_batch(
    batch_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.run_conversion_batch(batch_id, current_user)


@router.post("/batches/{batch_id}/cancel", response_model=ConversionBatchRead)
def cancel_batch(
    batch_id: str,
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.cancel_batch(batch_id, current_user)


@router.get("/history", response_model=ConversionHistoryRead)
def history(
    limit: int = Query(default=50, ge=1, le=100),
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    return service.history(current_user, limit)


@router.get("/batches/{batch_id}/download.zip")
def download_batch_zip(
    batch_id: str,
    file_token: Optional[str] = Query(default=None),
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(file_token, f"converter/batches/{batch_id}/download.zip", get_settings().jwt_secret_key)
    download = service.batch_zip_download(batch_id, current_user)
    return FileResponse(
        download["path"],
        media_type="application/zip",
        filename=download["file_name"],
    )


@router.get("/jobs/{job_id}/download.zip")
def download_job_zip(
    job_id: str,
    file_token: Optional[str] = Query(default=None),
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(file_token, f"converter/jobs/{job_id}/download.zip", get_settings().jwt_secret_key)
    download = service.zip_download(job_id, current_user)
    return FileResponse(
        download["path"],
        media_type="application/zip",
        filename=download["file_name"],
    )


@router.get("/jobs/{job_id}/download")
def download_output(
    job_id: str,
    file_id: str = Query(...),
    file_token: Optional[str] = Query(default=None),
    service: ConverterService = Depends(get_converter_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(file_token, f"converter/jobs/{job_id}/download/{file_id}", get_settings().jwt_secret_key)
    output = service.output_for_download(job_id, file_id, current_user)
    return FileResponse(
        service.download_path(job_id, file_id, current_user),
        media_type=output.mime_type,
        filename=output.file_name,
    )
