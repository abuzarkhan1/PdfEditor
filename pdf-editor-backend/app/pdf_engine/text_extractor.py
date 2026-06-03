from __future__ import annotations

from typing import Any, Dict, List

import fitz

from app.pdf_engine.font_detector import detect_font
from app.utils.colors import int_to_hex


def extract_page_structure(page: fitz.Page, page_number: int) -> Dict[str, Any]:
    raw = page.get_text("dict")
    raw_chars = page.get_text("rawdict")
    words_by_line = _words_by_line(page, page_number)
    chars_by_span = _chars_by_span(raw_chars, page_number)
    blocks: List[Dict[str, Any]] = []
    spans_flat: List[Dict[str, Any]] = []
    words_flat: List[Dict[str, Any]] = []
    chars_flat: List[Dict[str, Any]] = []

    for block_index, block in enumerate(raw.get("blocks", [])):
        if block.get("type") != 0:
            continue

        lines: List[Dict[str, Any]] = []
        for line_index, line in enumerate(block.get("lines", [])):
            spans: List[Dict[str, Any]] = []
            for span_index, span in enumerate(line.get("spans", [])):
                text = span.get("text", "")
                if not text:
                    continue

                span_id = f"p{page_number}_b{block_index}_l{line_index}_s{span_index}"
                bbox = [round(float(value), 3) for value in span.get("bbox", [0, 0, 0, 0])]
                origin = span.get("origin", [bbox[0], bbox[3]])
                font = detect_font(span)
                chars = chars_by_span.get((block_index, line_index, span_index), [])
                normalized_span = {
                    "id": span_id,
                    "text": text,
                    "bbox": bbox,
                    "font": font,
                    "color": int_to_hex(int(span.get("color", 0) or 0)),
                    "baseline": round(float(origin[1]), 3),
                    "confidence": 0.98,
                    "chars": chars,
                }
                spans.append(normalized_span)
                spans_flat.append(normalized_span)
                chars_flat.extend(chars)

            if spans:
                words = [
                    _word_with_style(word, spans)
                    for word in words_by_line.get((block_index, line_index), [])
                ]
                words_flat.extend(words)
                lines.append(
                    {
                        "id": f"p{page_number}_b{block_index}_l{line_index}",
                        "bbox": [round(float(value), 3) for value in line.get("bbox", block.get("bbox", [0, 0, 0, 0]))],
                        "text": " ".join(span["text"] for span in spans).strip(),
                        "spans": spans,
                        "words": words,
                        "font": spans[0]["font"],
                        "color": spans[0].get("color", "#000000"),
                        "baseline": spans[-1].get("baseline", spans[-1]["bbox"][3]),
                        "confidence": min(span.get("confidence", 1) for span in spans),
                    }
                )

        if lines:
            blocks.append(
                {
                    "id": f"p{page_number}_b{block_index}",
                    "type": "text",
                    "bbox": [round(float(value), 3) for value in block.get("bbox", [0, 0, 0, 0])],
                    "text": "\n".join(line["text"] for line in lines).strip(),
                    "lines": lines,
                    "font": lines[0]["font"],
                    "color": lines[0].get("color", "#000000"),
                    "baseline": lines[-1].get("baseline", lines[-1]["bbox"][3]),
                    "confidence": min(line.get("confidence", 1) for line in lines),
                }
            )

    return {
        "page_number": page_number,
        "width": round(float(page.rect.width), 3),
        "height": round(float(page.rect.height), 3),
        "rotation": int(page.rotation),
        "blocks": blocks,
        "spans": spans_flat,
        "words": words_flat,
        "chars": chars_flat,
        "fonts": _unique_fonts(spans_flat),
        "images": _extract_images(page),
        "analysis": {
            "text_block_count": len(blocks),
            "line_count": sum(len(block.get("lines", [])) for block in blocks),
            "span_count": len(spans_flat),
            "word_count": len(words_flat),
            "char_count": len(chars_flat),
        },
    }


def _words_by_line(page: fitz.Page, page_number: int) -> Dict[tuple[int, int], List[Dict[str, Any]]]:
    words: Dict[tuple[int, int], List[Dict[str, Any]]] = {}
    for word_tuple in page.get_text("words", sort=True):
        x0, y0, x1, y1, text, block_no, line_no, word_no = word_tuple[:8]
        word = {
            "id": f"p{page_number}_b{int(block_no)}_l{int(line_no)}_w{int(word_no)}",
            "text": text,
            "bbox": [round(float(value), 3) for value in [x0, y0, x1, y1]],
            "confidence": 0.98,
        }
        words.setdefault((int(block_no), int(line_no)), []).append(word)
    return words


def _chars_by_span(raw: Dict[str, Any], page_number: int) -> Dict[tuple[int, int, int], List[Dict[str, Any]]]:
    chars_by_span: Dict[tuple[int, int, int], List[Dict[str, Any]]] = {}
    for block_index, block in enumerate(raw.get("blocks", [])):
        if block.get("type") != 0:
            continue
        for line_index, line in enumerate(block.get("lines", [])):
            for span_index, span in enumerate(line.get("spans", [])):
                chars: List[Dict[str, Any]] = []
                for char_index, char in enumerate(span.get("chars", [])):
                    text = char.get("c", "")
                    if not text:
                        continue
                    chars.append(
                        {
                            "id": f"p{page_number}_b{block_index}_l{line_index}_s{span_index}_c{char_index}",
                            "text": text,
                            "bbox": [round(float(value), 3) for value in char.get("bbox", [0, 0, 0, 0])],
                            "origin": [round(float(value), 3) for value in char.get("origin", [0, 0])],
                        }
                    )
                chars_by_span[(block_index, line_index, span_index)] = chars
    return chars_by_span


def _word_with_style(word: Dict[str, Any], spans: List[Dict[str, Any]]) -> Dict[str, Any]:
    styled = dict(word)
    x0, y0, x1, y1 = word["bbox"]
    center_x = (float(x0) + float(x1)) / 2
    center_y = (float(y0) + float(y1)) / 2
    parent = next((span for span in spans if _contains(span["bbox"], center_x, center_y)), spans[0])
    styled.update(
        {
            "font": parent["font"],
            "color": parent.get("color", "#000000"),
            "baseline": parent.get("baseline", word["bbox"][3]),
            "source": parent.get("source", "pdf"),
            "parent_span_id": parent["id"],
        }
    )
    return styled


def _contains(bbox: List[float], x: float, y: float) -> bool:
    x0, y0, x1, y1 = bbox
    return x0 <= x <= x1 and y0 <= y <= y1


def _unique_fonts(spans: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    fonts: Dict[str, Dict[str, Any]] = {}
    for span in spans:
        font = span["font"]
        key = f"{font['internal_name']}:{font['size']}"
        fonts[key] = font
    return list(fonts.values())


def _extract_images(page: fitz.Page) -> List[Dict[str, Any]]:
    images: List[Dict[str, Any]] = []
    for index, image in enumerate(page.get_images(full=True)):
        images.append(
            {
                "id": f"image_{page.number + 1}_{index}",
                "xref": image[0],
                "width": image[2],
                "height": image[3],
                "colorspace": image[5],
            }
        )
    return images
