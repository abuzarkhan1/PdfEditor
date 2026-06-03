from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.processing_job import ProcessingJob
from app.models.user import User
from app.repositories.processing_job_repository import ProcessingJobRepository
from app.utils.serializers import processing_job_to_dict


class JobService:
    def __init__(self, db: Session) -> None:
        self.jobs = ProcessingJobRepository(db)

    def create_job(self, user: User, job_type: str, document_id: Optional[str] = None, result: Optional[Dict] = None) -> ProcessingJob:
        return self.jobs.create(
            ProcessingJob(
                id=str(uuid4()),
                user_id=user.id,
                document_id=document_id,
                job_type=job_type,
                status="pending",
                progress=0,
                result_json=result or {},
            )
        )

    def mark_running(self, job: ProcessingJob, progress: float = 0.05) -> ProcessingJob:
        return self.jobs.update(job, status="running", progress=progress, started_at=self._now(), updated_at=self._now())

    def mark_progress(self, job: ProcessingJob, progress: float, result: Optional[Dict] = None) -> ProcessingJob:
        fields = {"progress": progress, "updated_at": self._now()}
        if result is not None:
            fields["result_json"] = result
        return self.jobs.update(job, **fields)

    def mark_completed(self, job: ProcessingJob, result: Optional[Dict] = None) -> ProcessingJob:
        return self.jobs.update(
            job,
            status="completed",
            progress=1,
            result_json=result or job.result_json or {},
            updated_at=self._now(),
            completed_at=self._now(),
        )

    def mark_failed(self, job: ProcessingJob, message: str) -> ProcessingJob:
        return self.jobs.update(
            job,
            status="failed",
            error_message=message,
            updated_at=self._now(),
            completed_at=self._now(),
        )

    def get_job(self, job_id: str, user: User) -> Dict:
        job = self.jobs.get_for_user(job_id, user.id)
        if not job:
            raise NotFoundError("The requested job could not be found.")
        return processing_job_to_dict(job)

    def list_jobs(self, user: User) -> List[Dict]:
        return [processing_job_to_dict(job) for job in self.jobs.list_for_user(user.id)]

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

