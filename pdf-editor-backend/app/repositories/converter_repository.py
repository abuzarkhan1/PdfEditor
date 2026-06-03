from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.models.converter import (
    ConvertedFile,
    ConversionBatch,
    ConversionJob,
    ConversionPreview,
    ConverterUpload,
    FileDeletionLog,
    SubscriptionLimit,
    UsageRecord,
)


class ConverterRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_upload(self, upload: ConverterUpload) -> ConverterUpload:
        self.db.add(upload)
        self.db.commit()
        self.db.refresh(upload)
        return upload

    def get_upload_for_user(self, upload_id: str, user_id: str) -> Optional[ConverterUpload]:
        return (
            self.db.query(ConverterUpload)
            .filter(ConverterUpload.id == upload_id, ConverterUpload.user_id == user_id, ConverterUpload.deleted_at.is_(None))
            .one_or_none()
        )

    def get_upload(self, upload_id: str) -> Optional[ConverterUpload]:
        return self.db.query(ConverterUpload).filter(ConverterUpload.id == upload_id).one_or_none()

    def mark_upload_deleted(self, upload: ConverterUpload, deleted_at) -> ConverterUpload:
        upload.deleted_at = deleted_at
        self.db.add(upload)
        self.db.commit()
        self.db.refresh(upload)
        return upload

    def create_batch(self, batch: ConversionBatch) -> ConversionBatch:
        self.db.add(batch)
        self.db.commit()
        self.db.refresh(batch)
        return batch

    def update_batch(self, batch: ConversionBatch, **fields) -> ConversionBatch:
        for key, value in fields.items():
            setattr(batch, key, value)
        self.db.add(batch)
        self.db.commit()
        self.db.refresh(batch)
        return batch

    def get_batch_for_user(self, batch_id: str, user_id: str) -> Optional[ConversionBatch]:
        return (
            self.db.query(ConversionBatch)
            .options(
                selectinload(ConversionBatch.jobs).selectinload(ConversionJob.outputs),
                selectinload(ConversionBatch.jobs).selectinload(ConversionJob.source_upload),
            )
            .filter(ConversionBatch.id == batch_id, ConversionBatch.user_id == user_id, ConversionBatch.deleted_at.is_(None))
            .one_or_none()
        )

    def get_batch(self, batch_id: str) -> Optional[ConversionBatch]:
        return (
            self.db.query(ConversionBatch)
            .options(
                selectinload(ConversionBatch.jobs).selectinload(ConversionJob.outputs),
                selectinload(ConversionBatch.jobs).selectinload(ConversionJob.source_upload),
            )
            .filter(ConversionBatch.id == batch_id)
            .one_or_none()
        )

    def create_job(self, job: ConversionJob) -> ConversionJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def update_job(self, job: ConversionJob, **fields) -> ConversionJob:
        for key, value in fields.items():
            setattr(job, key, value)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job_for_user(self, job_id: str, user_id: str) -> Optional[ConversionJob]:
        return (
            self.db.query(ConversionJob)
            .options(selectinload(ConversionJob.outputs), selectinload(ConversionJob.source_upload))
            .filter(ConversionJob.id == job_id, ConversionJob.user_id == user_id, ConversionJob.deleted_at.is_(None))
            .one_or_none()
        )

    def get_job(self, job_id: str) -> Optional[ConversionJob]:
        return (
            self.db.query(ConversionJob)
            .options(selectinload(ConversionJob.outputs), selectinload(ConversionJob.source_upload))
            .filter(ConversionJob.id == job_id)
            .one_or_none()
        )

    def list_jobs_for_user(self, user_id: str, limit: int = 50) -> List[ConversionJob]:
        return (
            self.db.query(ConversionJob)
            .options(selectinload(ConversionJob.outputs), selectinload(ConversionJob.source_upload))
            .filter(ConversionJob.user_id == user_id)
            .filter(ConversionJob.deleted_at.is_(None))
            .order_by(ConversionJob.created_at.desc())
            .limit(limit)
            .all()
        )

    def list_jobs_admin(self, *, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[ConversionJob]:
        query = self.db.query(ConversionJob).options(selectinload(ConversionJob.outputs), selectinload(ConversionJob.source_upload))
        if status:
            query = query.filter(ConversionJob.status == status)
        return query.order_by(ConversionJob.created_at.desc()).offset(offset).limit(limit).all()

    def list_batches_admin(self, *, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[ConversionBatch]:
        query = self.db.query(ConversionBatch).options(
            selectinload(ConversionBatch.jobs).selectinload(ConversionJob.outputs),
            selectinload(ConversionBatch.jobs).selectinload(ConversionJob.source_upload),
        )
        if status:
            query = query.filter(ConversionBatch.status == status)
        return query.order_by(ConversionBatch.created_at.desc()).offset(offset).limit(limit).all()

    def add_output(self, output: ConvertedFile) -> ConvertedFile:
        self.db.add(output)
        self.db.commit()
        self.db.refresh(output)
        return output

    def get_output_for_job(self, job_id: str, file_id: str) -> Optional[ConvertedFile]:
        return (
            self.db.query(ConvertedFile)
            .filter(ConvertedFile.id == file_id, ConvertedFile.job_id == job_id, ConvertedFile.deleted_at.is_(None))
            .one_or_none()
        )

    def increment_download_count(self, output: ConvertedFile) -> ConvertedFile:
        output.download_count += 1
        self.db.add(output)
        self.db.commit()
        self.db.refresh(output)
        return output

    def mark_output_deleted(self, output: ConvertedFile, deleted_at: datetime) -> ConvertedFile:
        output.deleted_at = deleted_at
        self.db.add(output)
        self.db.commit()
        self.db.refresh(output)
        return output

    def get_preview_for_upload(self, upload_id: str, user_id: str) -> Optional[ConversionPreview]:
        return (
            self.db.query(ConversionPreview)
            .filter(
                ConversionPreview.upload_id == upload_id,
                ConversionPreview.user_id == user_id,
                ConversionPreview.deleted_at.is_(None),
            )
            .one_or_none()
        )

    def create_preview(self, preview: ConversionPreview) -> ConversionPreview:
        self.db.add(preview)
        self.db.commit()
        self.db.refresh(preview)
        return preview

    def delete_preview_for_upload(self, upload_id: str, user_id: str, deleted_at: datetime) -> int:
        previews = (
            self.db.query(ConversionPreview)
            .filter(
                ConversionPreview.upload_id == upload_id,
                ConversionPreview.user_id == user_id,
                ConversionPreview.deleted_at.is_(None),
            )
            .all()
        )
        for preview in previews:
            preview.deleted_at = deleted_at
            self.db.add(preview)
        self.db.commit()
        return len(previews)

    def get_limit_for_plan(self, plan: str) -> Optional[SubscriptionLimit]:
        return self.db.query(SubscriptionLimit).filter(SubscriptionLimit.plan == plan).one_or_none()

    def list_limits(self) -> List[SubscriptionLimit]:
        return self.db.query(SubscriptionLimit).order_by(SubscriptionLimit.plan.asc()).all()

    def upsert_limit(self, limit: SubscriptionLimit) -> SubscriptionLimit:
        self.db.add(limit)
        self.db.commit()
        self.db.refresh(limit)
        return limit

    def add_usage(self, record: UsageRecord) -> UsageRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def usage_count_since(self, user_id: str, action: str, since: datetime) -> int:
        rows = (
            self.db.query(UsageRecord)
            .filter(UsageRecord.user_id == user_id, UsageRecord.action == action, UsageRecord.created_at >= since)
            .all()
        )
        return sum(int(row.quantity or 0) for row in rows)

    def add_deletion_log(self, log: FileDeletionLog) -> FileDeletionLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def expired_uploads(self, now: datetime) -> List[ConverterUpload]:
        return self.db.query(ConverterUpload).filter(ConverterUpload.expires_at <= now, ConverterUpload.deleted_at.is_(None)).all()

    def expired_outputs(self, now: datetime) -> List[ConvertedFile]:
        return self.db.query(ConvertedFile).filter(ConvertedFile.expires_at <= now, ConvertedFile.deleted_at.is_(None)).all()

    def expired_jobs(self, now: datetime) -> List[ConversionJob]:
        return self.db.query(ConversionJob).filter(ConversionJob.expires_at <= now, ConversionJob.deleted_at.is_(None)).all()

    def expired_batches(self, now: datetime) -> List[ConversionBatch]:
        return self.db.query(ConversionBatch).filter(ConversionBatch.expires_at <= now, ConversionBatch.deleted_at.is_(None)).all()

    def expired_previews(self, now: datetime) -> List[ConversionPreview]:
        return self.db.query(ConversionPreview).filter(ConversionPreview.expires_at <= now, ConversionPreview.deleted_at.is_(None)).all()
