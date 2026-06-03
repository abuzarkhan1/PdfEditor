from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
from uuid import uuid4

from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.core.security import create_file_token
from app.core.storage import LocalStorage
from app.models.audit_log import AuditLog
from app.models.export_job import ExportJob
from app.models.user import User
from app.pdf_engine.exporter import PdfExporter
from app.pdf_engine.quality_checker import QualityChecker
from app.repositories.audit_repository import AuditRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.export_repository import ExportRepository
from app.repositories.operation_repository import OperationRepository
from app.utils.serializers import export_job_to_dict, operation_to_dict


class ExportService:
    def __init__(self, storage: LocalStorage, db: Session) -> None:
        self.storage = storage
        self.documents = DocumentRepository(db)
        self.operations = OperationRepository(db)
        self.exports = ExportRepository(db)
        self.audit_logs = AuditRepository(db)
        self.quality_checker = QualityChecker()
        self.exporter = PdfExporter(storage)
        self.run_inline = get_settings().run_jobs_inline

    def preview_quality(self, document_id: str, user: User) -> Dict:
        self._document_for_user(document_id, user)
        operations = self._operations(document_id)
        return self.quality_checker.preview_document(operations)

    def export_document(self, document_id: str, user: User) -> Dict:
        document = self._document_for_user(document_id, user)
        quality = self.quality_checker.preview_document(self._operations(document_id))
        job_id = str(uuid4())
        now = self._now()
        job = self.exports.create(
            ExportJob(
                id=job_id,
                document_id=document_id,
                user_id=user.id,
                status="pending",
                output_file_key=None,
                quality_score=quality["score"],
                error_message=None,
                created_at=now,
            )
        )

        self.storage.original_path(document_id)

        if not getattr(self, "run_inline", True):
            if get_settings().enqueue_jobs:
                from app.jobs.export_jobs import run_export_job

                run_export_job.delay(job.id, user.id)
            return self._job_read(job, user)

        return self.run_export_job(job.id, user)

    def run_export_job(self, job_id: str, user: User) -> Dict:
        job = self.exports.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The export job could not be found.")
        document = self._document_for_user(job.document_id, user)
        operations = self._operations(document.id)
        self.exports.update(job, status="running")
        self.documents.update(document, status="exporting", updated_at=self._now())

        try:
            output_path = self.storage.export_path(document.id, job.id)
            self.exporter.export(self.storage.original_path(document.id), output_path, operations)
            self.storage.sync_export(document.id, job.id)
        except Exception as exc:
            self.exports.update(job, status="failed", error_message="Export failed.", completed_at=self._now())
            self.documents.update(document, status="editing", updated_at=self._now())
            raise AppError("EXPORT_FAILED", "We could not export this PDF. Please try again.", "export_error", 500) from exc

        job = self.exports.update(
            job,
            status="completed",
            output_file_key=f"documents/{document.id}/exports/export-{job.id}.pdf",
            completed_at=self._now(),
        )

        self.documents.update(document, status="completed", updated_at=self._now())
        self._audit(user, document.id, "document.exported", {"job_id": job.id, "quality_score": job.quality_score})
        return self._job_read(job, user)

    def get_job(self, job_id: str, user: User) -> Dict:
        job = self.exports.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The export job could not be found.")
        return self._job_read(job, user)

    def get_download_path(self, job_id: str, user: User) -> Path:
        job = self.exports.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The export job could not be found.")
        path = self.storage.export_path(job.document_id, job_id)
        if not path.exists():
            raise NotFoundError("The exported PDF could not be found.")
        return path

    def _operations(self, document_id: str) -> List[Dict]:
        return [operation_to_dict(operation) for operation in self.operations.list_for_document(document_id)]

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _document_for_user(self, document_id: str, user: User):
        document = self.documents.get_for_user(document_id, user.id)
        if not document:
            raise NotFoundError("The requested document could not be found.")
        return document

    def _audit(self, user: User, document_id: str, action: str, metadata: Dict) -> None:
        self.audit_logs.add(
            AuditLog(
                id=str(uuid4()),
                user_id=user.id,
                document_id=document_id,
                action=action,
                metadata_json=metadata,
            )
        )

    def _job_read(self, job: ExportJob, user: User) -> Dict:
        data = export_job_to_dict(job)
        if job.status == "completed" and job.output_file_key:
            resource = f"exports/{job.id}/download"
            token = create_file_token(
                user.id,
                resource,
                get_settings().jwt_secret_key,
                get_settings().signed_url_expire_seconds,
            )
            data["download_url"] = f"/api/export/jobs/{job.id}/download?file_token={token}"
        return data
