from __future__ import annotations

from typing import Any, Dict

import fitz

from app.utils.colors import hex_to_rgb_tuple
from app.utils.font_utils import base14_font_for


class ReplacementLayer:
    def apply(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        self.erase(page, operation)
        self.draw_text(page, operation)

    def add_text(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        self.draw_text(page, operation)

    def erase(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        target = operation["target"]
        replacement = operation["replacement"]
        x0, y0, x1, y1 = [float(value) for value in target["bbox"]]
        padding = max(float(replacement.get("font_size", 12)) * 0.08, 0.8)
        patch = fitz.Rect(x0 - padding, y0 - padding, x1 + padding, y1 + padding)
        page.draw_rect(patch, color=(1, 1, 1), fill=(1, 1, 1), overlay=True)

    def draw_text(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        target = operation["target"]
        replacement = operation["replacement"]
        bbox = replacement.get("bbox") or target["bbox"]
        x0 = float(bbox[0])
        y1 = float(bbox[3])
        text = replacement.get("text", "")
        if not text:
            return
        page.insert_text(
            fitz.Point(x0, float(replacement.get("baseline", target.get("baseline", y1)))),
            text,
            fontsize=float(replacement.get("font_size", 12) or 12),
            fontname=base14_font_for(replacement.get("font", "")),
            color=hex_to_rgb_tuple(replacement.get("color", "#000000")),
            overlay=True,
        )
