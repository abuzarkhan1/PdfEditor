from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ConverterUpload(Base):
    __tablename__ = "converter_uploads"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    original_name = Column(String, nullable=False)
    safe_name = Column(String, nullable=False)
    storage_key = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    extension = Column(String, nullable=False, index=True)
    detected_format = Column(String, nullable=False, index=True)
    size_bytes = Column(Integer, nullable=False)
    sha256 = Column(String, nullable=False, index=True)
    page_count = Column(Integer, nullable=True)
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    is_encrypted = Column(Boolean, nullable=False, default=False)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    user = relationship("User")
    jobs = relationship("ConversionJob", back_populates="source_upload")


class ConversionBatch(Base):
    __tablename__ = "conversion_batches"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="pending", index=True)
    target_format = Column(String, nullable=False, index=True)
    settings_json = Column(JSON, nullable=False, default=dict)
    progress = Column(Float, nullable=False, default=0)
    job_count = Column(Integer, nullable=False, default=0)
    completed_count = Column(Integer, nullable=False, default=0)
    failed_count = Column(Integer, nullable=False, default=0)
    summary_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    user = relationship("User")
    jobs = relationship("ConversionJob", back_populates="batch")


class ConversionJob(Base):
    __tablename__ = "conversion_jobs"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="pending", index=True)
    stage = Column(String, nullable=False, default="validating")
    batch_id = Column(String, ForeignKey("conversion_batches.id"), nullable=True, index=True)
    source_upload_id = Column(String, ForeignKey("converter_uploads.id"), nullable=False, index=True)
    source_format = Column(String, nullable=False, index=True)
    target_format = Column(String, nullable=False, index=True)
    settings_json = Column(JSON, nullable=False, default=dict)
    engine_plan_json = Column(JSON, nullable=False, default=dict)
    progress = Column(Float, nullable=False, default=0)
    quality_warnings_json = Column(JSON, nullable=False, default=list)
    error_code = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_of_job_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    started_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    user = relationship("User")
    batch = relationship("ConversionBatch", back_populates="jobs")
    source_upload = relationship("ConverterUpload", back_populates="jobs")
    outputs = relationship("ConvertedFile", back_populates="job", cascade="all, delete-orphan")


class ConvertedFile(Base):
    __tablename__ = "converted_files"

    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("conversion_jobs.id"), nullable=False, index=True)
    storage_key = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    extension = Column(String, nullable=False, index=True)
    size_bytes = Column(Integer, nullable=False)
    checksum = Column(String, nullable=False)
    download_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    job = relationship("ConversionJob", back_populates="outputs")


class ConversionPreview(Base):
    __tablename__ = "conversion_previews"

    id = Column(String, primary_key=True)
    upload_id = Column(String, ForeignKey("converter_uploads.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    preview_type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    payload_json = Column(JSON, nullable=False, default=dict)
    truncated = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    upload = relationship("ConverterUpload")
    user = relationship("User")


class SubscriptionLimit(Base):
    __tablename__ = "subscription_limits"

    id = Column(String, primary_key=True)
    plan = Column(String, nullable=False, unique=True, index=True)
    max_file_size_mb = Column(Integer, nullable=False)
    max_batch_files = Column(Integer, nullable=False)
    daily_uploads = Column(Integer, nullable=False)
    daily_conversions = Column(Integer, nullable=False)
    daily_ocr_pages = Column(Integer, nullable=False)
    retention_hours = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    plan = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False, index=True)
    quantity = Column(Integer, nullable=False, default=1)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User")


class FileDeletionLog(Base):
    __tablename__ = "file_deletion_logs"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    resource_type = Column(String, nullable=False, index=True)
    resource_id = Column(String, nullable=False, index=True)
    storage_key = Column(String, nullable=True)
    status = Column(String, nullable=False, default="deleted", index=True)
    error_message = Column(Text, nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User")
