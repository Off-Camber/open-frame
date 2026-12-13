"""Click by element number. Capture, OCR, and the actuator are stubbed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from openframe.capture import CaptureError
from openframe.integrations.mcp.adapter import call_mcp_tool
from openframe.types import Frame, Target

CENTRE = (50, 35)


def _snapshot(directory: Path, *, scale: float = 2.0) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "window": {"id": 9, "title": "Notes", "owner": "Notes"},
        "scale": scale,
        "elements": [
            {
                "id": 1,
                "label": "Post payment",
                "bounds": {"x": 10, "y": 20, "width": 80, "height": 30},
            }
        ],
        "cut": 0,
    }
    (directory / "elements.json").write_text(json.dumps(payload), encoding="utf-8")


def _install(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    scale: float = 2.0,
    words: str = "Post payment",
    missing: bool = False,
    vanished: str | None = None,
) -> dict[str, list[tuple[int, int]]]:
    sent: list[tuple[int, int]] = []
    asked: list[tuple[int, int]] = []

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
        if vanished is not None:
            raise CaptureError(vanished)
        Path(out_path).write_bytes(b"png")
        return Frame(
            width=200,
            height=100,
            scale_factor=scale,
            source=f"window:{window_id}",
            image_path=out_path,
            origin_x=4,
            origin_y=6,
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

    def screen(**_kwargs: object) -> Frame:
        return Frame(width=200, height=100, scale_factor=scale, source="screen")

    if not missing:
        _snapshot(tmp_path / "snap-1")
    monkeypatch.setattr("openframe.integrations.mcp.adapter.lookup_run_directory", lookup)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.run_directory", run_directory)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.window", window)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.Actuator", FakeActuator)
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.label_in_frame", lambda *_a, **_k: words
    )
    monkeypatch.setattr("openframe.integrations.mcp.adapter.screen", screen)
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
    return {"sent": sent, "asked": asked}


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
    clicks = _install(monkeypatch, tmp_path, words="Cancel")
    result = call_mcp_tool(
        "click",
        {"element": 1, "snapshot_id": "snap-1", "dry_run": False, "run_id": "click-1"},
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "stale_snapshot"
    assert result["data"]["reason"] == "The control's words changed."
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
