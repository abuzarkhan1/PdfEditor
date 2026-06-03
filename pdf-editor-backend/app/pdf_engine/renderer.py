from __future__ import annotations

from pathlib import Path

import fitz


class PdfRenderer:
    def __init__(self, render_scale: float, thumbnail_width: int) -> None:
        self.render_scale = render_scale
        self.thumbnail_width = thumbnail_width

    def render_document(self, pdf_path: Path, storage, document_id: str) -> None:
        with fitz.open(pdf_path) as document:
            for index in range(document.page_count):
                page = document[index]
                self.render_page(page, storage.render_path(document_id, index + 1))
                self.render_thumbnail(page, storage.thumbnail_path(document_id, index + 1))

    def render_page(self, page: fitz.Page, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        pixmap = page.get_pixmap(matrix=fitz.Matrix(self.render_scale, self.render_scale), alpha=False)
        pixmap.save(output_path)

    def render_thumbnail(self, page: fitz.Page, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        scale = self.thumbnail_width / max(page.rect.width, 1)
        pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        pixmap.save(output_path)

