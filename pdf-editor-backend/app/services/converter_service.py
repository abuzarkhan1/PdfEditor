from __future__ import annotations

import base64
import csv
import hashlib
import mimetypes
import re
import zipfile
from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO
from pathlib import Path
from typing import Dict, List
from uuid import uuid4

import fitz
from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.converters.document_engine import DocumentConversionEngine
from app.converters.image_engine import ImageConversionEngine, sha256_file
from app.converters.registry import formats_payload, is_supported_conversion, is_supported_source, normalize_format, engine_plan
from app.core.exceptions import AppError, FileValidationError, NotFoundError
from app.core.security import create_file_token
from app.core.storage import LocalStorage
from app.models.audit_log import AuditLog
from app.models.converter import ConvertedFile, ConversionBatch, ConversionJob, ConversionPreview, ConverterUpload
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.converter_repository import ConverterRepository
from app.services.converter_limits import ConverterLimitService
from app.services.malware_scanner import MalwareScanner
from app.utils.serializers import conversion_batch_to_dict, conversion_job_to_dict, converter_upload_to_dict


TEXT_UPLOAD_FORMATS = {"txt", "csv", "md"}


def _looks_like_utf8_text(data: bytes) -> bool:
    if b"\x00" in data[:4096]:
        return False
    try:
        data[:65536].decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    return True


ALLOWED_SIGNATURES = {
    "pdf": lambda data: data.startswith(b"%PDF-"),
    "png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "jpg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "webp": lambda data: data.startswith(b"RIFF") and data[8:12] == b"WEBP",
    "tiff": lambda data: data.startswith((b"II*\x00", b"MM\x00*")),
    "bmp": lambda data: data.startswith(b"BM"),
    "txt": _looks_like_utf8_text,
    "csv": _looks_like_utf8_text,
    "md": _looks_like_utf8_text,
}


class ConverterService:
    def __init__(self, storage: LocalStorage, settings: Settings, db: Session) -> None:
        self.storage = storage
        self.settings = settings
        self.db = db
        self.converter = ConverterRepository(db)
        self.audit_logs = AuditRepository(db)
        self.image_engine = ImageConversionEngine()
        self.document_engine = DocumentConversionEngine()
        self.limits = ConverterLimitService(db, settings)
        self.malware_scanner = MalwareScanner(settings)

    def supported_formats(self) -> Dict:
        return {"formats": formats_payload(), "limits": self.limits.limits_payload()}

    async def upload_files(self, files: List[UploadFile], user: User) -> Dict:
        if not files:
            raise FileValidationError("EMPTY_FILE", "Choose at least one file to convert.")
        limits = self.limits.limits_for_user(user)
        if len(files) > limits.max_batch_files:
            raise FileValidationError("BATCH_LIMIT_EXCEEDED", "This batch has too many files for your current plan.")
        self.limits.enforce_upload(user, len(files), 0)

        uploads = []
        for file in files:
            uploads.append(await self._upload_one(file, user))
        self.limits.record_usage(user, "converter_upload", len(uploads), {"upload_ids": [upload.id for upload in uploads]})
        return {"uploads": [converter_upload_to_dict(upload) for upload in uploads]}

    def create_job(self, payload, user: User) -> Dict:
        upload_ids = list(dict.fromkeys(payload.upload_ids))
        target_format = normalize_format(payload.target_format)
        uploads = [self._upload_for_user(upload_id, user) for upload_id in upload_ids]
        limits = self.limits.limits_for_user(user)
        if len(uploads) > limits.max_batch_files:
            raise FileValidationError("BATCH_LIMIT_EXCEEDED", "This batch has too many files for your current plan.")
        self.limits.enforce_conversion(user, len(uploads))
        self._enforce_ocr_limits_if_needed(uploads, target_format, user)
        self.limits.record_usage(
            user,
            "converter_conversion",
            len(uploads),
            {"upload_ids": upload_ids, "target_format": target_format},
        )
        if len(uploads) > 1:
            return {"batch": self._create_conversion_batch(uploads, target_format, payload.settings, user)}
        return self._create_conversion_job(uploads[0], target_format, payload.settings, user)

    def retry_job(self, job_id: str, payload, user: User) -> Dict:
        original = self._job_for_user(job_id, user)
        if original.status in {"pending", "queued", "running"}:
            raise AppError("JOB_NOT_RETRYABLE", "This conversion is still active and cannot be retried yet.", "conversion_error", 400)

        upload = self._upload_for_user(original.source_upload_id, user)
        settings = dict(original.settings_json or {})
        if payload and payload.settings is not None:
            settings.update(payload.settings)
        result = self._create_conversion_job(upload, original.target_format, settings, user, retry_of_job_id=original.id)
        self._audit(user, "converter.job.retry_created", {"job_id": result["job"]["id"], "retry_of_job_id": original.id})
        return result

    def cancel_job(self, job_id: str, user: User) -> Dict:
        job = self._job_for_user(job_id, user)
        if job.status not in {"pending", "queued", "running"}:
            raise AppError("JOB_NOT_CANCELABLE", "This conversion job cannot be canceled right now.", "conversion_error", 400)

        job = self.converter.update_job(
            job,
            status="canceled",
            stage="canceled",
            progress=1,
            error_code=None,
            error_message=None,
            updated_at=self._now(),
            finished_at=self._now(),
        )
        self._audit(user, "converter.job.canceled", {"job_id": job.id})
        return self._job_read(job, user)

    def _create_conversion_job(
        self,
        upload: ConverterUpload,
        target_format: str,
        settings: Dict,
        user: User,
        retry_of_job_id: str | None = None,
    ) -> Dict:
        job = self._create_conversion_job_record(upload, target_format, settings, user, retry_of_job_id=retry_of_job_id)
        if not self.settings.run_jobs_inline:
            if self.settings.enqueue_jobs:
                from app.jobs.converter_jobs import run_conversion_job

                run_conversion_job.delay(job.id, user.id)
            return {"job": self._job_read(job, user)}

        return {"job": self.run_conversion_job(job.id, user)}

    def _create_conversion_job_record(
        self,
        upload: ConverterUpload,
        target_format: str,
        settings: Dict,
        user: User,
        retry_of_job_id: str | None = None,
        batch_id: str | None = None,
    ) -> ConversionJob:
        if not is_supported_conversion(upload.detected_format, target_format):
            raise AppError(
                "UNSUPPORTED_CONVERSION",
                f"{upload.detected_format.upper()} to {target_format.upper()} is not supported yet.",
                "conversion_error",
                400,
            )

        now = self._now()
        plan = engine_plan(upload.detected_format, target_format)
        job = self.converter.create_job(
            ConversionJob(
                id=str(uuid4()),
                user_id=user.id,
                status="pending",
                stage="validating",
                batch_id=batch_id,
                source_upload_id=upload.id,
                source_format=upload.detected_format,
                target_format=target_format,
                settings_json=self._normalize_settings(settings),
                engine_plan_json=plan,
                progress=0,
                quality_warnings_json=[],
                error_code=None,
                error_message=None,
                retry_of_job_id=retry_of_job_id,
                created_at=now,
                updated_at=now,
                expires_at=self._expires_at(),
            )
        )
        self._audit(
            user,
            "converter.job.created",
            {"job_id": job.id, "upload_id": upload.id, "target_format": target_format, "retry_of_job_id": retry_of_job_id},
        )
        return job

    def _create_conversion_batch(self, uploads: List[ConverterUpload], target_format: str, settings: Dict, user: User) -> Dict:
        unsupported = [upload.safe_name for upload in uploads if not is_supported_conversion(upload.detected_format, target_format)]
        if unsupported:
            raise AppError(
                "UNSUPPORTED_CONVERSION",
                f"Some files cannot be converted to {target_format.upper()}: {', '.join(unsupported[:3])}",
                "conversion_error",
                400,
            )

        now = self._now()
        batch = self.converter.create_batch(
            ConversionBatch(
                id=str(uuid4()),
                user_id=user.id,
                status="pending",
                target_format=target_format,
                settings_json=self._normalize_settings(settings),
                progress=0,
                job_count=len(uploads),
                completed_count=0,
                failed_count=0,
                summary_json={"jobs": []},
                created_at=now,
                updated_at=now,
                expires_at=self._expires_at(),
            )
        )

        for upload in uploads:
            self._create_conversion_job_record(upload, target_format, settings, user, batch_id=batch.id)

        self._audit(user, "converter.batch.created", {"batch_id": batch.id, "uploads": len(uploads), "target_format": target_format})

        if not self.settings.run_jobs_inline:
            if self.settings.enqueue_jobs:
                from app.jobs.converter_jobs import run_conversion_batch

                run_conversion_batch.delay(batch.id, user.id)
            return self._batch_read(self._batch_for_user(batch.id, user), user)

        return self.run_conversion_batch(batch.id, user)

    def run_conversion_job(self, job_id: str, user: User) -> Dict:
        job = self._job_for_user(job_id, user)
        if job.status == "completed":
            return self._job_read(job, user)
        if job.status not in {"pending", "failed"}:
            raise AppError("JOB_NOT_RUNNABLE", "This conversion job cannot be run right now.", "conversion_error", 400)

        upload = self._upload_for_user(job.source_upload_id, user)
        source_path = self.storage.path_for_key(upload.storage_key)
        job = self.converter.update_job(job, status="running", stage="converting", progress=0.1, started_at=self._now(), updated_at=self._now())

        try:
            output_dir = self.storage.converter_output_path(job.id, ".keep").parent
            outputs = self._engine_for_job(job).convert(
                source_path,
                output_dir,
                Path(upload.safe_name).stem,
                upload.detected_format,
                job.target_format,
                job.settings_json or {},
            )
        except AppError as exc:
            failed_job = self.converter.update_job(
                job,
                status="failed",
                stage="failed",
                progress=1,
                error_code=exc.code,
                error_message=exc.message,
                updated_at=self._now(),
                finished_at=self._now(),
            )
            if failed_job.batch_id:
                self._refresh_batch_by_id(failed_job.batch_id, user)
            raise
        except Exception as exc:
            failed_job = self.converter.update_job(
                job,
                status="failed",
                stage="failed",
                progress=1,
                error_code="CONVERSION_FAILED",
                error_message="The conversion failed. Try another quality setting or output format.",
                updated_at=self._now(),
                finished_at=self._now(),
            )
            if failed_job.batch_id:
                self._refresh_batch_by_id(failed_job.batch_id, user)
            raise AppError(
                "CONVERSION_FAILED",
                "The conversion failed. Try another quality setting or output format.",
                "conversion_error",
                500,
            ) from exc

        warnings = list(job.quality_warnings_json or [])
        for output in outputs:
            warnings.extend(output.warnings)
            self.storage.sync_converter_file(output.path, output.mime_type)
            self.converter.add_output(
                ConvertedFile(
                    id=str(uuid4()),
                    job_id=job.id,
                    storage_key=self.storage.storage_key(output.path),
                    file_name=output.file_name,
                    mime_type=output.mime_type,
                    extension=output.extension,
                    size_bytes=output.path.stat().st_size,
                    checksum=sha256_file(output.path),
                    download_count=0,
                    created_at=self._now(),
                    expires_at=job.expires_at,
                )
            )

        job = self.converter.update_job(
            job,
            status="completed",
            stage="completed",
            progress=1,
            quality_warnings_json=warnings,
            updated_at=self._now(),
            finished_at=self._now(),
        )
        self._audit(user, "converter.job.completed", {"job_id": job.id, "outputs": len(outputs)})
        if job.batch_id:
            self._refresh_batch_by_id(job.batch_id, user)
        return self._job_read(self._job_for_user(job.id, user), user)

    def get_job(self, job_id: str, user: User) -> Dict:
        return self._job_read(self._job_for_user(job_id, user), user)

    def get_batch(self, batch_id: str, user: User) -> Dict:
        return self._batch_read(self._batch_for_user(batch_id, user), user)

    def run_conversion_batch(self, batch_id: str, user: User) -> Dict:
        batch = self._batch_for_user(batch_id, user)
        if batch.status == "completed":
            return self._batch_read(batch, user)
        if batch.status not in {"pending", "failed"}:
            raise AppError("JOB_NOT_RUNNABLE", "This conversion batch cannot be run right now.", "conversion_error", 400)

        self.converter.update_batch(batch, status="running", updated_at=self._now())
        for job in self._batch_for_user(batch_id, user).jobs:
            if job.status in {"pending", "failed"}:
                try:
                    self.run_conversion_job(job.id, user)
                except AppError:
                    continue
        batch = self._refresh_batch_by_id(batch_id, user)
        self._audit(user, "converter.batch.completed", {"batch_id": batch.id, "status": batch.status})
        return self._batch_read(batch, user)

    def cancel_batch(self, batch_id: str, user: User) -> Dict:
        batch = self._batch_for_user(batch_id, user)
        if batch.status not in {"pending", "running", "failed"}:
            raise AppError("JOB_NOT_CANCELABLE", "This conversion batch cannot be canceled right now.", "conversion_error", 400)

        for job in batch.jobs:
            if job.status in {"pending", "queued", "running"}:
                self.converter.update_job(
                    job,
                    status="canceled",
                    stage="canceled",
                    progress=1,
                    error_code=None,
                    error_message=None,
                    updated_at=self._now(),
                    finished_at=self._now(),
                )
        batch = self._refresh_batch_by_id(batch_id, user)
        self._audit(user, "converter.batch.canceled", {"batch_id": batch.id})
        return self._batch_read(batch, user)

    def history(self, user: User, limit: int = 50) -> Dict:
        jobs = self.converter.list_jobs_for_user(user.id, min(max(limit, 1), 100))
        return {"jobs": [self._job_read(job, user) for job in jobs]}

    def download_path(self, job_id: str, file_id: str, user: User) -> Path:
        job = self._job_for_user(job_id, user)
        if job.status != "completed":
            raise NotFoundError("The converted file is not ready yet.")
        output = self.converter.get_output_for_job(job_id, file_id)
        if not output:
            raise NotFoundError("The converted file could not be found.")
        path = self.storage.path_for_key(output.storage_key)
        self.converter.increment_download_count(output)
        self.limits.record_usage(user, "converter_download", 1, {"job_id": job.id, "file_id": output.id})
        return path

    def output_for_download(self, job_id: str, file_id: str, user: User):
        self._job_for_user(job_id, user)
        output = self.converter.get_output_for_job(job_id, file_id)
        if not output:
            raise NotFoundError("The converted file could not be found.")
        return output

    def zip_download(self, job_id: str, user: User) -> Dict:
        job = self._job_for_user(job_id, user)
        if job.status != "completed":
            raise NotFoundError("The converted files are not ready yet.")
        outputs = [output for output in sorted(job.outputs, key=lambda item: item.created_at) if output.deleted_at is None]
        if not outputs:
            raise NotFoundError("The converted files could not be found.")

        zip_name = f"{Path(job.source_upload.safe_name).stem}-{job.target_format}-outputs.zip"
        zip_path = self.storage.converter_output_path(job.id, zip_name)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            used_names = set()
            for output in outputs:
                source_path = self.storage.path_for_key(output.storage_key)
                archive_name = self._unique_archive_name(output.file_name, used_names)
                archive.write(source_path, archive_name)
                self.converter.increment_download_count(output)
        self.storage.sync_converter_file(zip_path, "application/zip")
        self.limits.record_usage(user, "converter_download", 1, {"job_id": job.id, "archive": True})
        self._audit(user, "converter.job.zip_downloaded", {"job_id": job.id, "outputs": len(outputs)})
        return {"path": zip_path, "file_name": zip_name}

    def batch_zip_download(self, batch_id: str, user: User) -> Dict:
        batch = self._batch_for_user(batch_id, user)
        jobs = sorted(batch.jobs, key=lambda item: item.created_at)
        outputs = [
            (job, output)
            for job in jobs
            if job.status == "completed"
            for output in sorted(job.outputs, key=lambda item: item.created_at)
            if output.deleted_at is None
        ]
        if not outputs:
            raise NotFoundError("The converted files could not be found.")

        zip_name = f"batch-{batch.id[:8]}-{batch.target_format}-outputs.zip"
        zip_path = self.storage.converter_output_path(batch.id, zip_name)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            used_names = set()
            for _, output in outputs:
                source_path = self.storage.path_for_key(output.storage_key)
                archive_name = self._unique_archive_name(output.file_name, used_names)
                archive.write(source_path, archive_name)
                self.converter.increment_download_count(output)
        self.storage.sync_converter_file(zip_path, "application/zip")
        self.limits.record_usage(user, "converter_download", 1, {"batch_id": batch.id, "archive": True})
        self._audit(user, "converter.batch.zip_downloaded", {"batch_id": batch.id, "outputs": len(outputs)})
        return {"path": zip_path, "file_name": zip_name}

    def preview_upload(self, upload_id: str, user: User) -> Dict:
        upload = self._upload_for_user(upload_id, user)
        cached = self.converter.get_preview_for_upload(upload.id, user.id)
        if cached and not self._expired(cached.expires_at):
            return self._preview_to_dict(cached)
        if cached:
            cached.deleted_at = self._now()
            self.db.add(cached)
            self.db.commit()

        path = self.storage.path_for_key(upload.storage_key)
        if upload.detected_format == "pdf":
            preview = self._pdf_preview(upload, path)
        elif upload.detected_format in {"txt", "md"}:
            preview = self._text_preview(upload, path)
        elif upload.detected_format == "csv":
            preview = self._csv_preview(upload, path)
        else:
            preview = self._image_preview(upload, path)
        self.converter.create_preview(
            ConversionPreview(
                id=str(uuid4()),
                upload_id=upload.id,
                user_id=user.id,
                preview_type=preview["preview_type"],
                title=preview["title"],
                mime_type=preview["mime_type"],
                payload_json={key: value for key, value in preview.items() if key not in {"upload_id", "preview_type", "title", "mime_type", "truncated"}},
                truncated=bool(preview.get("truncated", False)),
                created_at=self._now(),
                expires_at=upload.expires_at,
            )
        )
        return preview

    def delete_upload(self, upload_id: str, user: User) -> Dict[str, bool]:
        upload = self._upload_for_user(upload_id, user)
        self.converter.mark_upload_deleted(upload, self._now())
        self.converter.delete_preview_for_upload(upload.id, user.id, self._now())
        self.storage.delete_converter_upload(upload.id)
        self._audit(user, "converter.upload.deleted", {"upload_id": upload.id})
        return {"deleted": True}

    async def _upload_one(self, file: UploadFile, user: User) -> ConverterUpload:
        data = await file.read()
        if not data:
            raise FileValidationError("EMPTY_FILE", "This file appears to be empty.")
        original_name = file.filename or "source"
        self.malware_scanner.scan(data, original_name)
        if len(data) > self.limits.limits_for_user(user).max_file_size_bytes:
            raise FileValidationError("FILE_TOO_LARGE", "This file is larger than your current plan allows.")

        extension = normalize_format(Path(original_name).suffix)
        if not extension:
            extension = self._extension_from_content_type(file.content_type or "")
        if not is_supported_source(extension):
            raise FileValidationError("UNSUPPORTED_FILE_TYPE", "This file type is not supported for conversion yet.")
        if not ALLOWED_SIGNATURES.get(extension, lambda _: False)(data):
            raise FileValidationError("UNSUPPORTED_FILE_TYPE", "This file type is not supported for conversion yet.")

        metadata = self._inspect_upload(data, extension)
        safe_name = self._safe_file_name(original_name, extension)
        upload_id = str(uuid4())
        stored_path = self.storage.save_converter_upload(upload_id, safe_name, data)
        self.storage.sync_converter_file(stored_path, file.content_type)

        upload = self.converter.create_upload(
            ConverterUpload(
                id=upload_id,
                user_id=user.id,
                original_name=original_name,
                safe_name=safe_name,
                storage_key=self.storage.storage_key(stored_path),
                mime_type=file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
                extension=extension,
                detected_format=extension,
                size_bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
                page_count=metadata.get("page_count"),
                image_width=metadata.get("image_width"),
                image_height=metadata.get("image_height"),
                is_encrypted=bool(metadata.get("is_encrypted", False)),
                metadata_json=metadata,
                created_at=self._now(),
                expires_at=self._expires_at(),
            )
        )
        self._audit(user, "converter.upload.created", {"upload_id": upload.id, "format": upload.detected_format})
        return upload

    def _inspect_upload(self, data: bytes, extension: str) -> Dict:
        warnings: List[str] = []
        if extension == "pdf":
            try:
                document = fitz.open(stream=data, filetype="pdf")
            except Exception as exc:
                raise FileValidationError("CORRUPTED_FILE", "We could not read this file. It may be damaged.") from exc
            try:
                if document.page_count > self.settings.converter_max_pdf_pages:
                    raise FileValidationError("FILE_TOO_LARGE", "This PDF has more pages than your current plan allows.")
                return {
                    "page_count": document.page_count,
                    "is_encrypted": document.is_encrypted,
                    "warnings": warnings,
                }
            finally:
                document.close()

        if extension in TEXT_UPLOAD_FORMATS:
            return self._inspect_text_upload(data, extension, warnings)

        try:
            with Image.open(BytesIO(data)) as image:
                width, height = image.size
                if width * height > self.settings.converter_max_image_pixels:
                    raise FileValidationError("FILE_TOO_LARGE", "This image is too large for conversion.")
                return {
                    "image_width": width,
                    "image_height": height,
                    "mode": image.mode,
                    "frames": getattr(image, "n_frames", 1),
                    "warnings": warnings,
                }
        except UnidentifiedImageError as exc:
            raise FileValidationError("CORRUPTED_FILE", "We could not read this file. It may be damaged.") from exc

    def _inspect_text_upload(self, data: bytes, extension: str, warnings: List[str]) -> Dict:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FileValidationError("UNSUPPORTED_FILE_TYPE", "Only UTF-8 text files are supported right now.") from exc

        metadata: Dict = {
            "line_count": len(text.splitlines()),
            "char_count": len(text),
            "encoding": "utf-8",
            "warnings": warnings,
        }
        if extension == "csv":
            try:
                delimiter = self._detect_csv_delimiter(text)
                rows = list(csv.reader(StringIO(text), delimiter=delimiter))
            except csv.Error as exc:
                raise FileValidationError("CORRUPTED_FILE", "We could not read this CSV file.") from exc
            metadata["row_count"] = len(rows)
            metadata["column_count"] = max((len(row) for row in rows), default=0)
            metadata["delimiter"] = delimiter
        return metadata

    def _image_preview(self, upload: ConverterUpload, path: Path) -> Dict:
        try:
            with Image.open(path) as image:
                image.thumbnail((720, 520), Image.Resampling.LANCZOS)
                preview = image.convert("RGBA") if "A" in image.getbands() else image.convert("RGB")
                buffer = BytesIO()
                preview.save(buffer, "PNG")
        except UnidentifiedImageError as exc:
            raise FileValidationError("CORRUPTED_FILE", "We could not preview this image.") from exc
        return {
            "upload_id": upload.id,
            "preview_type": "image",
            "title": upload.original_name,
            "mime_type": "image/png",
            "data_url": self._data_url("image/png", buffer.getvalue()),
            "truncated": False,
        }

    def _pdf_preview(self, upload: ConverterUpload, path: Path) -> Dict:
        try:
            document = fitz.open(path)
        except Exception as exc:
            raise FileValidationError("CORRUPTED_FILE", "We could not preview this PDF.") from exc

        if document.is_encrypted:
            document.close()
            raise AppError("PASSWORD_REQUIRED", "This PDF is password-protected. Enter the password to continue.", "conversion_error", 400)

        try:
            if document.page_count == 0:
                raise FileValidationError("CORRUPTED_FILE", "We could not preview this PDF.")
            page = document.load_page(0)
            matrix = fitz.Matrix(1.5, 1.5)
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            data = pixmap.tobytes("png")
        finally:
            document.close()
        return {
            "upload_id": upload.id,
            "preview_type": "image",
            "title": f"{upload.original_name} page 1",
            "mime_type": "image/png",
            "data_url": self._data_url("image/png", data),
            "truncated": bool((upload.page_count or 0) > 1),
        }

    def _text_preview(self, upload: ConverterUpload, path: Path) -> Dict:
        text = path.read_text(encoding="utf-8-sig")
        limit = 5000
        return {
            "upload_id": upload.id,
            "preview_type": "text",
            "title": upload.original_name,
            "mime_type": upload.mime_type,
            "text": text[:limit],
            "truncated": len(text) > limit,
        }

    def _csv_preview(self, upload: ConverterUpload, path: Path) -> Dict:
        text = path.read_text(encoding="utf-8-sig")
        delimiter = str((upload.metadata_json or {}).get("delimiter") or self._detect_csv_delimiter(text))
        rows = []
        for index, row in enumerate(csv.reader(StringIO(text), delimiter=delimiter)):
            if index >= 50:
                break
            rows.append([str(cell)[:320] for cell in row[:30]])
        return {
            "upload_id": upload.id,
            "preview_type": "table",
            "title": upload.original_name,
            "mime_type": upload.mime_type,
            "rows": rows,
            "truncated": len(text.splitlines()) > len(rows) or any(len(row) > 30 for row in rows),
        }

    def _job_for_user(self, job_id: str, user: User) -> ConversionJob:
        job = self.converter.get_job_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The conversion job could not be found.")
        return job

    def _batch_for_user(self, batch_id: str, user: User) -> ConversionBatch:
        batch = self.converter.get_batch_for_user(batch_id, user.id)
        if not batch:
            raise NotFoundError("The conversion batch could not be found.")
        return batch

    def _upload_for_user(self, upload_id: str, user: User) -> ConverterUpload:
        upload = self.converter.get_upload_for_user(upload_id, user.id)
        if not upload:
            raise NotFoundError("The uploaded file could not be found.")
        if self._expired(upload.expires_at):
            raise AppError("FILE_EXPIRED", "The source file has expired. Upload it again to continue.", "conversion_error", 410)
        return upload

    def _job_read(self, job: ConversionJob, user: User) -> Dict:
        urls = {}
        if job.status == "completed":
            for output in job.outputs:
                resource = f"converter/jobs/{job.id}/download/{output.id}"
                token = create_file_token(user.id, resource, get_settings().jwt_secret_key, get_settings().signed_url_expire_seconds)
                urls[output.id] = f"/api/converter/jobs/{job.id}/download?file_id={output.id}&file_token={token}"
        return conversion_job_to_dict(job, urls)

    def _batch_read(self, batch: ConversionBatch, user: User) -> Dict:
        jobs = [self._job_read(job, user) for job in sorted(batch.jobs, key=lambda item: item.created_at)]
        zip_download_url = None
        if any(job["outputs"] for job in jobs):
            resource = f"converter/batches/{batch.id}/download.zip"
            token = create_file_token(user.id, resource, get_settings().jwt_secret_key, get_settings().signed_url_expire_seconds)
            zip_download_url = f"/api/converter/batches/{batch.id}/download.zip?file_token={token}"
        return conversion_batch_to_dict(batch, jobs, zip_download_url)

    def _refresh_batch_by_id(self, batch_id: str, user: User) -> ConversionBatch:
        return self._refresh_batch(self._batch_for_user(batch_id, user))

    def _refresh_batch(self, batch: ConversionBatch) -> ConversionBatch:
        jobs = list(batch.jobs)
        job_count = len(jobs)
        completed_count = sum(1 for job in jobs if job.status == "completed")
        failed_count = sum(1 for job in jobs if job.status == "failed")
        canceled_count = sum(1 for job in jobs if job.status == "canceled")
        terminal_count = completed_count + failed_count + canceled_count
        progress = sum(float(job.progress or 0) for job in jobs) / job_count if job_count else 0

        if terminal_count == job_count:
            if completed_count:
                status = "completed"
            elif canceled_count == job_count:
                status = "canceled"
            else:
                status = "failed"
            finished_at = self._now()
            progress = 1
        elif any(job.status == "running" for job in jobs):
            status = "running"
            finished_at = None
        else:
            status = "pending"
            finished_at = None

        summary = {
            "jobs": [
                {
                    "id": job.id,
                    "source_upload_id": job.source_upload_id,
                    "source_format": job.source_format,
                    "target_format": job.target_format,
                    "status": job.status,
                    "error_code": job.error_code,
                    "error_message": job.error_message,
                }
                for job in sorted(jobs, key=lambda item: item.created_at)
            ],
            "canceled_count": canceled_count,
        }
        return self.converter.update_batch(
            batch,
            status=status,
            progress=progress,
            job_count=job_count,
            completed_count=completed_count,
            failed_count=failed_count,
            summary_json=summary,
            updated_at=self._now(),
            finished_at=finished_at,
        )

    def _normalize_settings(self, settings: Dict) -> Dict:
        normalized = dict(settings or {})
        if "dpi" not in normalized:
            normalized["dpi"] = self.settings.converter_default_dpi
        normalized["dpi"] = min(max(int(normalized.get("dpi") or self.settings.converter_default_dpi), 72), 600)
        if "quality" in normalized:
            normalized["quality"] = min(max(int(normalized.get("quality") or 90), 1), 100)
        if "margin" in normalized:
            normalized["margin"] = min(max(float(normalized.get("margin") or 0), 0), 144)
        if "page_range" in normalized:
            normalized["page_range"] = str(normalized["page_range"]).strip()[:120]
        if "password" in normalized:
            normalized["password"] = str(normalized["password"])[:256]
        return normalized

    @staticmethod
    def _safe_file_name(name: str, extension: str) -> str:
        stem = Path(name).stem or "source"
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip(".-") or "source"
        return f"{safe_stem[:80]}.{extension}"

    @staticmethod
    def _extension_from_content_type(content_type: str) -> str:
        content_type = content_type.lower().split(";", 1)[0].strip()
        if content_type == "application/pdf":
            return "pdf"
        if content_type in {"image/jpeg", "image/jpg"}:
            return "jpg"
        if content_type == "image/png":
            return "png"
        if content_type == "image/webp":
            return "webp"
        if content_type == "image/tiff":
            return "tiff"
        if content_type == "image/bmp":
            return "bmp"
        if content_type in {"text/plain", "application/text"}:
            return "txt"
        if content_type in {"text/csv", "application/csv", "application/vnd.ms-excel"}:
            return "csv"
        if content_type in {"text/markdown", "text/x-markdown"}:
            return "md"
        return ""

    def _engine_for_job(self, job: ConversionJob):
        operation = (job.engine_plan_json or {}).get("operation")
        if operation in {"pdf_to_text", "document_to_document", "pdf_utility"}:
            return self.document_engine
        if operation == "ocr":
            from app.converters.ocr_engine import OcrConversionEngine

            return OcrConversionEngine(self.settings)
        return self.image_engine

    def _enforce_ocr_limits_if_needed(self, uploads: List[ConverterUpload], target_format: str, user: User) -> None:
        if target_format not in {"ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"}:
            return
        pages = 0
        for upload in uploads:
            if upload.detected_format == "pdf":
                pages += int(upload.page_count or 1)
            else:
                pages += int((upload.metadata_json or {}).get("frames") or 1)
        self.limits.enforce_ocr_pages(user, pages)
        self.limits.record_usage(user, "converter_ocr_page", pages, {"target_format": target_format})

    @staticmethod
    def _preview_to_dict(preview: ConversionPreview) -> Dict:
        payload = dict(preview.payload_json or {})
        payload.update(
            {
                "upload_id": preview.upload_id,
                "preview_type": preview.preview_type,
                "title": preview.title,
                "mime_type": preview.mime_type,
                "truncated": preview.truncated,
            }
        )
        return payload

    @staticmethod
    def _detect_csv_delimiter(text: str) -> str:
        sample = text[:8192]
        try:
            return csv.Sniffer().sniff(sample, delimiters=[",", ";", "\t", "|"]).delimiter
        except csv.Error:
            return ","

    @staticmethod
    def _data_url(mime_type: str, data: bytes) -> str:
        return f"data:{mime_type};base64,{base64.b64encode(data).decode('ascii')}"

    @staticmethod
    def _unique_archive_name(file_name: str, used_names: set[str]) -> str:
        safe_name = Path(file_name).name or "converted-file"
        if safe_name not in used_names:
            used_names.add(safe_name)
            return safe_name

        stem = Path(safe_name).stem or "converted-file"
        suffix = Path(safe_name).suffix
        counter = 2
        while True:
            candidate = f"{stem}-{counter}{suffix}"
            if candidate not in used_names:
                used_names.add(candidate)
                return candidate
            counter += 1

    @staticmethod
    def _expired(value: datetime) -> bool:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value < datetime.now(timezone.utc)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _expires_at(self) -> datetime:
        return datetime.now(timezone.utc) + timedelta(hours=self.settings.auto_delete_hours)

    def _audit(self, user: User, action: str, metadata: Dict) -> None:
        self.audit_logs.add(
            AuditLog(
                id=str(uuid4()),
                user_id=user.id,
                document_id=None,
                action=action,
                metadata_json=metadata,
            )
        )
