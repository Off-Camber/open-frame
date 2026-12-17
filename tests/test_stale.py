"""Pixel and geometry checks for a stale element click. Images are synthetic."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from openframe.recognize.stale import point_inside, region_changed
from openframe.types import Frame


def _solid(path: Path, size: tuple[int, int], color: tuple[int, int, int]) -> None:
    Image.new("RGB", size, color).save(path)


def test_identical_crops_pass(tmp_path: Path) -> None:
    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    _solid(before, (40, 20), (10, 20, 30))
    _solid(after, (40, 20), (10, 20, 30))

    assert region_changed(before, (2, 2, 10, 8), after, (2, 2, 10, 8)) is False


def test_a_different_button_is_stale(tmp_path: Path) -> None:
    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    _solid(before, (40, 20), (10, 20, 30))
    image = Image.new("RGB", (40, 20), (10, 20, 30))
    ImageDraw.Draw(image).rectangle((4, 4, 18, 14), fill=(200, 30, 30))
    image.save(after)

    assert region_changed(before, (4, 4, 15, 11), after, (4, 4, 15, 11)) is True


def test_rounding_resize_keeps_a_flat_colour(tmp_path: Path) -> None:
    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    _solid(before, (30, 30), (8, 8, 8))
    _solid(after, (30, 30), (8, 8, 8))

    assert region_changed(before, (0, 0, 10.2, 10.2), after, (0, 0, 11.4, 10.6)) is False


def test_point_inside_includes_the_edges() -> None:
    frame = Frame(
        width=100,
        height=40,
        scale_factor=2.0,
        source="window",
        origin_x=10,
        origin_y=20,
    )

    assert point_inside(frame, 10, 20) is True
    assert point_inside(frame, 60, 40) is True
    assert point_inside(frame, 9, 20) is False
    assert point_inside(frame, 61, 40) is False
    assert point_inside(frame, 10, 19) is False
    assert point_inside(frame, 10, 41) is False
