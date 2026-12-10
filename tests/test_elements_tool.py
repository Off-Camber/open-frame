"""The elements MCP tool, with capture, accessibility, and OCR stubbed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from openframe.capture.sidecar import load_frame_sidecar
from openframe.integrations.mcp.adapter import call_mcp_tool, list_mcp_tools
from openframe.integrations.mcp.server import create_mcp_server
from openframe.recognize.a11y.macos import _A11Y_MAX_ELEMENTS
from openframe.types import Frame

pytest.importorskip("mcp")


def _install(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, frontmost: str, a11y):
    def run_directory(run_id: str) -> Path:
        path = tmp_path / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def window(*, title: str | None, window_id: int | None, out_path: str) -> Frame:
        Path(out_path).write_bytes(b"png")
        return Frame(
            width=200,
            height=100,
            scale_factor=2.0,
            source="window:9",
            image_path=out_path,
            origin_x=4,
            origin_y=6,
            metadata={
                "window_id": window_id or 9,
                "window_title": title or "Notes",
                "window_owner": "Notes",
            },
        )

    def ocr(frame: Frame) -> list[dict[str, object]]:
        assert frame.image_path
        return [{"text": "Post", "bounds": {"x": 20, "y": 24, "width": 40, "height": 16}}]

    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter._require_desktop", lambda **_kwargs: None
    )
    monkeypatch.setattr("openframe.integrations.mcp.adapter._default_run_id", lambda: "snap-1")
    monkeypatch.setattr("openframe.integrations.mcp.adapter.run_directory", run_directory)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.window", window)
    monkeypatch.setattr(
        "openframe.integrations.mcp.adapter.frontmost_process_name", lambda: frontmost
    )
    monkeypatch.setattr("openframe.integrations.mcp.adapter.list_front_window_elements", a11y)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.ocr_controls", ocr)


def _front_window(**bounds: float) -> dict[str, object]:
    box = {"x": 4.0, "y": 6.0, "width": 100.0, "height": 50.0}
    box.update(bounds)
    return {
        "role": "AXWindow",
        "label": "Notes",
        "value": None,
        "bounds": box,
        "enabled": True,
        "focused": False,
    }


def _button() -> dict[str, object]:
    return {
        "role": "AXButton",
        "label": "Post payment",
        "value": None,
        "bounds": {"x": 10, "y": 20, "width": 80, "height": 30},
        "enabled": True,
        "focused": False,
    }


def test_elements_saves_the_capture_sidecar_and_list(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen = {"a11y": 0}

    def a11y() -> list[dict[str, object]]:
        seen["a11y"] += 1
        return [_front_window(), _button()]

    _install(monkeypatch, tmp_path, frontmost="notes", a11y=a11y)
    result = call_mcp_tool("elements", {"window_title": "Notes"})

    assert result["ok"] is True
    assert result["tool"] == "elements"
    assert result["run_id"] == "snap-1"
    assert result["data"]["snapshot_id"] == "snap-1"
    assert result["data"]["window"] == {"id": 9, "title": "Notes", "owner": "Notes"}
    assert result["data"]["scale"] == 2.0
    assert result["data"]["accessibility"] == "read"
    assert result["data"]["cut"] == 0
    assert result["data"]["elements"][0]["source"] == "both"
    assert result["data"]["elements"][0]["label"] == "Post payment"
    image = Path(result["artifacts"]["image_path"])
    assert image.name == "capture.png"
    assert image.read_bytes() == b"png"
    sidecar = load_frame_sidecar(image)
    assert sidecar is not None
    assert sidecar.scale_factor == 2.0
    assert sidecar.origin_x == 4
    saved = json.loads(Path(result["artifacts"]["elements_path"]).read_text(encoding="utf-8"))
    assert saved["window"]["owner"] == "Notes"
    assert saved["scale"] == 2.0
    assert saved["cut"] == 0
    assert saved["elements"][0]["id"] == 1
    assert seen["a11y"] == 1


def test_elements_skips_accessibility_when_the_window_is_not_frontmost(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def a11y() -> list[dict[str, object]]:
        raise AssertionError("accessibility must not be read")

    _install(monkeypatch, tmp_path, frontmost="Safari", a11y=a11y)
    result = call_mcp_tool("elements", {"window_id": 9})

    assert result["ok"] is True
    assert result["data"]["accessibility"] == "skipped: window not frontmost"
    assert result["data"]["elements"][0]["source"] == "ocr"
    assert result["data"]["elements"][0]["label"] == "Post"


def test_elements_records_an_accessibility_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def a11y() -> list[dict[str, object]]:
        raise RuntimeError("permission denied")

    _install(monkeypatch, tmp_path, frontmost="Notes", a11y=a11y)
    result = call_mcp_tool("elements", {})

    assert result["ok"] is True
    assert result["data"]["accessibility"] == "permission denied"
    assert result["data"]["elements"][0]["source"] == "ocr"


def test_elements_uses_the_supplied_run_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _install(monkeypatch, tmp_path, frontmost="Notes", a11y=lambda: [_front_window(), _button()])
    result = call_mcp_tool("elements", {"window_title": "Notes", "run_id": "given-9"})

    assert result["ok"] is True
    assert result["run_id"] == "given-9"
    assert result["data"]["snapshot_id"] == "given-9"
    assert Path(result["artifacts"]["run_dir"]) == tmp_path / "given-9"
    assert (tmp_path / "given-9" / "capture.png").is_file()
    assert (tmp_path / "given-9" / "elements.json").is_file()


def test_elements_keeps_ocr_when_the_frontmost_name_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def a11y() -> list[dict[str, object]]:
        raise AssertionError("accessibility must not be read")

    def frontmost() -> str:
        raise RuntimeError("timed out")

    _install(monkeypatch, tmp_path, frontmost="Notes", a11y=a11y)
    monkeypatch.setattr("openframe.integrations.mcp.adapter.frontmost_process_name", frontmost)
    result = call_mcp_tool("elements", {})

    assert result["ok"] is True
    assert result["data"]["accessibility"] == "timed out"
    assert result["data"]["elements"][0]["source"] == "ocr"
    assert result["data"]["elements"][0]["label"] == "Post"


def test_elements_skips_a_front_window_with_different_bounds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install(
        monkeypatch,
        tmp_path,
        frontmost="Notes",
        a11y=lambda: [_front_window(x=8), _button()],
    )
    result = call_mcp_tool("elements", {})

    assert result["ok"] is True
    assert result["data"]["accessibility"] == "skipped: captured window is not the front window"
    assert result["data"]["elements"][0]["source"] == "ocr"


def test_elements_marks_a_full_accessibility_list_as_truncated(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    full = [_front_window(), *(_button() for _ in range(_A11Y_MAX_ELEMENTS - 1))]
    _install(monkeypatch, tmp_path, frontmost="Notes", a11y=lambda: full)
    result = call_mcp_tool("elements", {})

    assert result["ok"] is True
    assert result["data"]["accessibility"] == f"read, truncated at {_A11Y_MAX_ELEMENTS}"
    assert result["data"]["elements"][0]["source"] == "both"


def test_elements_is_listed_by_the_server_and_list_tools() -> None:
    listed = list_mcp_tools()
    catalog = {str(item["name"]): str(item["description"]) for item in listed}
    assert "snapshot_id" in catalog["elements"]
    assert "Bring that window to the front first" in catalog["elements"]

    server = create_mcp_server()

    async def _check() -> None:
        from mcp.shared.memory import (
            create_connected_server_and_client_session as connect_session,
        )

        async with connect_session(server) as session:
            tools = await session.list_tools()
            by_name = {item.name: item.description or "" for item in tools.tools}
            assert by_name["elements"] == catalog["elements"]

    import asyncio

    asyncio.run(_check())
