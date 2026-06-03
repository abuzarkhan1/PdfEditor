from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.storage import LocalStorage
from app.models.converter import FileDeletionLog
from app.models.document import Document
from app.repositories.converter_repository import ConverterRepository


class CleanupService:
    def __init__(self, storage: LocalStorage, db: Session) -> None:
        self.storage = storage
        self.db = db
        self.converter = ConverterRepository(db)

    def cleanup_expired_documents(self) -> int:
        now = datetime.now(timezone.utc)
        expired = (
            self.db.query(Document)
            .filter(Document.expires_at <= now, Document.status != "deleted")
            .all()
        )
        count = 0
        for document in expired:
            document.status = "deleted"
            count += 1
            try:
                self.storage.delete_document(document.id)
            except Exception:
                pass
        self.db.commit()
        return count

    def cleanup_expired_converter_files(self) -> int:
        now = datetime.now(timezone.utc)
        count = 0

        for preview in self.converter.expired_previews(now):
            preview.deleted_at = now
            self.db.add(preview)
            self._log("conversion_preview", preview.id, preview.user_id, None, "deleted", None, now)
            count += 1

        for output in self.converter.expired_outputs(now):
            try:
                path = self.storage.path_for_key(output.storage_key)
                if path.exists():
                    path.unlink()
                self._log("converted_file", output.id, None, output.storage_key, "deleted", None, now)
            except Exception as exc:
                self._log("converted_file", output.id, None, output.storage_key, "delete_failed", str(exc), now)
            output.deleted_at = now
            self.db.add(output)
            count += 1

        for upload in self.converter.expired_uploads(now):
            try:
                self.storage.delete_converter_upload(upload.id)
                self._log("converter_upload", upload.id, upload.user_id, upload.storage_key, "deleted", None, now)
            except Exception as exc:
                self._log("converter_upload", upload.id, upload.user_id, upload.storage_key, "delete_failed", str(exc), now)
            upload.deleted_at = now
            self.db.add(upload)
            count += 1

        for job in self.converter.expired_jobs(now):
            try:
                self.storage.delete_converter_job(job.id)
                self._log("conversion_job", job.id, job.user_id, self._job_storage_key(job.id), "deleted", None, now)
            except Exception as exc:
                self._log("conversion_job", job.id, job.user_id, self._job_storage_key(job.id), "delete_failed", str(exc), now)
            job.deleted_at = now
            self.db.add(job)
            count += 1

        for batch in self.converter.expired_batches(now):
            try:
                self.storage.delete_converter_job(batch.id)
                self._log("conversion_batch", batch.id, batch.user_id, self._job_storage_key(batch.id), "deleted", None, now)
            except Exception as exc:
                self._log("conversion_batch", batch.id, batch.user_id, self._job_storage_key(batch.id), "delete_failed", str(exc), now)
            batch.deleted_at = now
            self.db.add(batch)
            count += 1

        self.db.commit()
        return count

    def cleanup_all_expired(self) -> dict[str, int]:
        documents = self.cleanup_expired_documents()
        converter_files = self.cleanup_expired_converter_files()
        return {"documents": documents, "converter_files": converter_files, "deleted_count": documents + converter_files}

    def _log(
        self,
        resource_type: str,
        resource_id: str,
        user_id: str | None,
        storage_key: str | None,
        status: str,
        error_message: str | None,
        deleted_at: datetime,
    ) -> None:
        self.db.add(
            FileDeletionLog(
                id=str(uuid4()),
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                storage_key=storage_key,
                status=status,
                error_message=error_message[:1000] if error_message else None,
                deleted_at=deleted_at,
            )
        )

    @staticmethod
    def _job_storage_key(job_id: str) -> str:
        return (Path("converter") / "jobs" / job_id).as_posix()
