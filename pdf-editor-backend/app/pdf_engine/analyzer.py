from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import fitz

from app.core.exceptions import AppError, FileValidationError
from app.pdf_engine.text_extractor import extract_page_structure


class PdfAnalyzer:
    def __init__(self, max_page_count: int) -> None:
        self.max_page_count = max_page_count

    def analyze(self, document_id: str, pdf_path: Path) -> Dict[str, Any]:
        try:
            document = fitz.open(pdf_path)
        except fitz.FileDataError as exc:
            raise AppError("PDF_PARSE_FAILED", "We could not read this PDF properly.", "analysis_error") from exc

        with document:
            if document.is_encrypted:
                raise FileValidationError(
                    "ENCRYPTED_PDF",
                    "This PDF is password protected. Please unlock it before uploading.",
                )

            if document.page_count > self.max_page_count:
                raise FileValidationError(
                    "PAGE_LIMIT_EXCEEDED",
                    f"This PDF has more than {self.max_page_count} pages.",
                )

            pages: List[Dict[str, Any]] = []
            scanned_pages = 0
            for index in range(document.page_count):
                page = document[index]
                structure = extract_page_structure(page, index + 1)
                if not structure["spans"] and structure["images"]:
                    scanned_pages += 1
                pages.append(structure)

            return {
                "document_id": document_id,
                "page_count": document.page_count,
                "is_encrypted": False,
                "is_scanned": scanned_pages == document.page_count and document.page_count > 0,
                "pages": pages,
            }

