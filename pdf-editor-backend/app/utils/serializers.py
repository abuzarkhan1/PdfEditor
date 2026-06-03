from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from app.models.converter import ConvertedFile, ConversionBatch, ConversionJob, ConverterUpload
from app.models.document import Document
from app.models.edit_operation import EditOperation
from app.models.export_job import ExportJob
from app.models.page import Page
from app.models.processing_job import ProcessingJob


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def document_to_dict(document: Document) -> Dict[str, Any]:
    return {
        "id": document.id,
        "user_id": document.user_id,
        "file_name": document.file_name,
        "file_size": document.file_size,
        "mime_type": document.mime_type,
        "original_file_key": document.original_file_key,
        "working_file_key": document.working_file_key,
        "status": document.status,
        "page_count": document.page_count,
        "is_encrypted": document.is_encrypted,
        "is_scanned": document.is_scanned,
        "analysis_status": document.analysis_status,
        "analysis_error": document.analysis_error,
        "created_at": iso(document.created_at),
        "updated_at": iso(document.updated_at),
        "expires_at": iso(document.expires_at),
    }


def processing_job_to_dict(job: ProcessingJob) -> Dict[str, Any]:
    return {
        "id": job.id,
        "user_id": job.user_id,
        "document_id": job.document_id,
        "job_type": job.job_type,
        "status": job.status,
        "progress": job.progress,
        "error_message": job.error_message,
        "result_json": job.result_json or {},
        "created_at": iso(job.created_at),
        "started_at": iso(job.started_at),
        "updated_at": iso(job.updated_at),
        "completed_at": iso(job.completed_at),
    }


def converter_upload_to_dict(upload: ConverterUpload) -> Dict[str, Any]:
    return {
        "id": upload.id,
        "user_id": upload.user_id,
        "original_name": upload.original_name,
        "safe_name": upload.safe_name,
        "mime_type": upload.mime_type,
        "extension": upload.extension,
        "detected_format": upload.detected_format,
        "size_bytes": upload.size_bytes,
        "page_count": upload.page_count,
        "image_width": upload.image_width,
        "image_height": upload.image_height,
        "is_encrypted": upload.is_encrypted,
        "metadata_json": upload.metadata_json or {},
        "warnings": (upload.metadata_json or {}).get("warnings", []),
        "created_at": iso(upload.created_at),
        "expires_at": iso(upload.expires_at),
    }


def converted_file_to_dict(output: ConvertedFile, download_url: str | None = None) -> Dict[str, Any]:
    return {
        "id": output.id,
        "job_id": output.job_id,
        "file_name": output.file_name,
        "mime_type": output.mime_type,
        "extension": output.extension,
        "size_bytes": output.size_bytes,
        "download_count": output.download_count,
        "download_url": download_url,
        "created_at": iso(output.created_at),
        "expires_at": iso(output.expires_at),
    }


def conversion_job_to_dict(job: ConversionJob, output_download_urls: Dict[str, str] | None = None) -> Dict[str, Any]:
    output_download_urls = output_download_urls or {}
    return {
        "id": job.id,
        "user_id": job.user_id,
        "status": job.status,
        "stage": job.stage,
        "source_upload_id": job.source_upload_id,
        "source_format": job.source_format,
        "target_format": job.target_format,
        "settings_json": job.settings_json or {},
        "engine_plan_json": job.engine_plan_json or {},
        "progress": job.progress,
        "quality_warnings": job.quality_warnings_json or [],
        "error_code": job.error_code,
        "error_message": job.error_message,
        "outputs": [
            converted_file_to_dict(output, output_download_urls.get(output.id))
            for output in sorted(job.outputs, key=lambda item: item.created_at)
            if output.deleted_at is None
        ],
        "created_at": iso(job.created_at),
        "started_at": iso(job.started_at),
        "updated_at": iso(job.updated_at),
        "finished_at": iso(job.finished_at),
        "expires_at": iso(job.expires_at),
    }


def conversion_batch_to_dict(
    batch: ConversionBatch,
    jobs: list[Dict[str, Any]] | None = None,
    zip_download_url: str | None = None,
) -> Dict[str, Any]:
    return {
        "id": batch.id,
        "user_id": batch.user_id,
        "status": batch.status,
        "target_format": batch.target_format,
        "settings_json": batch.settings_json or {},
        "progress": batch.progress,
        "job_count": batch.job_count,
        "completed_count": batch.completed_count,
        "failed_count": batch.failed_count,
        "summary_json": batch.summary_json or {},
        "jobs": jobs or [],
        "zip_download_url": zip_download_url,
        "created_at": iso(batch.created_at),
        "updated_at": iso(batch.updated_at),
        "finished_at": iso(batch.finished_at),
        "expires_at": iso(batch.expires_at),
    }


def page_to_dict(page: Page) -> Dict[str, Any]:
    structure = dict(page.structure_json)
    structure.update(
        {
            "page_number": page.page_number,
            "width": page.width,
            "height": page.height,
            "rotation": page.rotation,
            "render_url": f"/api/documents/{page.document_id}/pages/{page.page_number}/render",
            "thumbnail_url": f"/api/documents/{page.document_id}/pages/{page.page_number}/thumbnail",
        }
    )
    return structure


def operation_to_dict(operation: EditOperation) -> Dict[str, Any]:
    payload = dict(operation.payload_json)
    payload.update(
        {
            "id": operation.id,
            "document_id": operation.document_id,
            "page_number": operation.page_number,
            "operation_type": operation.operation_type,
            "order_index": operation.order_index,
            "status": operation.status,
            "created_at": iso(operation.created_at),
            "updated_at": iso(operation.updated_at),
        }
    )
    return payload


def export_job_to_dict(job: ExportJob) -> Dict[str, Any]:
    download_url = f"/api/export/jobs/{job.id}/download" if job.status == "completed" and job.output_file_key else None
    return {
        "id": job.id,
        "document_id": job.document_id,
        "status": job.status,
        "output_file_key": job.output_file_key,
        "quality_score": job.quality_score,
        "error_message": job.error_message,
        "download_url": download_url,
        "created_at": iso(job.created_at),
        "completed_at": iso(job.completed_at),
    }
