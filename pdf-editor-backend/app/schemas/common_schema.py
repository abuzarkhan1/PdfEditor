from __future__ import annotations

from typing import List

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    code: str
    message: str
    category: str


class QualitySummary(BaseModel):
    status: str
    score: float
    font_match: str
    layout_risk: str
    background_match: str
    text_overflow: bool
    warnings: List[str] = []

