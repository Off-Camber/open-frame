"""Decide whether a saved control is still where a click would land.

Crops stay in memory. Without Pillow the pixel check fails closed, so a click
is refused rather than sent on an unverified control.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openframe.types import Frame

STALE_PIXEL_THRESHOLD = 0.06


def region_changed(
    before_path: str | Path,
    before_box: tuple[float, float, float, float],
    after_path: str | Path,
    after_box: tuple[float, float, float, float],
    *,
    threshold: float = STALE_PIXEL_THRESHOLD,
) -> bool:
    """Return whether the mean absolute difference of two crops exceeds ``threshold``.

    Boxes are pixel rectangles ``(x, y, width, height)``. The second crop is
    resized to the first when rounding makes the sizes differ. Nothing is written.
    """
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return True
    try:
        before = _crop(Image.open(before_path), before_box)
        after = _crop(Image.open(after_path), after_box)
        if before is None or after is None:
            return True
        if before.size != after.size:
            after = after.resize(before.size)
        return _diff_ratio(before, after, ImageChops) > threshold
    except (OSError, ValueError):
        return True


def point_inside(frame: Frame, x: float, y: float) -> bool:
    """Return whether a logical point lies inside the frame's logical rect, edges included."""
    scale = frame.scale_factor if frame.scale_factor > 0 else 1.0
    left = frame.origin_x
    top = frame.origin_y
    return left <= x <= left + frame.width / scale and top <= y <= top + frame.height / scale


def _crop(image: Any, box: tuple[float, float, float, float]) -> Any:
    left, top, width, height = box
    x0 = round(left)
    y0 = round(top)
    x1 = round(left + width)
    y1 = round(top + height)
    if x1 <= x0 or y1 <= y0:
        return None
    return image.crop((x0, y0, x1, y1)).convert("RGB")


def _diff_ratio(before: Any, after: Any, image_chops: Any) -> float:
    diff = image_chops.difference(before, after)
    histogram = diff.histogram()
    max_total = before.size[0] * before.size[1] * 3 * 255
    total = 0
    for idx, count in enumerate(histogram):
        total += (idx % 256) * count
    if max_total <= 0:
        return 0.0
    return float(total) / float(max_total)
