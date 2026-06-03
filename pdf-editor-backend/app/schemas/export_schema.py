from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.schemas.common_schema import QualitySummary


class ExportJobRead(BaseModel):
    id: str
    document_id: str
    status: str
    output_file_key: Optional[str] = None
    quality_score: float
    error_message: Optional[str] = None
    download_url: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class ExportPreviewRead(QualitySummary):
    pass

