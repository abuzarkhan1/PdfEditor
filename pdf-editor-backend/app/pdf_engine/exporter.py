from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import fitz

from app.core.storage import LocalStorage
from app.pdf_engine.image_layer import ImageLayer
from app.pdf_engine.image_inpainter import ImageInpainter
from app.pdf_engine.markup_layer import MarkupLayer
from app.pdf_engine.replacement_layer import ReplacementLayer
from app.pdf_engine.text_rewriter import TextRewriter


class PdfExporter:
    def __init__(self, storage: LocalStorage) -> None:
        self.image_layer = ImageLayer(storage)
        self.replacement_layer = ReplacementLayer()
        self.image_inpainter = ImageInpainter()
        self.markup_layer = MarkupLayer()
        self.text_rewriter = TextRewriter()

    def export(self, original_path: Path, output_path: Path, operations: List[Dict[str, Any]]) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with fitz.open(original_path) as document:
            for operation in operations:
                if operation.get("status") != "active":
                    continue
                page = document[int(operation["page_number"]) - 1]
                operation_type = operation.get("operation_type")
                if operation_type == "add_text":
                    self.replacement_layer.add_text(page, operation)
                    continue

                if operation_type == "signature":
                    self.replacement_layer.add_text(page, operation)
                    continue

                if operation_type == "add_image":
                    self.image_layer.add_image(page, operation)
                    continue

                if operation_type == "highlight":
                    self.markup_layer.apply_highlight(page, operation)
                    continue

                if operation_type == "redact":
                    self.markup_layer.apply_redaction(page, operation)
                    continue

                if operation_type == "delete_text":
                    self._erase_text(page, operation)
                    continue

                if operation_type in {"move_text", "resize_text", "change_style"}:
                    self._erase_and_draw_text(page, operation)
                    continue

                if operation_type == "replace_text":
                    if operation.get("strategy") == "ocr_image_reconstruction":
                        self.image_inpainter.apply(page, operation)
                        continue
                    rewrite = self.text_rewriter.rewrite_operation(document, operation)
                    if rewrite.rewritten:
                        continue
                    self.replacement_layer.apply(page, operation)
            document.save(output_path, garbage=4, deflate=True)
        return output_path

    def _erase_text(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        if operation.get("strategy") == "ocr_image_reconstruction":
            self.image_inpainter.erase(page, operation)
            return
        self.replacement_layer.erase(page, operation)

    def _erase_and_draw_text(self, page: fitz.Page, operation: Dict[str, Any]) -> None:
        if operation.get("strategy") == "ocr_image_reconstruction":
            self.image_inpainter.apply(page, operation)
            return
        self.replacement_layer.apply(page, operation)
