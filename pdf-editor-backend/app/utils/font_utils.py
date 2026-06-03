from __future__ import annotations

import re


SUBSET_PREFIX = re.compile(r"^[A-Z]{6}\+")


def normalize_font_name(name: str) -> str:
    cleaned = SUBSET_PREFIX.sub("", name or "").replace("-", " ").replace("_", " ").strip()
    if not cleaned:
        return "Unknown fallback"
    return " ".join(cleaned.split())


def detect_weight(name: str, flags: int = 0) -> str:
    lowered = (name or "").lower()
    if "bold" in lowered or flags & 16:
        return "bold"
    return "regular"


def detect_style(name: str, flags: int = 0) -> str:
    lowered = (name or "").lower()
    if "italic" in lowered or "oblique" in lowered or flags & 2:
        return "italic"
    return "normal"


def base14_font_for(name: str) -> str:
    lowered = (name or "").lower()
    if "courier" in lowered or "mono" in lowered:
        return "cour"
    if "times" in lowered or "serif" in lowered:
        return "tiro"
    return "helv"

