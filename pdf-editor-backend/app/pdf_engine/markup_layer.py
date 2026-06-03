from __future__ import annotations

from typing import Any, Dict, List

import fitz

from app.utils.colors import hex_to_rgb_tuple


class MarkupLayer:
    def apply_highlight(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        target = operation["target"]
        replacement = operation.get("replacement", {})
        rect = self._target_rect(target["bbox"], padding=0.6) & page.rect
        page.draw_rect(
            rect,
            color=None,
            fill=hex_to_rgb_tuple(replacement.get("color", "#facc15")),
            overlay=True,
            fill_opacity=float(replacement.get("opacity", 0.35) or 0.35),
        )

    def apply_redaction(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        target = operation["target"]
        replacement = operation.get("replacement", {})
        rect = self._target_rect(target["bbox"], padding=1.0) & page.rect
        page.add_redact_annot(rect, fill=hex_to_rgb_tuple(replacement.get("color", "#000000")))
        page.apply_redactions(
            images=fitz.PDF_REDACT_IMAGE_PIXELS,
            graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
            text=fitz.PDF_REDACT_TEXT_REMOVE,
        )

    @staticmethod
    def _target_rect(bbox: List[float], padding: float) -> fitz.Rect:
        x0, y0, x1, y1 = [float(value) for value in bbox]
        return fitz.Rect(x0 - padding, y0 - padding, x1 + padding, y1 + padding)
