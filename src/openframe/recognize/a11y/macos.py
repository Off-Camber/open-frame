"""macOS accessibility recognizer using System Events."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

_SUBPROCESS_TIMEOUT_SEC = 30
_A11Y_MAX_DEPTH = 5
_A11Y_MAX_ELEMENTS = 400

from openframe.recognize.base import Recognizer, RecognizerResult
from openframe.recognize.match import MatchMode, text_matches_query
from openframe.types import Frame, Target


class MacOSA11yRecognizer(Recognizer):
    """Find targets by querying the frontmost app accessibility tree."""

    name = "a11y:macos"

    def __init__(self, *, priority: int = 100) -> None:
        super().__init__(priority=priority)

    def find(
        self, frame: Frame, query: str, options: dict[str, Any] | None = None
    ) -> RecognizerResult:
        if not _is_macos():
            return RecognizerResult(
                recognizer=self.name, targets=[], metadata={"reason": "non-macos"}
            )

        if not query.strip():
            return RecognizerResult(recognizer=self.name, targets=[])

        match_mode = _match_mode(options)

        try:
            elements = _list_frontmost_elements()
        except RuntimeError as exc:
            return RecognizerResult(
                recognizer=self.name,
                targets=[],
                metadata={"error": str(exc)},
            )

        targets: list[Target] = []
        for item in elements:
            text = str(item.get("title", "")).strip()
            if not text:
                continue
            if not text_matches_query(text, query, mode=match_mode):
                continue

            if item.get("position_read") is False:
                continue
            width = int(item.get("width", 0))
            height = int(item.get("height", 0))
            if width <= 0 or height <= 0:
                continue

            targets.append(
                Target(
                    x=int(item.get("x", 0)),
                    y=int(item.get("y", 0)),
                    width=width,
                    height=height,
                    confidence=0.95,
                    source=self.name,
                    coordinate_space="logical",
                    text=text,
                    label=str(item.get("role", "")) or None,
                )
            )

        return RecognizerResult(
            recognizer=self.name,
            targets=targets,
            metadata={
                "query": query,
                "match_count": len(targets),
                "elements_seen": len(elements),
                "match_mode": match_mode,
            },
        )


def _match_mode(options: dict[str, Any] | None) -> MatchMode:
    raw = str((options or {}).get("match_mode", "token")).strip().lower()
    if raw == "substring":
        return "substring"
    return "token"


def _is_macos() -> bool:
    return sys.platform == "darwin"


_LIST_FRONTMOST_ELEMENTS_SCRIPT = """
function safeCall(fn, fallback) {
  try { return fn(); } catch (e) { return fallback; }
}

function collect(elem, depth, out) {
  if (!elem || depth > 5 || out.length >= 400) return;
  var title = safeCall(function () { return elem.name(); }, "") || "";
  if (!title) {
    title = safeCall(function () { return elem.description(); }, "") || "";
  }
  var role = safeCall(function () { return elem.role(); }, "") || "";
  var pos = safeCall(function () { return elem.position(); }, null);
  var size = safeCall(function () { return elem.size(); }, null);
  var x = 0, y = 0, w = 0, h = 0;
  var positionRead = false;
  // System Events may return [x, y] / [width, height] arrays or {x,y}/{width,height} objects.
  // A missing position must not be reported as (0, 0), which is a real click point.
  if (pos) {
    if (Array.isArray(pos) && pos.length >= 2) { x = Number(pos[0]); y = Number(pos[1]); positionRead = true; }
    else if (pos.x !== undefined && pos.y !== undefined) { x = Number(pos.x); y = Number(pos.y); positionRead = true; }
  }
  if (size) {
    if (Array.isArray(size) && size.length >= 2) { w = Number(size[0]); h = Number(size[1]); }
    else if (size.width !== undefined && size.height !== undefined) {
      w = Number(size.width); h = Number(size.height);
    }
  }

  if (positionRead && isFinite(x) && isFinite(y)) {
    out.push({
      title: String(title), role: String(role), x: x, y: y, width: w, height: h, position_read: true
    });
  }

  var children = safeCall(function () { return elem.uiElements(); }, []);
  for (var i = 0; i < children.length; i++) {
    collect(children[i], depth + 1, out);
  }
}

var se = Application("System Events");
var procs = se.applicationProcesses.whose({ frontmost: true });
if (procs.length === 0) {
  JSON.stringify([]);
} else {
  var root = procs[0];
  var out = [];
  var windows = safeCall(function () { return root.windows(); }, []);
  for (var w = 0; w < windows.length; w++) {
    collect(windows[w], 0, out);
  }
  JSON.stringify(out);
}
""".strip()


def _list_frontmost_elements() -> list[dict[str, Any]]:
    try:
        completed = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", _LIST_FRONTMOST_ELEMENTS_SCRIPT],
            check=False,
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"macOS accessibility query timed out after {_SUBPROCESS_TIMEOUT_SEC:g}s."
        ) from exc
    if completed.returncode != 0:
        message = (
            completed.stderr.strip() or completed.stdout.strip() or "unknown accessibility error"
        )
        raise RuntimeError(f"macOS accessibility query failed: {message}")

    try:
        parsed = json.loads(completed.stdout.strip() or "[]")
    except json.JSONDecodeError as exc:
        raise RuntimeError("macOS accessibility recognizer returned invalid JSON.") from exc

    if not isinstance(parsed, list):
        raise TypeError("macOS accessibility recognizer returned non-list output.")
    return parsed


_FRONT_WINDOW_ELEMENTS_SCRIPT = """
function safeCall(fn, fallback) {
  try { return fn(); } catch (e) { return fallback; }
}

function textOf(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return "";
}

function collect(elem, depth, out) {
  if (!elem || depth > __MAX_DEPTH__ || out.length >= __MAX_ELEMENTS__) return;
  var label = safeCall(function () { return elem.name(); }, "") || "";
  if (!label) {
    label = safeCall(function () { return elem.description(); }, "") || "";
  }
  var role = safeCall(function () { return elem.role(); }, "") || "";
  var value = textOf(safeCall(function () { return elem.value(); }, ""));
  var enabled = safeCall(function () { return elem.enabled(); }, false);
  var focused = safeCall(function () { return elem.focused(); }, false);
  var pos = safeCall(function () { return elem.position(); }, null);
  var size = safeCall(function () { return elem.size(); }, null);
  var x = 0, y = 0, w = 0, h = 0;
  var positionRead = false;
  if (pos) {
    if (Array.isArray(pos) && pos.length >= 2) { x = Number(pos[0]); y = Number(pos[1]); positionRead = true; }
    else if (pos.x !== undefined && pos.y !== undefined) { x = Number(pos.x); y = Number(pos.y); positionRead = true; }
  }
  if (size) {
    if (Array.isArray(size) && size.length >= 2) { w = Number(size[0]); h = Number(size[1]); }
    else if (size.width !== undefined && size.height !== undefined) {
      w = Number(size.width); h = Number(size.height);
    }
  }

  if (positionRead && isFinite(x) && isFinite(y)) {
    out.push({
      role: String(role),
      label: String(label),
      value: value,
      x: x,
      y: y,
      width: w,
      height: h,
      enabled: Boolean(enabled),
      focused: Boolean(focused),
      position_read: true
    });
  }

  var children = safeCall(function () { return elem.uiElements(); }, []);
  for (var i = 0; i < children.length; i++) {
    collect(children[i], depth + 1, out);
  }
}

var se = Application("System Events");
var procs = se.applicationProcesses.whose({ frontmost: true });
if (procs.length === 0) {
  JSON.stringify([]);
} else {
  var root = procs[0];
  var windows = safeCall(function () { return root.windows(); }, []);
  var out = [];
  if (windows && windows.length > 0) {
    collect(windows[0], 0, out);
  }
  JSON.stringify(out);
}
""".strip()
_FRONT_WINDOW_ELEMENTS_SCRIPT = _FRONT_WINDOW_ELEMENTS_SCRIPT.replace(
    "__MAX_DEPTH__", str(_A11Y_MAX_DEPTH)
).replace("__MAX_ELEMENTS__", str(_A11Y_MAX_ELEMENTS))


_FRONTMOST_PROCESS_SCRIPT = """
var se = Application("System Events");
var procs = se.applicationProcesses.whose({ frontmost: true });
if (procs.length === 0) {
  JSON.stringify("");
} else {
  var name = "";
  try { name = String(procs[0].name()); } catch (e) { name = ""; }
  JSON.stringify(name);
}
""".strip()


def frontmost_process_name() -> str:
    """Return the frontmost process name, or empty when none is frontmost."""
    payload = _read_osascript_json(_FRONTMOST_PROCESS_SCRIPT)
    if not isinstance(payload, str):
        return ""
    return payload


def _read_osascript_json(script: str) -> Any:
    try:
        completed = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"macOS accessibility query timed out after {_SUBPROCESS_TIMEOUT_SEC:g}s."
        ) from exc
    if completed.returncode != 0:
        message = (
            completed.stderr.strip() or completed.stdout.strip() or "unknown accessibility error"
        )
        raise RuntimeError(f"macOS accessibility query failed: {message}")
    try:
        return json.loads(completed.stdout.strip() or "null")
    except json.JSONDecodeError as exc:
        raise RuntimeError("macOS accessibility recognizer returned invalid JSON.") from exc


def list_front_window_elements() -> list[dict[str, Any]]:
    """Return accessibility elements of the front window.

    Each entry has role, label, value, bounds, enabled, and focused.
    Bounds are logical click coordinates. Elements with no position are omitted.
    """
    return elements_from_script(_read_front_window_elements())


def elements_from_script(payload: Any) -> list[dict[str, Any]]:
    """Turn a front-window script payload into elements, applying the count limit."""
    if not isinstance(payload, list):
        raise TypeError("macOS accessibility recognizer returned non-list output.")
    elements: list[dict[str, Any]] = []
    for item in payload:
        if len(elements) >= _A11Y_MAX_ELEMENTS:
            break
        element = _element_from_script(item)
        if element is not None:
            elements.append(element)
    return elements


def _element_from_script(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict) or item.get("position_read") is False:
        return None
    if "x" not in item or "y" not in item:
        return None
    try:
        x = int(item["x"])
        y = int(item["y"])
        width = int(item.get("width", 0))
        height = int(item.get("height", 0))
    except (TypeError, ValueError):
        return None
    value = item.get("value")
    text = value.strip() if isinstance(value, str) else ""
    return {
        "role": str(item.get("role") or ""),
        "label": str(item.get("label") or ""),
        "value": text or None,
        "bounds": {"x": x, "y": y, "width": width, "height": height},
        "enabled": item.get("enabled") is True,
        "focused": item.get("focused") is True,
    }


def _read_front_window_elements() -> Any:
    try:
        completed = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", _FRONT_WINDOW_ELEMENTS_SCRIPT],
            check=False,
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"macOS accessibility query timed out after {_SUBPROCESS_TIMEOUT_SEC:g}s."
        ) from exc
    if completed.returncode != 0:
        message = (
            completed.stderr.strip() or completed.stdout.strip() or "unknown accessibility error"
        )
        raise RuntimeError(f"macOS accessibility query failed: {message}")
    try:
        return json.loads(completed.stdout.strip() or "[]")
    except json.JSONDecodeError as exc:
        raise RuntimeError("macOS accessibility recognizer returned invalid JSON.") from exc


_CARET_TEXT_LIMIT = 240

_FOCUSED_ELEMENT_SCRIPT = """
function safeCall(fn, fallback) {
  try { return fn(); } catch (e) { return fallback; }
}

function textOf(value) {
  if (typeof value !== "string") return "";
  return value;
}

var se = Application("System Events");
var procs = se.applicationProcesses.whose({ frontmost: true });
if (procs.length === 0) {
  JSON.stringify(null);
} else {
  var proc = procs[0];
  var elem = safeCall(function () { return proc.focusedUIElement(); }, null);
  if (!elem) {
    elem = safeCall(function () {
      return proc.attributes.byName("AXFocusedUIElement").value();
    }, null);
  }
  if (!elem) {
    JSON.stringify(null);
  } else {
    var role = textOf(safeCall(function () { return elem.role(); }, ""));
    var name = textOf(safeCall(function () { return elem.name(); }, ""));
    if (!name) {
      name = textOf(safeCall(function () { return elem.description(); }, ""));
    }
    var value = textOf(safeCall(function () { return elem.value(); }, ""));
    JSON.stringify({role: role, name: name, value: value});
  }
}
""".strip()


def focused_caret() -> dict[str, str | None] | None:
    """Read the focused element's role and name or value, without moving the caret.

    Returns None when the focused element cannot be read.
    """
    if not _is_macos():
        return None
    try:
        payload = _read_focused_element()
    except (RuntimeError, TypeError, ValueError, OSError):
        return None
    return caret_from_focus(payload)


def caret_from_focus(payload: Any) -> dict[str, str | None] | None:
    """Turn a focused-element payload into a caret, or None when it is empty."""
    if not isinstance(payload, dict):
        return None
    role = _caret_text(payload.get("role"))
    name = _caret_text(payload.get("name"))
    value = _caret_text(payload.get("value"))
    if role is None and name is None and value is None:
        return None
    return {"role": role, "name": name, "value": value}


def _caret_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text:
        return None
    if len(text) > _CARET_TEXT_LIMIT:
        return text[:_CARET_TEXT_LIMIT]
    return text


def _read_focused_element() -> Any:
    try:
        completed = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", _FOCUSED_ELEMENT_SCRIPT],
            check=False,
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"macOS accessibility query timed out after {_SUBPROCESS_TIMEOUT_SEC:g}s."
        ) from exc
    if completed.returncode != 0:
        message = (
            completed.stderr.strip() or completed.stdout.strip() or "unknown accessibility error"
        )
        raise RuntimeError(f"macOS accessibility query failed: {message}")
    try:
        return json.loads(completed.stdout.strip() or "null")
    except json.JSONDecodeError as exc:
        raise RuntimeError("macOS accessibility recognizer returned invalid JSON.") from exc
