from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.processing_job import ProcessingJob


class ProcessingJobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, job: ProcessingJob) -> ProcessingJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_for_user(self, job_id: str, user_id: str) -> Optional[ProcessingJob]:
        return self.db.query(ProcessingJob).filter(ProcessingJob.id == job_id, ProcessingJob.user_id == user_id).one_or_none()

    def latest_for_document(self, document_id: str, job_type: str) -> Optional[ProcessingJob]:
        return (
            self.db.query(ProcessingJob)
            .filter(ProcessingJob.document_id == document_id, ProcessingJob.job_type == job_type)
            .order_by(ProcessingJob.created_at.desc())
            .first()
        )

    def list_for_user(self, user_id: str) -> List[ProcessingJob]:
        return (
            self.db.query(ProcessingJob)
            .filter(ProcessingJob.user_id == user_id)
            .order_by(ProcessingJob.created_at.desc())
            .limit(100)
            .all()
        )

    def update(self, job: ProcessingJob, **fields) -> ProcessingJob:
        for key, value in fields.items():
            setattr(job, key, value)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

