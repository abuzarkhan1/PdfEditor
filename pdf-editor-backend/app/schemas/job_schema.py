from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel


class ProcessingJobRead(BaseModel):
    id: str
    user_id: str
    document_id: Optional[str] = None
    job_type: str
    status: str
    progress: float
    error_message: Optional[str] = None
    result_json: Dict[str, Any]
    created_at: str
    started_at: Optional[str] = None
    updated_at: str
    completed_at: Optional[str] = None


class ProcessingJobListRead(BaseModel):
    jobs: list[ProcessingJobRead]

