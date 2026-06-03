from __future__ import annotations

from typing import Any, Dict, Tuple

import fitz

from app.utils.colors import hex_to_rgb_tuple
from app.utils.font_utils import base14_font_for


class ImageInpainter:
    def available(self) -> bool:
        try:
            import cv2  # noqa: F401
            import numpy  # noqa: F401
            from PIL import Image  # noqa: F401
        except Exception:
            return False
        return True

    def apply(self, page: fitz.Page, operation: Dict[str, Any]) -> Dict[str, Any]:
        result = self.erase(page, operation)
        self.draw_text(page, operation)
        return result

    def erase(self, page: fitz.Page, operation: Dict[str, Any]) -> Dict[str, Any]:
        target = operation["target"]
        replacement = operation["replacement"]
        x0, y0, x1, y1 = [float(value) for value in target["bbox"]]
        font_size = float(replacement.get("font_size", 12) or 12)
        padding = max(font_size * 0.18, 1.5)
        patch = fitz.Rect(x0 - padding, y0 - padding, x1 + padding, y1 + padding) & page.rect

        fill = self._sample_background(page, patch)
        page.draw_rect(patch, color=fill, fill=fill, overlay=True)
        return {"method": "sampled_patch", "fill": fill}

    def draw_text(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        target = operation["target"]
        replacement = operation["replacement"]
        text = replacement.get("text", "")
        if not text:
            return
        bbox = replacement.get("bbox") or target["bbox"]
        x0 = float(bbox[0])
        y1 = float(bbox[3])
        page.insert_text(
            fitz.Point(x0, float(replacement.get("baseline", target.get("baseline", y1)))),
            text,
            fontsize=float(replacement.get("font_size", 12) or 12),
            fontname=base14_font_for(replacement.get("font", "")),
            color=hex_to_rgb_tuple(replacement.get("color", "#111111")),
            overlay=True,
        )

    def _sample_background(self, page: fitz.Page, patch: fitz.Rect) -> Tuple[float, float, float]:
        try:
            import numpy as np
            from PIL import Image

            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=patch, alpha=False)
            image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
            pixels = np.asarray(image)
            if pixels.size == 0:
                return (1, 1, 1)

            edge = max(min(pixels.shape[0], pixels.shape[1]) // 8, 1)
            edge_pixels = np.concatenate(
                [
                    pixels[:edge, :, :].reshape(-1, 3),
                    pixels[-edge:, :, :].reshape(-1, 3),
                    pixels[:, :edge, :].reshape(-1, 3),
                    pixels[:, -edge:, :].reshape(-1, 3),
                ],
                axis=0,
            )
            rgb = np.median(edge_pixels, axis=0) / 255
            return (float(rgb[0]), float(rgb[1]), float(rgb[2]))
        except Exception:
            return (1, 1, 1)
