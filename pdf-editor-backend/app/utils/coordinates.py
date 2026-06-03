from __future__ import annotations

from typing import Dict


def screen_to_page_coordinates(x: float, y: float, zoom: float = 1) -> Dict[str, float]:
    safe_zoom = zoom or 1
    return {"x": x / safe_zoom, "y": y / safe_zoom}


def page_to_screen_coordinates(x: float, y: float, zoom: float = 1) -> Dict[str, float]:
    safe_zoom = zoom or 1
    return {"x": x * safe_zoom, "y": y * safe_zoom}

