"""Front-window accessibility list, with the script result stubbed."""

from __future__ import annotations

import pytest

from openframe.recognize.a11y import macos as a11y_macos


def _button(**overrides: object) -> dict[str, object]:
    element: dict[str, object] = {
        "role": "AXButton",
        "label": "Post payment",
        "value": "",
        "x": 48,
        "y": 62,
        "width": 120,
        "height": 40,
        "enabled": True,
        "focused": False,
        "position_read": True,
    }
    element.update(overrides)
    return element


def test_front_window_list_reports_role_label_value_bounds_enabled_and_focused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        a11y_macos,
        "_read_front_window_elements",
        lambda: [
            _button(
                role="AXTextField",
                label="Title",
                value="CursorSharp shares",
                x=1142,
                y=213,
                width=180,
                height=22,
                enabled=True,
                focused=True,
            )
        ],
    )

    elements = a11y_macos.list_front_window_elements()

    assert elements == [
        {
            "role": "AXTextField",
            "label": "Title",
            "value": "CursorSharp shares",
            "bounds": {"x": 1142, "y": 213, "width": 180, "height": 22},
            "enabled": True,
            "focused": True,
        }
    ]


def test_front_window_list_drops_elements_with_no_position(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        a11y_macos,
        "_read_front_window_elements",
        lambda: [
            _button(label="Missing", position_read=False),
            {"role": "AXButton", "label": "No coordinates", "position_read": True},
            _button(label="Post payment"),
        ],
    )

    elements = a11y_macos.list_front_window_elements()

    assert [element["label"] for element in elements] == ["Post payment"]


def test_front_window_list_stops_at_the_count_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        a11y_macos,
        "_read_front_window_elements",
        lambda: [_button(label=str(index)) for index in range(a11y_macos._A11Y_MAX_ELEMENTS + 1)],
    )

    elements = a11y_macos.list_front_window_elements()

    assert len(elements) == a11y_macos._A11Y_MAX_ELEMENTS
    assert elements[-1]["label"] == str(a11y_macos._A11Y_MAX_ELEMENTS - 1)


def test_front_window_list_is_empty_when_no_process_is_frontmost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(a11y_macos, "_read_front_window_elements", list)

    assert a11y_macos.list_front_window_elements() == []


def test_front_window_script_reads_only_the_first_window_and_keeps_the_limits() -> None:
    script = a11y_macos._FRONT_WINDOW_ELEMENTS_SCRIPT
    assert "collect(windows[0], 0, out)" in script
    assert f"depth > {a11y_macos._A11Y_MAX_DEPTH}" in script
    assert f"out.length >= {a11y_macos._A11Y_MAX_ELEMENTS}" in script
    assert "elem.value()" in script
    assert "elem.enabled()" in script
    assert "elem.focused()" in script
    assert "for (var w = 0" not in script
