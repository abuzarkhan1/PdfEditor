from __future__ import annotations

from typing import Any, Dict, List


class QualityChecker:
    def check_operation(self, operation: Dict[str, Any]) -> Dict[str, Any]:
        operation_type = operation.get("operation_type")
        if operation_type in {"highlight", "redact", "add_image"}:
            warnings = []
            if operation_type == "redact":
                warnings.append("Redacted text will be permanently removed from the exported PDF.")
            return {
                "font_match": "exact",
                "layout_risk": "low",
                "background_match": "clean",
                "text_overflow": False,
                "style_score": 0.98,
                "warnings": warnings,
                "ocr_confidence": None,
            }

        target = operation["target"]
        replacement = operation["replacement"]
        bbox = target["bbox"]
        width = max(float(bbox[2]) - float(bbox[0]), 1)
        font_size = float(replacement.get("font_size", 12) or 12)
        rough_replacement_width = len(replacement.get("text", "")) * font_size * 0.52
        overflow_ratio = rough_replacement_width / width

        warnings: List[str] = []
        layout_risk = "low"
        source = target.get("source")
        confidence = float(target.get("confidence") or 1)
        if overflow_ratio > 1.25:
            layout_risk = "medium"
            warnings.append("Your new text is longer than the original space.")
        if overflow_ratio > 1.8:
            layout_risk = "high"
        if source == "ocr" and confidence < 0.65:
            layout_risk = "medium" if layout_risk == "low" else layout_risk
            warnings.append("OCR confidence is low, so review this replacement before exporting.")

        font_name = replacement.get("font", "")
        font_match = "fallback" if "unknown" in font_name.lower() else "exact"
        if font_match == "fallback":
            warnings.append("Exact font was not available, so we used the closest matching font.")

        style_score = 0.96
        if layout_risk == "medium":
            style_score = 0.82
        if layout_risk == "high":
            style_score = 0.68
        if font_match == "fallback":
            style_score -= 0.08
        if source == "ocr":
            style_score -= 0.08
        if source == "ocr" and confidence < 0.65:
            style_score -= 0.1

        return {
            "font_match": font_match,
            "layout_risk": layout_risk,
            "background_match": "clean",
            "text_overflow": overflow_ratio > 1.25,
            "style_score": round(max(style_score, 0.1), 2),
            "warnings": warnings,
            "ocr_confidence": confidence if source == "ocr" else None,
        }

    def preview_document(self, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        active_operations = [operation for operation in operations if operation.get("status") == "active"]
        operation_quality = [self.check_operation(operation) for operation in active_operations]
        warnings = []
        for quality in operation_quality:
            warnings.extend(quality["warnings"])

        worst_risk = "low"
        if any(quality["layout_risk"] == "high" for quality in operation_quality):
            worst_risk = "high"
        elif any(quality["layout_risk"] == "medium" for quality in operation_quality):
            worst_risk = "medium"

        score = 0.98 if not operation_quality else min(quality["style_score"] for quality in operation_quality)
        return {
            "status": "Excellent" if score >= 0.9 and not warnings else "Good, review recommended",
            "score": round(score, 2),
            "font_match": "exact" if not any(q["font_match"] == "fallback" for q in operation_quality) else "fallback",
            "layout_risk": worst_risk,
            "background_match": "clean",
            "text_overflow": any(q["text_overflow"] for q in operation_quality),
            "warnings": sorted(set(warnings)),
        }
