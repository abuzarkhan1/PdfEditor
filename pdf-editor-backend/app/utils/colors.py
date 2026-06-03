from __future__ import annotations

from typing import Tuple


def int_to_hex(value: int) -> str:
    return f"#{value & 0xFFFFFF:06x}"


def hex_to_rgb_tuple(value: str) -> Tuple[float, float, float]:
    color = value.strip().lstrip("#")
    if len(color) == 3:
        color = "".join(part * 2 for part in color)
    if len(color) != 6:
        return (0, 0, 0)
    red = int(color[0:2], 16) / 255
    green = int(color[2:4], 16) / 255
    blue = int(color[4:6], 16) / 255
    return (red, green, blue)


def rgb_tuple_to_hex(rgb: Tuple[int, int, int]) -> str:
    red, green, blue = rgb
    return f"#{red:02x}{green:02x}{blue:02x}"

