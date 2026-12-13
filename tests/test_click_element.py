"""Click by element number. Capture, screen, the frontmost name, and the actuator are stubbed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from openframe.capture import CaptureError
from openframe.capture.sidecar import write_frame_sidecar
from openframe.integrations.mcp.adapter import call_mcp_tool
from openframe.recognize.stale import STALE_PIXEL_THRESHOLD
from openframe.types import Frame, Target

CENTRE = (50, 35)
COLOR = (12, 34, 56)
FRAME_SIZE = (200, 100)
ORIGIN = (4, 6)


def _png(path: Path, color: tuple[int, int, int], size: tuple[int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path)


def _snapshot(
    directory: Path,
    *,
    scale: float = 2.0,
    label: str = "Post payment",
    include_id: bool = True,
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    window = {"title": "Notes", "owner": "Notes"}
    if include_id:
        window["id"] = 9
    payload = {
        "window": window,
        "scale": scale,
        "elements": [
            {
                "id": 1,
                "label": label,
                "bounds": {"x": 10, "y": 20, "width": 80, "height": 30},
            }
        ],
        "cut": 0,
    }
    (directory / "elements.json").write_text(json.dumps(payload), encoding="utf-8")
    image = directory / "capture.png"
    _png(image, COLOR, FRAME_SIZE)
    write_frame_sidecar(
        Frame(
            width=FRAME_SIZE[0],
            height=FRAME_SIZE[1],
            scale_factor=scale,
            source="window:9",
            image_path=str(image),
            origin_x=ORIGIN[0],
            origin_y=ORIGIN[1],
        )
    )


def _install(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    scale: float = 2.0,
    words: str = "Post payment",
    missing: bool = False,
    vanished: str | None = None,
    label: str = "Post payment",
    include_id: bool = True,
    owner: str = "Notes",
    front: str | Exception = "Notes",
    origin: tuple[int, int] = ORIGIN,
    frame_size: tuple[int, int] = FRAME_SIZE,
    recapture_color: tuple[int, int, int] = COLOR,
    screen_color: tuple[int, int, int] = COLOR,
    screen_error: str | None = None,
) -> dict[str, list]:
    sent: list[tuple[int, int]] = []
    asked: list[tuple[int, int]] = []
    opened: list[int | None] = []

    def lookup(run_id: str) -> Path | None:
        path = tmp_path / run_id
        if path.is_dir():
            return path
        return None

    def run_directory(run_id: str) -> Path:
        path = tmp_path / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def window(*, title: str | None = None, window_id: int | None = None, out_path: str) -> Frame:
        _ = title
        opened.append(window_id)
        if vanished is not None:
            raise CaptureError(vanished)
        _png(Path(out_path), recapture_color, frame_size)
        return Frame(
            width=frame_size[0],
            height=frame_size[1],
            scale_factor=scale,
            source=f"window:{window_id}",
            image_path=out_path,
            origin_x=origin[0],
            origin_y=origin[1],
            metadata={"window_id": window_id, "window_owner": owner, "window_title": "Notes"},
        )

    class FakeActuator:
        def __init__(self, *, dry_run: bool) -> None:
            self.dry_run = dry_run

        def click_target(self, target: Target, **kwargs: object) -> tuple[int, int]:
            _ = kwargs
            point = (target.x + target.width // 2, target.y + target.height // 2)
            asked.append(point)
            if not self.dry_run:
                sent.append(point)
            return point

    def screen(out_path: str | None = None, **_kwargs: object) -> Frame:
        if screen_error is not None:
            raise CaptureError(screen_error)
        image_path = None
        if out_path is not None:
            _png(Path(out_path), screen_color, frame_size)
            image_path = out_path
        return Frame(
            width=frame_size[0],
            height=frame_size[1],
            scale_factor=scale,
            source="screen",
            image_path=image_path,
            origin_x=0,
            origin_y=0,
        )

    def frontmost_process_name() -> str:
        if isinstance(front, Exception):
            raise front
        return front

    if not missing:
        _snapshot(tmp_path / "snap-1", label=label, include_id=include_id)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.lookup_run_directory", lookup)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.run_directory", run_directory)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.window", window)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.Actuator", FakeActuator)
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.label_in_frame", lambda *_a, **_k: words
    )
    monkeypatch.setattr("openframe.integrations.mcp.adapter.screen", screen)
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.frontmost_process_name", frontmost_process_name
    )
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.focused_caret", lambda: {"role": "AXButton"}
    )
    monkeypatch.setattr("openframe.integrations.mcp.adapter.time.sleep", lambda _seconds: None)
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter._require_desktop", lambda **_kwargs: None
    )
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.write_step_artifacts",
        lambda **_kwargs: tmp_path / "mcp-click",
    )
    return {"sent": sent, "asked": asked, "opened": opened}


def _passed(result: dict) -> None:
    checks = result["data"]["stale_checks"]
    assert checks["stale_pixel_threshold"] == STALE_PIXEL_THRESHOLD
    outcomes = {key: value for key, value in checks.items() if key != "stale_pixel_threshold"}
    assert outcomes == {
        "saved_window_id": "passed",
        "recapture": "passed",
        "window_identity": "passed",
        "scale": "passed",
        "frontmost": "passed",
        "inside_window": "passed",
        "pixels": "passed",
        "cover": "passed",
    }


def test_element_click_hits_the_centre(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path)
    result = call_mcp_tool(
        "click",
        {"element": 1, "snapshot_id": "snap-1", "dry_run": False, "run_id": "click-1"},
    )

    assert result["ok"] is True
    assert result["data"]["query"] is None
    assert result["data"]["element"] == 1
    assert result["data"]["snapshot_id"] == "snap-1"
    assert result["data"]["point"] == {"x": CENTRE[0], "y": CENTRE[1]}
    assert result["data"]["clicked_label"] == "Post payment"
    assert result["data"]["caret"] == {"role": "AXButton"}
    _passed(result)
    assert clicks["sent"] == [CENTRE]
    assert (tmp_path / "click-1" / "capture.png.openframe.json").is_file()


def test_element_click_dry_run_sends_no_input(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    clicks = _install(monkeypatch, tmp_path)
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "run_id": "click-1"})

    assert result["ok"] is True
    assert result["data"]["dry_run"] is True
    assert "clicked_label" not in result["data"]
    assert clicks["sent"] == []
    assert clicks["asked"] == [CENTRE]


def test_changed_label_is_stale_and_sends_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    clicks = _install(monkeypatch, tmp_path, recapture_color=(200, 0, 0))
    result = call_mcp_tool(
        "click",
        {"element": 1, "snapshot_id": "snap-1", "dry_run": False, "run_id": "click-1"},
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The control's pixels changed."
    assert result["data"]["element"] == 1
    assert result["data"]["snapshot_id"] == "snap-1"
    assert clicks["asked"] == []


def test_changed_scale_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, scale=1.0)
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The window scale changed."
    assert clicks["asked"] == []


def test_vanished_window_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, vanished="Window 9 is gone.")
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["error"]["message"] == "Window 9 is gone."
    assert clicks["asked"] == []


def test_element_click_omits_query(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path)
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "run_id": "click-1"})

    assert result["ok"] is True
    assert result["data"]["query"] is None
    assert result["data"]["element"] == 1
    assert clicks["asked"] == [CENTRE]


def test_click_with_neither_query_nor_element_is_rejected() -> None:
    result = call_mcp_tool("click", {})

    assert result["ok"] is False
    assert result["error"]["code"] == "validation_error"
    assert result["error"]["message"] == "click requires exactly one of query or element."


def test_query_and_element_together_are_rejected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install(monkeypatch, tmp_path)
    result = call_mcp_tool("click", {"query": "Post", "element": 1, "snapshot_id": "snap-1"})

    assert result["error"]["code"] == "validation_error"


def test_unknown_snapshot_is_not_found(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _install(monkeypatch, tmp_path, missing=True)
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "missing"})

    assert result["error"]["code"] == "not_found"


def test_missing_window_id_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, include_id=False)
    result = call_mcp_tool(
        "click",
        {"element": 1, "snapshot_id": "snap-1", "dry_run": False, "run_id": "click-1"},
    )

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The snapshot has no window id."
    assert clicks["asked"] == []
    assert clicks["opened"] == []


def test_wrong_owner_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, owner="Mail")
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "A different window answered to that id."
    assert clicks["asked"] == []


def test_window_not_in_front_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, front="Safari")
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The window is not in front."
    assert clicks["asked"] == []


def test_frontmost_read_failure_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, front=RuntimeError("no front"))
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The window is not in front."
    assert clicks["asked"] == []


def test_centre_outside_the_window_is_stale(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    clicks = _install(monkeypatch, tmp_path, origin=(0, 0), frame_size=(10, 10))
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The control is outside the window now."
    assert clicks["asked"] == []


def test_changed_pixels_are_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, recapture_color=(200, 0, 0))
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The control's pixels changed."
    assert clicks["asked"] == []


def test_covered_control_is_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, screen_color=(0, 180, 0))
    result = call_mcp_tool("click", {"element": 1, "snapshot_id": "snap-1", "dry_run": False})

    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "Something covers the control."
    assert clicks["asked"] == []


def test_empty_label_still_clicks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clicks = _install(monkeypatch, tmp_path, label="")
    result = call_mcp_tool(
        "click",
        {"element": 1, "snapshot_id": "snap-1", "dry_run": False, "run_id": "click-1"},
    )

    assert result["ok"] is True
    assert result["data"]["element"] == 1
    assert clicks["sent"] == [CENTRE]
