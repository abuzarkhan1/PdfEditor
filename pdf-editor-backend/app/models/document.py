from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


DOCUMENT_STATUSES = {
    "uploaded",
    "analyzing",
    "ready",
    "editing",
    "exporting",
    "completed",
    "failed",
    "deleted",
}


ANALYSIS_STATUSES = {"pending", "running", "ready", "failed"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    file_name = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String, nullable=False)
    original_file_key = Column(String, nullable=False)
    working_file_key = Column(String, nullable=False)
    status = Column(String, nullable=False, default="uploaded", index=True)
    page_count = Column(Integer, nullable=False, default=0)
    is_encrypted = Column(Boolean, nullable=False, default=False)
    is_scanned = Column(Boolean, nullable=False, default=False)
    analysis_status = Column(String, nullable=False, default="pending")
    analysis_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="documents")
    pages = relationship("Page", back_populates="document", cascade="all, delete-orphan", order_by="Page.page_number")
    operations = relationship("EditOperation", back_populates="document", cascade="all, delete-orphan")
    export_jobs = relationship("ExportJob", back_populates="document", cascade="all, delete-orphan")

