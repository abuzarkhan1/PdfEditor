from __future__ import annotations

import csv
import io
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple


class OcrProcessor:
    def __init__(self, settings) -> None:
        self.settings = settings

    def available(self) -> bool:
        if not getattr(self.settings, "ocr_enabled", True):
            return False
        if not shutil.which(getattr(self.settings, "tesseract_cmd", "tesseract")):
            return False
        try:
            import pytesseract  # noqa: F401
            from PIL import Image  # noqa: F401
        except Exception:
            return False
        return True

    def process_page(self, image_path: Path, page_structure: Dict[str, Any]) -> Dict[str, Any]:
        image_size = self._image_size(image_path)
        tsv = self.run_tesseract(image_path)
        spans = self.parse_tsv(tsv, page_structure, image_size)
        confidence = round(sum(span["confidence"] for span in spans) / len(spans), 3) if spans else 0
        structure = dict(page_structure)
        structure["spans"] = spans
        structure["blocks"] = self._blocks_from_spans(structure["page_number"], spans)
        structure["fonts"] = [self._ocr_font(self._average_font_size(spans))] if spans else []
        structure["ocr"] = {
            "status": "ready",
            "engine": "tesseract",
            "confidence": confidence,
            "word_count": len(spans),
            "ran_at": datetime.now(timezone.utc).isoformat(),
        }
        return structure

    def run_tesseract(self, image_path: Path) -> str:
        from PIL import Image
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = getattr(self.settings, "tesseract_cmd", "tesseract")
        with Image.open(image_path) as image:
            return pytesseract.image_to_data(image, output_type=pytesseract.Output.STRING)

    def parse_tsv(
        self,
        tsv: str,
        page_structure: Dict[str, Any],
        image_size: Tuple[int, int],
    ) -> List[Dict[str, Any]]:
        image_width, image_height = image_size
        page_width = max(float(page_structure.get("width", image_width)), 1)
        page_height = max(float(page_structure.get("height", image_height)), 1)
        scale_x = page_width / max(image_width, 1)
        scale_y = page_height / max(image_height, 1)
        min_confidence = float(getattr(self.settings, "ocr_min_confidence", 45))
        page_number = int(page_structure.get("page_number", 1))

        spans: List[Dict[str, Any]] = []
        reader = csv.DictReader(io.StringIO(tsv), delimiter="\t")
        for row in reader:
            text = (row.get("text") or "").strip()
            confidence = self._confidence(row.get("conf"))
            if not text or confidence < min_confidence:
                continue

            left = self._number(row.get("left"))
            top = self._number(row.get("top"))
            width = self._number(row.get("width"))
            height = self._number(row.get("height"))
            if width <= 0 or height <= 0:
                continue

            x0 = left * scale_x
            y0 = top * scale_y
            x1 = (left + width) * scale_x
            y1 = (top + height) * scale_y
            font_size = max((y1 - y0) * 0.92, 6)
            span_index = len(spans)
            spans.append(
                {
                    "id": f"ocr_p{page_number}_w{span_index}",
                    "text": text,
                    "bbox": [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)],
                    "font": self._ocr_font(font_size),
                    "color": "#111111",
                    "baseline": round(y1, 3),
                    "confidence": round(confidence / 100, 3),
                    "source": "ocr",
                    "ocr": {
                        "block_num": self._int(row.get("block_num")),
                        "par_num": self._int(row.get("par_num")),
                        "line_num": self._int(row.get("line_num")),
                        "word_num": self._int(row.get("word_num")),
                        "raw_confidence": confidence,
                    },
                }
            )
        return spans

    @staticmethod
    def _image_size(image_path: Path) -> Tuple[int, int]:
        from PIL import Image

        with Image.open(image_path) as image:
            return image.size

    @staticmethod
    def _ocr_font(size: float) -> Dict[str, Any]:
        return {
            "internal_name": "OCR",
            "normalized_name": "OCR fallback",
            "size": round(float(size), 3),
            "weight": "regular",
            "style": "normal",
            "is_embedded": False,
            "is_subset": False,
            "match_confidence": 0.7,
        }

    @classmethod
    def _blocks_from_spans(cls, page_number: int, spans: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        grouped: Dict[tuple[int, int, int], List[Dict[str, Any]]] = {}
        for span in spans:
            ocr = span.get("ocr", {})
            key = (int(ocr.get("block_num", 0)), int(ocr.get("par_num", 0)), int(ocr.get("line_num", 0)))
            grouped.setdefault(key, []).append(span)

        blocks_by_key: Dict[int, List[Dict[str, Any]]] = {}
        for (block_num, _par_num, _line_num), line_spans in grouped.items():
            blocks_by_key.setdefault(block_num, []).append(
                {
                    "id": f"ocr_p{page_number}_b{block_num}_l{len(blocks_by_key.get(block_num, []))}",
                    "bbox": cls._union_bbox([span["bbox"] for span in line_spans]),
                    "spans": line_spans,
                }
            )

        blocks: List[Dict[str, Any]] = []
        for block_num, lines in sorted(blocks_by_key.items()):
            blocks.append(
                {
                    "id": f"ocr_p{page_number}_b{block_num}",
                    "type": "ocr_text",
                    "bbox": cls._union_bbox([line["bbox"] for line in lines]),
                    "lines": lines,
                }
            )
        return blocks

    @staticmethod
    def _union_bbox(boxes: List[List[float]]) -> List[float]:
        return [
            round(min(box[0] for box in boxes), 3),
            round(min(box[1] for box in boxes), 3),
            round(max(box[2] for box in boxes), 3),
            round(max(box[3] for box in boxes), 3),
        ]

    @staticmethod
    def _average_font_size(spans: List[Dict[str, Any]]) -> float:
        if not spans:
            return 12
        return sum(float(span["font"].get("size", 12) or 12) for span in spans) / len(spans)

    @staticmethod
    def _confidence(value: Any) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return -1

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _int(value: Any) -> int:
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return 0
