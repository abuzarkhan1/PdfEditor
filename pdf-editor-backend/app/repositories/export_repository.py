from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.export_job import ExportJob


class ExportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, job: ExportJob) -> ExportJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def update(self, job: ExportJob, **fields) -> ExportJob:
        for key, value in fields.items():
            setattr(job, key, value)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_for_user(self, job_id: str, user_id: str) -> Optional[ExportJob]:
        return self.db.query(ExportJob).filter(ExportJob.id == job_id, ExportJob.user_id == user_id).one_or_none()

