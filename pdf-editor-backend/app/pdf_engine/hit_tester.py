from __future__ import annotations

from math import sqrt
from typing import Any, Dict, Iterable, List, Optional

from app.utils.coordinates import screen_to_page_coordinates


class HitTester:
    def hit_test(
        self,
        page_structure: Dict[str, Any],
        x: float,
        y: float,
        zoom: float = 1,
        coordinates: str = "page",
        selection_mode: str = "span",
    ) -> Dict[str, Any]:
        if coordinates == "screen":
            converted = screen_to_page_coordinates(x, y, zoom)
            x = converted["x"]
            y = converted["y"]

        elements = list(self._elements(page_structure, selection_mode))
        exact = [element for element in elements if self._contains(element["bbox"], x, y)]
        if exact:
            return self._response(exact[0], 0.99, selection_mode)

        nearest = self._nearest(elements, x, y)
        if nearest is None:
            return {"selected": False, "confidence": 0}

        element, distance = nearest
        tolerance = max(float(element.get("font", {}).get("size", 12)) * 2.5, 24)
        if distance > tolerance:
            return {"selected": False, "confidence": 0}

        confidence = max(0.35, 1 - distance / tolerance)
        return self._response(element, round(confidence, 3), selection_mode)

    def find_span(self, page_structure: Dict[str, Any], span_id: str) -> Optional[Dict[str, Any]]:
        for mode in ("span", "word", "line", "block"):
            for element in self._elements(page_structure, mode):
                if element["id"] == span_id:
                    return element
        return None

    @staticmethod
    def _spans(page_structure: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        if "spans" in page_structure:
            yield from page_structure["spans"]
            return
        for block in page_structure.get("blocks", []):
            for line in block.get("lines", []):
                yield from line.get("spans", [])

    def _elements(self, page_structure: Dict[str, Any], selection_mode: str) -> Iterable[Dict[str, Any]]:
        if selection_mode == "word":
            words = page_structure.get("words") or []
            if words:
                yield from words
                return
            yielded = False
            for block in page_structure.get("blocks", []):
                for line in block.get("lines", []):
                    for word in line.get("words", []):
                        yielded = True
                        yield word
            if yielded:
                return
            for span in self._spans(page_structure):
                yield from self._approximate_words(span)
            return

        if selection_mode == "line":
            for block in page_structure.get("blocks", []):
                for line in block.get("lines", []):
                    yield self._with_line_defaults(line)
            return

        if selection_mode == "block":
            for block in page_structure.get("blocks", []):
                if block.get("type") == "text":
                    yield self._with_block_defaults(block)
            return

        yield from self._spans(page_structure)

    @staticmethod
    def _with_line_defaults(line: Dict[str, Any]) -> Dict[str, Any]:
        if line.get("font"):
            return line
        spans = line.get("spans", [])
        if not spans:
            return line
        enriched = dict(line)
        enriched["text"] = enriched.get("text") or " ".join(span.get("text", "") for span in spans).strip()
        enriched["font"] = spans[0].get("font", {})
        enriched["color"] = spans[0].get("color", "#000000")
        enriched["baseline"] = spans[-1].get("baseline", enriched["bbox"][3])
        enriched["confidence"] = min(float(span.get("confidence", 1)) for span in spans)
        return enriched

    def _with_block_defaults(self, block: Dict[str, Any]) -> Dict[str, Any]:
        if block.get("font"):
            return block
        lines = [self._with_line_defaults(line) for line in block.get("lines", [])]
        if not lines:
            return block
        enriched = dict(block)
        enriched["text"] = enriched.get("text") or "\n".join(line.get("text", "") for line in lines).strip()
        enriched["font"] = lines[0].get("font", {})
        enriched["color"] = lines[0].get("color", "#000000")
        enriched["baseline"] = lines[-1].get("baseline", enriched["bbox"][3])
        enriched["confidence"] = min(float(line.get("confidence", 1)) for line in lines)
        return enriched

    @staticmethod
    def _approximate_words(span: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        words = span.get("text", "").split()
        if not words:
            return
        x0, y0, x1, y1 = [float(value) for value in span["bbox"]]
        total_chars = sum(len(word) for word in words)
        gap = max((x1 - x0) * 0.02, 1.0)
        usable_width = max((x1 - x0) - gap * max(len(words) - 1, 0), 1.0)
        cursor = x0
        for index, word in enumerate(words):
            width = usable_width * len(word) / max(total_chars, 1)
            yield {
                "id": f"{span['id']}_w{index}",
                "text": word,
                "bbox": [round(cursor, 3), round(y0, 3), round(cursor + width, 3), round(y1, 3)],
                "font": span.get("font", {}),
                "color": span.get("color", "#000000"),
                "baseline": span.get("baseline", y1),
                "confidence": span.get("confidence", 0.75),
                "source": span.get("source", "pdf"),
                "parent_span_id": span["id"],
            }
            cursor += width + gap

    @staticmethod
    def _contains(bbox: List[float], x: float, y: float) -> bool:
        x0, y0, x1, y1 = bbox
        return x0 <= x <= x1 and y0 <= y <= y1

    @staticmethod
    def _nearest(spans: List[Dict[str, Any]], x: float, y: float):
        best = None
        for span in spans:
            x0, y0, x1, y1 = span["bbox"]
            nearest_x = min(max(x, x0), x1)
            nearest_y = min(max(y, y0), y1)
            distance = sqrt((x - nearest_x) ** 2 + (y - nearest_y) ** 2)
            if best is None or distance < best[1]:
                best = (span, distance)
        return best

    @staticmethod
    def _response(span: Dict[str, Any], confidence: float, selection_mode: str) -> Dict[str, Any]:
        font = span.get("font", {})
        return {
            "selected": True,
            "span_id": span["id"],
            "selection_id": span["id"],
            "selection_type": selection_mode,
            "text": span["text"],
            "bbox": span["bbox"],
            "font": font.get("normalized_name", "Unknown fallback"),
            "font_size": font.get("size", 12),
            "font_weight": font.get("weight", "regular"),
            "font_style": font.get("style", "normal"),
            "color": span.get("color", "#000000"),
            "baseline": span.get("baseline", span["bbox"][3]),
            "confidence": confidence,
            "source": span.get("source", "pdf"),
            "ocr": span.get("ocr"),
        }
