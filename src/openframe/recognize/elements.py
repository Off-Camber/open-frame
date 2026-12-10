"""Merge accessibility and OCR controls into one numbered list.

This module only combines lists it is given. It does not capture, query
accessibility, or run OCR.
"""

from __future__ import annotations

from typing import Any

from openframe.types import Frame

MAX_ELEMENTS = 150

CONTAINER_ROLES = frozenset(
    {
        "AXGroup",
        "AXWindow",
        "AXScrollArea",
        "AXSplitGroup",
        "AXToolbar",
        "AXList",
        "AXTable",
        "AXOutline",
        "AXLayoutArea",
        "AXWebArea",
    }
)


def merge_elements(
    accessibility: list[dict[str, Any]],
    ocr: list[dict[str, Any]],
    frame: Frame,
) -> tuple[list[dict[str, Any]], int]:
    """Return the visible numbered controls and how many the cap cut off."""
    rect = _frame_rect(frame)
    visible_accessibility = _visible_items(accessibility, rect, skip_containers=True)
    visible_ocr = _visible_items(ocr, rect, skip_containers=False)
    owner = _ocr_owner(visible_accessibility, visible_ocr)

    merged: list[dict[str, Any]] = []
    for index, (item, box) in enumerate(visible_accessibility):
        contained = [ocr_index for ocr_index, target in owner.items() if target == index]
        if contained:
            label = str(item.get("label") or "").strip()
            if not label:
                chosen = min(contained, key=lambda ocr_index: _sort_key(visible_ocr[ocr_index][1]))
                label = str(visible_ocr[chosen][0].get("text") or "").strip()
            merged.append(_from_accessibility(item, box, source="both", label=label))
        else:
            merged.append(
                _from_accessibility(
                    item, box, source="accessibility", label=str(item.get("label") or "").strip()
                )
            )

    for index, (item, box) in enumerate(visible_ocr):
        if index in owner:
            continue
        merged.append(_from_ocr(item, box))

    merged.sort(key=lambda entry: _sort_key(_box(entry) or (0.0, 0.0, 0.0, 0.0)))
    for number, entry in enumerate(merged, start=1):
        entry["id"] = number
    cut = max(0, len(merged) - MAX_ELEMENTS)
    return merged[:MAX_ELEMENTS], cut


def _visible_items(
    items: list[dict[str, Any]],
    rect: tuple[float, float, float, float],
    *,
    skip_containers: bool,
) -> list[tuple[dict[str, Any], tuple[float, float, float, float]]]:
    visible: list[tuple[dict[str, Any], tuple[float, float, float, float]]] = []
    for item in items:
        box = _box(item)
        if box is None or not _visible(box, rect):
            continue
        if skip_containers and _is_container(item):
            continue
        visible.append((item, box))
    return visible


def _ocr_owner(
    accessibility: list[tuple[dict[str, Any], tuple[float, float, float, float]]],
    ocr: list[tuple[dict[str, Any], tuple[float, float, float, float]]],
) -> dict[int, int]:
    """Map each OCR control to the smallest accessibility box that contains its centre."""
    owner: dict[int, int] = {}
    for ocr_index, (_, ocr_box) in enumerate(ocr):
        containers = [
            (index, box)
            for index, (_, box) in enumerate(accessibility)
            if _centre_inside(box, ocr_box)
        ]
        if not containers:
            continue
        chosen = min(
            containers,
            key=lambda pair: (pair[1][2] * pair[1][3], pair[1][1], pair[1][0], pair[0]),
        )[0]
        owner[ocr_index] = chosen
    return owner


def _from_accessibility(
    item: dict[str, Any], box: tuple[float, float, float, float], *, source: str, label: str
) -> dict[str, Any]:
    return {
        "id": 0,
        "source": source,
        "role": str(item.get("role") or ""),
        "label": label,
        "value": item.get("value"),
        "bounds": _bounds_dict(item, box),
        "enabled": item.get("enabled") is True,
        "focused": item.get("focused") is True,
    }


def _from_ocr(item: dict[str, Any], box: tuple[float, float, float, float]) -> dict[str, Any]:
    return {
        "id": 0,
        "source": "ocr",
        "role": "text",
        "label": str(item.get("text") or "").strip(),
        "value": None,
        "bounds": _bounds_dict(item, box),
        "enabled": True,
        "focused": False,
    }


def _bounds_dict(item: dict[str, Any], box: tuple[float, float, float, float]) -> dict[str, float]:
    raw = item.get("bounds")
    if isinstance(raw, dict):
        return {
            "x": raw.get("x", box[0]),
            "y": raw.get("y", box[1]),
            "width": raw.get("width", box[2]),
            "height": raw.get("height", box[3]),
        }
    return {"x": box[0], "y": box[1], "width": box[2], "height": box[3]}


def _is_container(item: dict[str, Any]) -> bool:
    return str(item.get("role") or "") in CONTAINER_ROLES


def _frame_rect(frame: Frame) -> tuple[float, float, float, float]:
    scale = frame.scale_factor if frame.scale_factor > 0 else 1.0
    return (frame.origin_x, frame.origin_y, frame.width / scale, frame.height / scale)


def _box(item: dict[str, Any]) -> tuple[float, float, float, float] | None:
    bounds = item.get("bounds")
    if not isinstance(bounds, dict):
        return None
    try:
        return (
            float(bounds["x"]),
            float(bounds["y"]),
            float(bounds["width"]),
            float(bounds["height"]),
        )
    except (KeyError, TypeError, ValueError):
        return None


def _visible(
    box: tuple[float, float, float, float], rect: tuple[float, float, float, float]
) -> bool:
    x, y, width, height = box
    if width <= 0 or height <= 0:
        return False
    left, top, rect_width, rect_height = rect
    return x < left + rect_width and x + width > left and y < top + rect_height and y + height > top


def _centre_inside(
    outer: tuple[float, float, float, float], inner: tuple[float, float, float, float]
) -> bool:
    left, top, width, height = outer
    ix, iy, iwidth, iheight = inner
    centre_x = ix + iwidth / 2
    centre_y = iy + iheight / 2
    return left <= centre_x <= left + width and top <= centre_y <= top + height


def _sort_key(box: tuple[float, float, float, float]) -> tuple[float, float]:
    return (box[1], box[0])
