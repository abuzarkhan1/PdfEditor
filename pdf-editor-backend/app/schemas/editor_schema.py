from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HitTestRequest(BaseModel):
    document_id: str
    page_number: int
    x: float
    y: float
    zoom: float = 1
    coordinates: str = Field(default="page", pattern="^(page|screen)$")
    selection_mode: str = Field(default="span", pattern="^(span|word|line|block)$")


class HitTestResponse(BaseModel):
    selected: bool
    span_id: Optional[str] = None
    selection_id: Optional[str] = None
    selection_type: Optional[str] = None
    text: Optional[str] = None
    bbox: Optional[List[float]] = None
    font: Optional[str] = None
    font_size: Optional[float] = None
    font_weight: Optional[str] = None
    font_style: Optional[str] = None
    color: Optional[str] = None
    baseline: Optional[float] = None
    confidence: float
    source: Optional[str] = None
    ocr: Optional[Dict[str, Any]] = None


class ReplaceTextRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str
    replacement_text: str = Field(min_length=1, max_length=500)


class AddTextRequest(BaseModel):
    document_id: str
    page_number: int
    x: float
    y: float
    text: str = Field(min_length=1, max_length=500)
    font: str = Field(default="Helvetica", max_length=120)
    font_size: float = Field(default=12, gt=1, le=240)
    color: str = Field(default="#000000", pattern="^#[0-9A-Fa-f]{6}$")


class AddImageRequest(BaseModel):
    document_id: str
    page_number: int
    x: float
    y: float
    width: float = Field(gt=1, le=2000)
    height: float = Field(gt=1, le=2000)
    data_url: str = Field(min_length=1, max_length=8_000_000)
    file_name: Optional[str] = Field(default=None, max_length=180)


class AddSignatureRequest(BaseModel):
    document_id: str
    page_number: int
    x: float
    y: float
    text: str = Field(min_length=1, max_length=180)
    font_size: float = Field(default=24, gt=1, le=160)
    color: str = Field(default="#111111", pattern="^#[0-9A-Fa-f]{6}$")


class DeleteTextRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str


class MoveTextRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str
    x: float
    y: float


class UpdateStyleRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str
    font_size: Optional[float] = Field(default=None, gt=1, le=240)
    color: Optional[str] = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")


class HighlightTextRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str
    color: str = Field(default="#facc15", pattern="^#[0-9A-Fa-f]{6}$")
    opacity: float = Field(default=0.35, ge=0.05, le=0.85)


class RedactTextRequest(BaseModel):
    document_id: str
    page_number: int
    span_id: str
    color: str = Field(default="#000000", pattern="^#[0-9A-Fa-f]{6}$")


class OperationRead(BaseModel):
    id: str
    document_id: str
    page_number: int
    operation_type: str
    target: Dict[str, Any]
    replacement: Dict[str, Any]
    strategy: str
    strategy_label: str
    quality: Dict[str, Any]
    order_index: int
    status: str
    created_at: str
    updated_at: str


class OperationListRead(BaseModel):
    operations: List[OperationRead]


class UndoRedoRequest(BaseModel):
    document_id: str


class UpdateOperationRequest(BaseModel):
    replacement_text: Optional[str] = Field(default=None, max_length=500)
    x: Optional[float] = None
    y: Optional[float] = None
    font_size: Optional[float] = Field(default=None, gt=1, le=240)
    color: Optional[str] = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
