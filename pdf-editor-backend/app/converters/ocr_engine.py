from __future__ import annotations

import csv
import json
import shutil
from io import BytesIO
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import fitz
from PIL import Image, ImageSequence, UnidentifiedImageError

from app.config import Settings
from app.converters.image_engine import ConversionOutput
from app.converters.registry import normalize_format
from app.core.exceptions import AppError


OCR_MIME_TYPES = {
    "txt": "text/plain; charset=utf-8",
    "csv": "text/csv; charset=utf-8",
    "json": "application/json",
    "pdf": "application/pdf",
}


class OcrConversionEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        source_name: str,
        source_format: str,
        target_format: str,
        settings: Dict,
    ) -> List[ConversionOutput]:
        if not self._available():
            raise AppError("OCR_NOT_AVAILABLE", "OCR is not available on this worker. Install Tesseract to use OCR conversion.", "conversion_error", 503)

        source_format = normalize_format(source_format)
        target_format = normalize_format(target_format)
        output_dir.mkdir(parents=True, exist_ok=True)
        pages = list(self._source_images(source_path, source_format, settings))
        if not pages:
            raise AppError("CORRUPTED_FILE", "No pages or frames could be read for OCR.", "conversion_error", 400)

        if target_format == "searchable_pdf":
            return [self._write_searchable_pdf(pages, output_dir, source_name, settings)]

        records = []
        for page_number, image in pages:
            records.extend(self._ocr_words(image, page_number, settings))
        warnings = self._warnings(records)

        if target_format == "ocr_txt":
            output_path = output_dir / f"{source_name}.txt"
            output_path.write_text(self._records_to_text(records), encoding="utf-8")
            return [self._output(output_path, "txt", warnings)]
        if target_format == "ocr_csv":
            output_path = output_dir / f"{source_name}.csv"
            self._write_records_csv(output_path, records)
            return [self._output(output_path, "csv", warnings)]
        if target_format == "ocr_json":
            output_path = output_dir / f"{source_name}.json"
            output_path.write_text(json.dumps({"engine": "tesseract", "pages": self._records_to_json(records)}, indent=2), encoding="utf-8")
            return [self._output(output_path, "json", warnings)]

        raise AppError("UNSUPPORTED_CONVERSION", "This OCR output format is not supported yet.", "conversion_error", 400)

    def _available(self) -> bool:
        if not self.settings.ocr_enabled:
            return False
        if not shutil.which(self.settings.tesseract_cmd):
            return False
        try:
            import pytesseract  # noqa: F401
        except Exception:
            return False
        return True

    def _source_images(self, source_path: Path, source_format: str, settings: Dict) -> Iterable[tuple[int, Image.Image]]:
        if source_format == "pdf":
            yield from self._pdf_images(source_path, settings)
            return

        try:
            with Image.open(source_path) as source:
                for index, frame in enumerate(ImageSequence.Iterator(source), start=1):
                    yield index, frame.convert("RGB")
        except UnidentifiedImageError as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this image. It may be damaged.", "conversion_error", 400) from exc

    def _pdf_images(self, source_path: Path, settings: Dict) -> Iterable[tuple[int, Image.Image]]:
        try:
            document = fitz.open(source_path)
        except Exception as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this PDF. It may be damaged.", "conversion_error", 400) from exc

        if document.is_encrypted:
            password = str(settings.get("password") or "")
            if not password or not document.authenticate(password):
                document.close()
                raise AppError("PASSWORD_REQUIRED", "This PDF is password-protected. Enter the password to continue.", "conversion_error", 400)

        try:
            dpi = int(settings.get("dpi") or self.settings.converter_default_dpi)
            zoom = max(dpi, 72) / 72
            matrix = fitz.Matrix(zoom, zoom)
            for page_number in self._page_numbers(document.page_count, settings.get("page_range")):
                pixmap = document.load_page(page_number - 1).get_pixmap(matrix=matrix, alpha=False)
                yield page_number, Image.open(BytesIO(pixmap.tobytes("png"))).convert("RGB")
        finally:
            document.close()

    def _ocr_words(self, image: Image.Image, page_number: int, settings: Dict) -> List[Dict]:
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = self.settings.tesseract_cmd
        language = str(settings.get("ocr_language") or "eng")
        data = pytesseract.image_to_data(image, lang=language, output_type=pytesseract.Output.DICT)
        min_confidence = float(self.settings.ocr_min_confidence)
        words: List[Dict] = []
        for index, text in enumerate(data.get("text", [])):
            text = str(text or "").strip()
            confidence = self._number(data.get("conf", [])[index] if index < len(data.get("conf", [])) else -1)
            if not text or confidence < min_confidence:
                continue
            words.append(
                {
                    "page": page_number,
                    "block": self._int_at(data, "block_num", index),
                    "paragraph": self._int_at(data, "par_num", index),
                    "line": self._int_at(data, "line_num", index),
                    "word": self._int_at(data, "word_num", index),
                    "text": text,
                    "confidence": round(confidence / 100, 3),
                    "bbox": {
                        "left": self._int_at(data, "left", index),
                        "top": self._int_at(data, "top", index),
                        "width": self._int_at(data, "width", index),
                        "height": self._int_at(data, "height", index),
                    },
                }
            )
        return words

    def _write_searchable_pdf(self, pages: List[tuple[int, Image.Image]], output_dir: Path, source_name: str, settings: Dict) -> ConversionOutput:
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = self.settings.tesseract_cmd
        language = str(settings.get("ocr_language") or "eng")
        output_path = output_dir / f"{source_name}.pdf"
        merged = fitz.open()
        for _, image in pages:
            pdf_bytes = pytesseract.image_to_pdf_or_hocr(image, lang=language, extension="pdf")
            with fitz.open(stream=pdf_bytes, filetype="pdf") as page_pdf:
                merged.insert_pdf(page_pdf)
        merged.save(output_path, garbage=4, deflate=True)
        merged.close()
        return self._output(output_path, "pdf", ["Searchable PDF was generated with an OCR text layer."])

    def _records_to_text(self, records: List[Dict]) -> str:
        if not records:
            return ""
        chunks = []
        current_page = None
        current_line = None
        line_words: List[str] = []
        for record in records:
            line_key = (record["page"], record["block"], record["paragraph"], record["line"])
            if current_page != record["page"]:
                if line_words:
                    chunks.append(" ".join(line_words))
                    line_words = []
                if chunks:
                    chunks.append("")
                chunks.append(f"--- Page {record['page']} ---")
                current_page = record["page"]
                current_line = line_key
            elif current_line != line_key:
                chunks.append(" ".join(line_words))
                line_words = []
                current_line = line_key
            line_words.append(record["text"])
        if line_words:
            chunks.append(" ".join(line_words))
        return "\n".join(chunks).strip() + "\n"

    def _write_records_csv(self, output_path: Path, records: List[Dict]) -> None:
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["page", "block", "paragraph", "line", "word", "text", "confidence", "left", "top", "width", "height"])
            for record in records:
                bbox = record["bbox"]
                writer.writerow(
                    [
                        record["page"],
                        record["block"],
                        record["paragraph"],
                        record["line"],
                        record["word"],
                        record["text"],
                        record["confidence"],
                        bbox["left"],
                        bbox["top"],
                        bbox["width"],
                        bbox["height"],
                    ]
                )

    def _records_to_json(self, records: List[Dict]) -> List[Dict]:
        pages: Dict[int, List[Dict]] = {}
        for record in records:
            pages.setdefault(int(record["page"]), []).append(record)
        return [{"page": page, "words": words} for page, words in sorted(pages.items())]

    def _warnings(self, records: List[Dict]) -> List[str]:
        if not records:
            return ["No OCR text was detected."]
        average = sum(float(record["confidence"]) for record in records) / len(records)
        warnings = [f"OCR average confidence: {average:.2f}."]
        if average < 0.72:
            warnings.append("Review recommended because OCR confidence is low.")
        return warnings

    def _output(self, output_path: Path, extension: str, warnings: List[str]) -> ConversionOutput:
        return ConversionOutput(
            path=output_path,
            file_name=output_path.name,
            mime_type=OCR_MIME_TYPES[extension],
            extension=extension,
            warnings=warnings,
        )

    def _page_numbers(self, page_count: int, page_range: str | None) -> Sequence[int]:
        if not page_range:
            return list(range(1, page_count + 1))
        selected = set()
        try:
            for part in str(page_range).split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    start_raw, end_raw = part.split("-", 1)
                    start, end = int(start_raw), int(end_raw)
                    if start > end:
                        start, end = end, start
                    selected.update(range(start, end + 1))
                else:
                    selected.add(int(part))
        except ValueError as exc:
            raise AppError("INVALID_PAGE_RANGE", "Enter a valid page range such as 1-3 or 1,3,5.", "conversion_error", 400) from exc
        page_numbers = [number for number in sorted(selected) if 1 <= number <= page_count]
        if not page_numbers:
            raise AppError("INVALID_PAGE_RANGE", "The selected page range is outside this PDF.", "conversion_error", 400)
        return page_numbers

    @staticmethod
    def _int_at(data: Dict, key: str, index: int) -> int:
        values = data.get(key, [])
        value = values[index] if index < len(values) else 0
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _number(value) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return -1
