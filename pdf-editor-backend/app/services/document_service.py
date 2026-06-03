from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.core.file_validation import validate_pdf_upload
from app.core.storage import LocalStorage
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.page import Page
from app.models.user import User
from app.pdf_engine.analyzer import PdfAnalyzer
from app.pdf_engine.renderer import PdfRenderer
from app.repositories.audit_repository import AuditRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.page_repository import PageRepository
from app.repositories.processing_job_repository import ProcessingJobRepository
from app.services.job_service import JobService
from app.utils.serializers import document_to_dict


class DocumentService:
    def __init__(self, storage: LocalStorage, settings: Settings, db: Session) -> None:
        self.storage = storage
        self.settings = settings
        self.db = db
        self.documents = DocumentRepository(db)
        self.pages = PageRepository(db)
        self.audit_logs = AuditRepository(db)
        self.jobs = ProcessingJobRepository(db)
        self.job_service = JobService(db)

    async def upload_document(self, file: UploadFile, user: User) -> Dict:
        data = await validate_pdf_upload(file, self.settings.max_file_size_bytes)
        document_id = str(uuid4())
        document = self.documents.create(
            Document(
                id=document_id,
                user_id=user.id,
                file_name=file.filename or "document.pdf",
                file_size=len(data),
                mime_type=file.content_type or "application/pdf",
                original_file_key=f"documents/{document_id}/original/original.pdf",
                working_file_key=f"documents/{document_id}/working.pdf",
                status="uploaded",
                page_count=0,
                is_encrypted=False,
                is_scanned=False,
                analysis_status="pending",
                analysis_error=None,
                expires_at=self._expires_at(),
            )
        )
        self.storage.save_original(document_id, data)
        job = self.job_service.create_job(user, "analysis", document_id, {"file_name": document.file_name})
        if not self.settings.run_jobs_inline:
            if self.settings.enqueue_jobs:
                from app.jobs.analysis_jobs import run_analysis_job

                run_analysis_job.delay(job.id, user.id)
            return {**document_to_dict(document), "analysis_job_id": job.id}

        return self.run_analysis_job(job.id, user)

    def run_analysis_job(self, job_id: str, user: User) -> Dict:
        job = self.jobs.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The analysis job could not be found.")
        if not job.document_id:
            raise NotFoundError("The analysis job is not attached to a document.")

        document = self._document_for_user(job.document_id, user)
        original_path = self.storage.original_path(document.id)
        job = self.job_service.mark_running(job, 0.08)
        self.documents.update(document, status="analyzing", analysis_status="running", updated_at=self._now())

        try:
            analysis = PdfAnalyzer(self.settings.max_page_count).analyze(document.id, original_path)
            job = self.job_service.mark_progress(job, 0.45, {"stage": "analysis_complete"})
            page_models = []
            for page in analysis["pages"]:
                page_number = page["page_number"]
                self.storage.save_page_structure(document.id, page_number, page)
                page_models.append(
                    Page(
                        id=str(uuid4()),
                        document_id=document.id,
                        page_number=page_number,
                        width=page["width"],
                        height=page["height"],
                        rotation=page["rotation"],
                        thumbnail_key=f"documents/{document.id}/thumbnails/page-{page_number}.png",
                        render_key=f"documents/{document.id}/pages/page-{page_number}.png",
                        structure_json=page,
                    )
                )
            self.pages.replace_document_pages(document.id, page_models)
            job = self.job_service.mark_progress(job, 0.7, {"stage": "structure_saved"})
            PdfRenderer(self.settings.render_scale, self.settings.thumbnail_width).render_document(
                original_path, self.storage, document.id
            )
            self.storage.sync_generated_document_assets(document.id)
            job = self.job_service.mark_progress(job, 0.9, {"stage": "renders_ready"})
            document = self.documents.update(
                document,
                status="ready",
                page_count=analysis["page_count"],
                is_encrypted=analysis["is_encrypted"],
                is_scanned=analysis["is_scanned"],
                analysis_status="ready",
                updated_at=self._now(),
            )
            self.storage.save_metadata(document.id, document_to_dict(document))
            job = self.job_service.mark_completed(
                job,
                {
                    "stage": "ready",
                    "document_id": document.id,
                    "page_count": document.page_count,
                    "is_scanned": document.is_scanned,
                },
            )
            self._audit(user, document.id, "document.uploaded", {"file_name": document.file_name, "job_id": job.id})
            return {**document_to_dict(document), "analysis_job_id": job.id}
        except AppError as exc:
            self.documents.update(
                document,
                status="failed",
                analysis_status="failed",
                analysis_error=exc.message,
                updated_at=self._now(),
            )
            self.job_service.mark_failed(job, exc.message)
            raise

    def list_documents(self, user: User) -> List[Dict]:
        return [document_to_dict(document) for document in self.documents.list_for_user(user.id)]

    def get_document(self, document_id: str, user: User) -> Dict:
        return document_to_dict(self._document_for_user(document_id, user))

    def get_status(self, document_id: str, user: User) -> Dict:
        metadata = self.get_document(document_id, user)
        latest_job = self.jobs.latest_for_document(document_id, "analysis")
        latest_ocr_job = self.jobs.latest_for_document(document_id, "ocr")
        ocr_summary = self._ocr_summary(document_id, latest_ocr_job)
        return {
            "id": metadata["id"],
            "status": metadata["status"],
            "analysis_status": metadata["analysis_status"],
            "analysis_error": metadata.get("analysis_error"),
            "page_count": metadata["page_count"],
            "analysis_job_id": latest_job.id if latest_job else None,
            "analysis_progress": latest_job.progress if latest_job else None,
            "ocr_status": ocr_summary["status"],
            "ocr_job_id": latest_ocr_job.id if latest_ocr_job else None,
            "ocr_progress": latest_ocr_job.progress if latest_ocr_job else None,
            "ocr_error": latest_ocr_job.error_message if latest_ocr_job else None,
            "ocr_confidence": ocr_summary["confidence"],
        }

    def delete_document(self, document_id: str, user: User) -> Dict[str, str]:
        document = self._document_for_user(document_id, user)
        self.documents.mark_deleted(document)
        self.storage.delete_document(document_id)
        self._audit(user, document_id, "document.deleted", {})
        return {"id": document_id, "status": "deleted"}

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _expires_at(self) -> datetime:
        return datetime.now(timezone.utc) + timedelta(hours=self.settings.auto_delete_hours)

    def _document_for_user(self, document_id: str, user: User) -> Document:
        document = self.documents.get_for_user(document_id, user.id)
        if not document:
            raise NotFoundError("The requested document could not be found.")
        return document

    def _ocr_summary(self, document_id: str, latest_ocr_job) -> Dict:
        if latest_ocr_job and latest_ocr_job.status in {"pending", "running", "failed"}:
            return {
                "status": latest_ocr_job.status,
                "confidence": (latest_ocr_job.result_json or {}).get("confidence"),
            }

        pages = self.pages.list_for_document(document_id)
        ocr_pages = [page.structure_json.get("ocr", {}) for page in pages if page.structure_json.get("ocr")]
        ready_pages = [ocr for ocr in ocr_pages if ocr.get("status") == "ready"]
        if ready_pages:
            weighted_total = sum(float(ocr.get("confidence") or 0) * int(ocr.get("word_count") or 0) for ocr in ready_pages)
            words = sum(int(ocr.get("word_count") or 0) for ocr in ready_pages)
            return {
                "status": "ready",
                "confidence": round(weighted_total / words, 3) if words else 0,
            }

        if latest_ocr_job and latest_ocr_job.status == "completed":
            return {
                "status": "ready",
                "confidence": (latest_ocr_job.result_json or {}).get("confidence", 0),
            }

        return {"status": "not_started", "confidence": None}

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
