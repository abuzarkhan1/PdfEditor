from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ConverterFormatRead(BaseModel):
    source: str
    targets: List[str]
    supports_batch: bool
    supports_ocr: bool
    settings: List[str]


class ConverterLimitsRead(BaseModel):
    plan: Optional[str] = None
    max_file_size_mb: int
    max_batch_files: int
    default_dpi: int
    daily_uploads: Optional[int] = None
    daily_conversions: Optional[int] = None
    daily_ocr_pages: Optional[int] = None
    retention_hours: Optional[int] = None


class ConverterFormatsRead(BaseModel):
    formats: List[ConverterFormatRead]
    limits: Dict[str, ConverterLimitsRead]


class ConverterUploadRead(BaseModel):
    id: str
    user_id: str
    original_name: str
    safe_name: str
    mime_type: str
    extension: str
    detected_format: str
    size_bytes: int
    page_count: Optional[int] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    is_encrypted: bool
    metadata_json: Dict[str, Any]
    warnings: List[str]
    created_at: str
    expires_at: str


class ConverterUploadListRead(BaseModel):
    uploads: List[ConverterUploadRead]


class ConversionJobCreate(BaseModel):
    upload_ids: List[str] = Field(..., min_length=1, max_length=100)
    target_format: str
    settings: Dict[str, Any] = Field(default_factory=dict)


class ConversionJobRetry(BaseModel):
    settings: Optional[Dict[str, Any]] = None


class ConvertedFileRead(BaseModel):
    id: str
    job_id: str
    file_name: str
    mime_type: str
    extension: str
    size_bytes: int
    download_count: int
    download_url: Optional[str] = None
    created_at: str
    expires_at: str


class ConversionJobRead(BaseModel):
    id: str
    user_id: str
    status: str
    stage: str
    source_upload_id: str
    source_format: str
    target_format: str
    settings_json: Dict[str, Any]
    engine_plan_json: Dict[str, Any]
    progress: float
    quality_warnings: List[str]
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    outputs: List[ConvertedFileRead]
    created_at: str
    started_at: Optional[str] = None
    updated_at: str
    finished_at: Optional[str] = None
    expires_at: str


class ConversionBatchRead(BaseModel):
    id: str
    user_id: str
    status: str
    target_format: str
    settings_json: Dict[str, Any]
    progress: float
    job_count: int
    completed_count: int
    failed_count: int
    summary_json: Dict[str, Any]
    jobs: List[ConversionJobRead]
    zip_download_url: Optional[str] = None
    created_at: str
    updated_at: str
    finished_at: Optional[str] = None
    expires_at: str


class ConversionJobEnvelopeRead(BaseModel):
    job: Optional[ConversionJobRead] = None
    batch: Optional[ConversionBatchRead] = None


class ConversionHistoryRead(BaseModel):
    jobs: List[ConversionJobRead]


class DeleteUploadRead(BaseModel):
    deleted: bool


class ConverterPreviewRead(BaseModel):
    upload_id: str
    preview_type: str
    title: str
    mime_type: str
    data_url: Optional[str] = None
    text: Optional[str] = None
    rows: Optional[List[List[str]]] = None
    truncated: bool = False
