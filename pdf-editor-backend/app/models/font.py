from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, JSON, String
from sqlalchemy.orm import relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Font(Base):
    __tablename__ = "fonts"

    id = Column(String, primary_key=True)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False, index=True)
    page_id = Column(String, ForeignKey("pages.id"), nullable=True, index=True)
    internal_name = Column(String, nullable=False)
    normalized_name = Column(String, nullable=False)
    font_type = Column(String, nullable=True)
    is_embedded = Column(Boolean, nullable=False, default=False)
    is_subset = Column(Boolean, nullable=False, default=False)
    font_size_samples = Column(JSON, nullable=False, default=list)
    fallback_font = Column(String, nullable=True)
    match_confidence = Column(Float, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    document = relationship("Document")
    page = relationship("Page")

