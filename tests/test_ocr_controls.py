"""OCR controls grouped from stubbed words. These tests do not call Tesseract."""

from __future__ import annotations

import pytest

from openframe.recognize.ocr.tesseract import controls_from_words, ocr_controls
from openframe.types import Frame

_LINE = (1, 1, 1, 1)


def _frame(
    *,
    scale_factor: float = 1.0,
    origin_x: int = 0,
    origin_y: int = 0,
    image_path: str | None = None,
) -> Frame:
    return Frame(
        width=800,
        height=600,
        scale_factor=scale_factor,
        source="window:1",
        origin_x=origin_x,
        origin_y=origin_y,
        image_path=image_path,
    )


def _word(
    text: str, left: int, width: int, *, top: int = 40, height: int = 20
) -> dict[str, object]:
    return {
        "text": text,
        "left": left,
        "top": top,
        "width": width,
        "height": height,
        "line": _LINE,
    }


def test_two_controls_on_one_line() -> None:
    words = [
        _word("Mark", 100, 40),
        _word("Unread", 150, 50),
        _word("Archive", 230, 60),
    ]

    controls = controls_from_words(words, _frame())

    assert controls == [
        {"text": "Mark Unread", "bounds": {"x": 100.0, "y": 40.0, "width": 100.0, "height": 20.0}},
        {"text": "Archive", "bounds": {"x": 230.0, "y": 40.0, "width": 60.0, "height": 20.0}},
    ]


def test_single_control() -> None:
    controls = controls_from_words([_word("Save", 12, 30)], _frame())

    assert controls == [
        {"text": "Save", "bounds": {"x": 12.0, "y": 40.0, "width": 30.0, "height": 20.0}}
    ]


def test_logical_bounds_at_scale_2_with_a_nonzero_origin() -> None:
    frame = _frame(scale_factor=2.0, origin_x=8, origin_y=16)
    controls = controls_from_words([_word("Post", 2068, 64, top=100, height=22)], frame)

    assert controls == [
        {"text": "Post", "bounds": {"x": 1042.0, "y": 66.0, "width": 32.0, "height": 11.0}}
    ]


def test_ocr_controls_groups_words_from_the_frame_image(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, str] = {}

    def image_words(image_path: str) -> list[dict[str, object]]:
        seen["path"] = image_path
        return [_word("Save", 12, 30)]

    monkeypatch.setattr("openframe.recognize.ocr.tesseract.image_words", image_words)
    frame = _frame(image_path="/frames/window.png")

    controls = ocr_controls(frame)

    assert seen["path"] == "/frames/window.png"
    assert controls[0]["text"] == "Save"
