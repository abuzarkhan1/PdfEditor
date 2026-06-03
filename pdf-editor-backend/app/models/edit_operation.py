from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.db.base import Base


EDIT_OPERATION_TYPES = {
    "replace_text",
    "add_text",
    "delete_text",
    "move_text",
    "resize_text",
    "change_style",
    "add_image",
    "delete_image",
    "highlight",
    "redact",
}


OPERATION_STATUSES = {"active", "undone", "deleted"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EditOperation(Base):
    __tablename__ = "edit_operations"

    id = Column(String, primary_key=True)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False, index=True)
    page_id = Column(String, ForeignKey("pages.id"), nullable=True, index=True)
    page_number = Column(Integer, nullable=False)
    operation_type = Column(String, nullable=False)
    payload_json = Column(JSON, nullable=False)
    order_index = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="active", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    document = relationship("Document", back_populates="operations")
    page = relationship("Page", back_populates="operations")

