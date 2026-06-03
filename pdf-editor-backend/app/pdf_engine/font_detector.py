from __future__ import annotations

from typing import Dict, Any

from app.utils.font_utils import detect_style, detect_weight, normalize_font_name


def detect_font(span: Dict[str, Any]) -> Dict[str, Any]:
    internal_name = span.get("font", "") or ""
    flags = int(span.get("flags", 0) or 0)
    normalized_name = normalize_font_name(internal_name)
    return {
        "internal_name": internal_name,
        "normalized_name": normalized_name,
        "size": float(span.get("size", 0) or 0),
        "weight": detect_weight(normalized_name, flags),
        "style": detect_style(normalized_name, flags),
        "is_embedded": bool(internal_name and internal_name != "Unknown"),
        "is_subset": "+" in internal_name[:8],
        "match_confidence": 0.96 if internal_name else 0.65,
    }

