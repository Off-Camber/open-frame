"""Merged element lists. These tests pass lists in and do not call macOS or Tesseract."""

from __future__ import annotations

from openframe.recognize.elements import MAX_ELEMENTS, merge_elements
from openframe.types import Frame


def _frame() -> Frame:
    return Frame(width=400, height=200, scale_factor=2.0, source="window:1", origin_x=0, origin_y=0)


def _accessibility(
    *,
    role: str = "AXButton",
    label: str = "Post payment",
    x: int = 10,
    y: int = 20,
    width: int = 80,
    height: int = 30,
    value: str | None = None,
    enabled: bool = True,
    focused: bool = False,
) -> dict[str, object]:
    return {
        "role": role,
        "label": label,
        "value": value,
        "bounds": {"x": x, "y": y, "width": width, "height": height},
        "enabled": enabled,
        "focused": focused,
    }


def _ocr(text: str, x: float, y: float, width: float = 40, height: float = 16) -> dict[str, object]:
    return {"text": text, "bounds": {"x": x, "y": y, "width": width, "height": height}}


def test_ocr_label_inside_a_button_becomes_one_both_entry() -> None:
    elements, cut = merge_elements(
        [_accessibility(label="Post payment", value="ready", focused=True)],
        [_ocr("Post", 20, 24), _ocr("elsewhere", 140, 20)],
        _frame(),
    )

    both = [item for item in elements if item["source"] == "both"]
    assert len(both) == 1
    assert both[0]["role"] == "AXButton"
    assert both[0]["label"] == "Post payment"
    assert both[0]["value"] == "ready"
    assert both[0]["focused"] is True
    assert both[0]["bounds"] == {"x": 10, "y": 20, "width": 80, "height": 30}
    assert [item["source"] for item in elements] == ["both", "ocr"]
    assert elements[1]["role"] == "text"
    assert elements[1]["label"] == "elsewhere"
    assert elements[1]["value"] is None
    assert elements[1]["enabled"] is True
    assert elements[1]["focused"] is False
    assert cut == 0


def test_empty_accessibility_label_uses_the_ocr_text() -> None:
    elements, _cut = merge_elements(
        [_accessibility(label="")],
        [_ocr("Post payment", 20, 24)],
        _frame(),
    )

    assert elements == [
        {
            "id": 1,
            "source": "both",
            "role": "AXButton",
            "label": "Post payment",
            "value": None,
            "bounds": {"x": 10, "y": 20, "width": 80, "height": 30},
            "enabled": True,
            "focused": False,
        }
    ]


def test_overlapping_accessibility_boxes_keep_the_smallest() -> None:
    elements, _cut = merge_elements(
        [
            _accessibility(label="Window chrome", x=0, y=0, width=180, height=80),
            _accessibility(label="Post payment", x=10, y=20, width=80, height=30),
        ],
        [_ocr("Post", 20, 24)],
        _frame(),
    )

    assert [(item["source"], item["label"]) for item in elements] == [
        ("accessibility", "Window chrome"),
        ("both", "Post payment"),
    ]


def test_web_area_is_dropped() -> None:
    elements, _cut = merge_elements(
        [_accessibility(role="AXWebArea", label="Page", x=0, y=0, width=180, height=80)],
        [_ocr("Post", 20, 24)],
        _frame(),
    )

    assert [item["label"] for item in elements] == ["Post"]
    assert elements[0]["source"] == "ocr"


def test_container_is_dropped() -> None:
    elements, _cut = merge_elements(
        [
            _accessibility(role="AXGroup", label="Toolbar", x=0, y=0, width=100, height=40),
            _accessibility(label="Save", x=12, y=8, width=40, height=20),
        ],
        [],
        _frame(),
    )

    assert [item["label"] for item in elements] == ["Save"]
    assert elements[0]["source"] == "accessibility"


def test_off_frame_and_zero_size_entries_are_dropped() -> None:
    elements, _cut = merge_elements(
        [
            _accessibility(label="Inside", x=10, y=10, width=20, height=10),
            _accessibility(label="Outside", x=500, y=10, width=20, height=10),
            _accessibility(label="Flat", x=10, y=40, width=20, height=0),
        ],
        [_ocr("Gone", 500, 10)],
        _frame(),
    )

    assert [item["label"] for item in elements] == ["Inside"]


def test_numbering_is_top_to_bottom_then_left_to_right() -> None:
    elements, _cut = merge_elements(
        [
            _accessibility(label="Lower right", x=50, y=40, width=20, height=10),
            _accessibility(label="Lower left", x=10, y=40, width=20, height=10),
            _accessibility(label="Top", x=10, y=8, width=20, height=10),
        ],
        [],
        _frame(),
    )

    assert [(item["id"], item["label"]) for item in elements] == [
        (1, "Top"),
        (2, "Lower left"),
        (3, "Lower right"),
    ]


def test_cap_keeps_the_first_entries_and_reports_the_cut() -> None:
    buttons = [
        _accessibility(label=str(index), x=10, y=index, width=8, height=1)
        for index in range(MAX_ELEMENTS + 3)
    ]
    frame = Frame(width=1000, height=1000, scale_factor=1.0, source="window:1")

    elements, cut = merge_elements(buttons, [], frame)

    assert len(elements) == MAX_ELEMENTS
    assert cut == 3
    assert elements[0]["id"] == 1
    assert elements[0]["label"] == "0"
    assert elements[-1]["id"] == MAX_ELEMENTS
    assert elements[-1]["label"] == str(MAX_ELEMENTS - 1)
