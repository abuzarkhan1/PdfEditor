from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from fastapi import status
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.core.storage import LocalStorage
from app.models.user import User
from app.pdf_engine.ocr_processor import OcrProcessor
from app.repositories.document_repository import DocumentRepository
from app.repositories.page_repository import PageRepository
from app.repositories.processing_job_repository import ProcessingJobRepository
from app.services.job_service import JobService
from app.utils.serializers import processing_job_to_dict


class OcrService:
    def __init__(self, storage: LocalStorage, settings: Settings, db: Session) -> None:
        self.storage = storage
        self.settings = settings
        self.documents = DocumentRepository(db)
        self.pages = PageRepository(db)
        self.jobs = ProcessingJobRepository(db)
        self.job_service = JobService(db)

    def create_or_run_ocr_job(self, document_id: str, user: User, force: bool = False) -> Dict:
        self._document_for_user(document_id, user)
        processor = OcrProcessor(self.settings)
        if not processor.available():
            raise AppError(
                "OCR_NOT_AVAILABLE",
                "OCR is not available on this server. Install Tesseract and enable OCR to edit scanned PDFs.",
                "analysis_error",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        job = self.job_service.create_job(user, "ocr", document_id, {"force": force})
        if not self.settings.run_jobs_inline:
            if self.settings.enqueue_jobs:
                from app.jobs.ocr_jobs import run_ocr_job

                run_ocr_job.delay(job.id, user.id)
            return processing_job_to_dict(job)

        completed = self.run_ocr_job(job.id, user)
        return completed

    def run_ocr_job(self, job_id: str, user: User) -> Dict:
        job = self.jobs.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The OCR job could not be found.")
        if job.job_type != "ocr" or not job.document_id:
            raise NotFoundError("The OCR job is not attached to a document.")

        processor = OcrProcessor(self.settings)
        if not processor.available():
            message = "OCR is not available on this server."
            self.job_service.mark_failed(job, message)
            raise AppError("OCR_NOT_AVAILABLE", message, "analysis_error", status.HTTP_503_SERVICE_UNAVAILABLE)

        document = self._document_for_user(job.document_id, user)
        pages = self.pages.list_for_document(document.id)
        if not pages:
            raise NotFoundError("No rendered pages were found for OCR.")

        force = bool((job.result_json or {}).get("force"))
        job = self.job_service.mark_running(job, 0.05)
        page_results: List[Dict] = []

        try:
            for index, page in enumerate(pages):
                structure = dict(page.structure_json)
                if not force and structure.get("ocr", {}).get("status") == "ready":
                    page_results.append(self._page_result(structure))
                else:
                    updated = processor.process_page(self.storage.render_path(document.id, page.page_number), structure)
                    self.pages.update(page, structure_json=updated, updated_at=self._now())
                    self.storage.save_page_structure(document.id, page.page_number, updated)
                    page_results.append(self._page_result(updated))

                progress = 0.1 + 0.85 * ((index + 1) / len(pages))
                job = self.job_service.mark_progress(
                    job,
                    round(progress, 3),
                    {
                        "stage": "ocr_running",
                        "pages_completed": index + 1,
                        "page_count": len(pages),
                    },
                )
        except AppError:
            raise
        except Exception as exc:
            self.job_service.mark_failed(job, "OCR failed.")
            raise AppError("OCR_FAILED", "OCR failed for this PDF. Please try again.", "analysis_error", 500) from exc

        confidence = self._average_confidence(page_results)
        word_count = sum(result["word_count"] for result in page_results)
        result = {
            "stage": "ready",
            "document_id": document.id,
            "confidence": confidence,
            "word_count": word_count,
            "pages": page_results,
        }
        job = self.job_service.mark_completed(job, result)
        return processing_job_to_dict(job)

    def get_job(self, job_id: str, user: User) -> Dict:
        job = self.jobs.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The OCR job could not be found.")
        return processing_job_to_dict(job)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _document_for_user(self, document_id: str, user: User):
        document = self.documents.get_for_user(document_id, user.id)
        if not document:
            raise NotFoundError("The requested document could not be found.")
        return document

    @staticmethod
    def _page_result(structure: Dict) -> Dict:
        ocr = structure.get("ocr") or {}
        return {
            "page_number": structure.get("page_number"),
            "status": ocr.get("status", "not_started"),
            "confidence": float(ocr.get("confidence") or 0),
            "word_count": int(ocr.get("word_count") or 0),
        }

    @staticmethod
    def _average_confidence(page_results: List[Dict]) -> float:
        weighted_total = sum(result["confidence"] * result["word_count"] for result in page_results)
        words = sum(result["word_count"] for result in page_results)
        if not words:
            return 0
        return round(weighted_total / words, 3)
