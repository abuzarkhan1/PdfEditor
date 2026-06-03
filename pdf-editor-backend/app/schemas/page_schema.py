from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PageRead(BaseModel):
    page_number: int
    width: float
    height: float
    rotation: int
    blocks: List[Dict[str, Any]]
    spans: List[Dict[str, Any]]
    words: List[Dict[str, Any]] = Field(default_factory=list)
    chars: List[Dict[str, Any]] = Field(default_factory=list)
    fonts: List[Dict[str, Any]]
    images: List[Dict[str, Any]]
    analysis: Dict[str, Any] = Field(default_factory=dict)
    ocr: Optional[Dict[str, Any]] = None
    render_url: str
    thumbnail_url: str


class PageListRead(BaseModel):
    pages: List[PageRead]
