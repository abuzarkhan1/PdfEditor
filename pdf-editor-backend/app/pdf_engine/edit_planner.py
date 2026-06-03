from __future__ import annotations

from typing import Any, Dict


class EditPlanner:
    def plan_replace_text(self, span: Dict[str, Any], replacement_text: str) -> Dict[str, Any]:
        original_width = max(float(span["bbox"][2]) - float(span["bbox"][0]), 1)
        font_size = float(span["font"].get("size", 12) or 12)
        if span.get("source") == "ocr":
            original_text = span.get("text") or span.get("old_text") or ""
            estimated_width = original_width * max(len(replacement_text), 1) / max(len(original_text), 1) if original_text else len(replacement_text) * font_size * 0.52
            confidence = float(span.get("confidence") or 0)
            return {
                "strategy": "ocr_image_reconstruction",
                "label": "Review recommended" if confidence < 0.65 or estimated_width > original_width * 1.8 else "Smart edit",
                "estimated_width": round(estimated_width, 2),
                "original_width": round(original_width, 2),
            }

        original_text = span.get("text") or span.get("old_text") or ""
        if original_text:
            estimated_width = original_width * max(len(replacement_text), 1) / max(len(original_text), 1)
        else:
            estimated_width = len(replacement_text) * font_size * 0.52
        strategy = "intelligent_replacement_layer"
        label = "Smart edit"

        if estimated_width <= original_width * 1.12 and not span["font"].get("is_subset"):
            strategy = "true_content_stream_rewrite"
            label = "Exact edit"

        if estimated_width > original_width * 1.8:
            label = "Review recommended"

        return {
            "strategy": strategy,
            "label": label,
            "estimated_width": round(estimated_width, 2),
            "original_width": round(original_width, 2),
        }
