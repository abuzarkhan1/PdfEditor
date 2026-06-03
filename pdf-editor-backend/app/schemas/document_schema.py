from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class DocumentRead(BaseModel):
    id: str
    file_name: str
    file_size: int
    mime_type: str
    original_file_key: str
    working_file_key: str
    status: str
    page_count: int
    is_encrypted: bool
    is_scanned: bool
    analysis_status: str
    analysis_error: Optional[str] = None
    created_at: str
    updated_at: str
    expires_at: str


class DocumentListRead(BaseModel):
    documents: list[DocumentRead]


class DocumentStatusRead(BaseModel):
    id: str
    status: str
    analysis_status: str
    analysis_error: Optional[str] = None
    page_count: int
    analysis_job_id: Optional[str] = None
    analysis_progress: Optional[float] = None
    ocr_status: Optional[str] = None
    ocr_job_id: Optional[str] = None
    ocr_progress: Optional[float] = None
    ocr_error: Optional[str] = None
    ocr_confidence: Optional[float] = None
