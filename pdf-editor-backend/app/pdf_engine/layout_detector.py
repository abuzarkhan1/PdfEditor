from __future__ import annotations


class LayoutDetector:
    def alignment_for_bbox(self, page_width: float, bbox):
        x0, _, x1, _ = bbox
        center = (x0 + x1) / 2
        if center < page_width * 0.38:
            return "left"
        if center > page_width * 0.62:
            return "right"
        return "center"

