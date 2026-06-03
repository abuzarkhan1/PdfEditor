from __future__ import annotations

from typing import Any, Dict

import fitz

from app.core.storage import LocalStorage


class ImageLayer:
    def __init__(self, storage: LocalStorage) -> None:
        self.storage = storage

    def add_image(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        replacement = operation["replacement"]
        bbox = replacement.get("bbox") or operation["target"]["bbox"]
        rect = fitz.Rect([float(value) for value in bbox]) & page.rect
        if rect.is_empty:
            return
        image_path = self.storage.asset_path(operation["document_id"], replacement["asset_key"])
        page.insert_image(rect, filename=str(image_path), keep_proportion=False, overlay=True)
