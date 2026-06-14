"""The macOS read-only bridge to the TradingView desktop app.

Everything here is a *read*: window titles, window geometry, a region screenshot of
the TradingView window, and visible alert text. There is no AppleScript in this
project that clicks, types, or sends a keystroke into TradingView. The scripts live
as plain ``.applescript`` source under ``applescript/`` precisely so you can audit
every line — nothing is compiled or hidden.
"""

from __future__ import annotations

import base64
import os
import re
import subprocess
import uuid
from importlib import resources

from .config import get_settings
from .parsers import parse_title

_PERM_HINT = (
    "Grant Accessibility (and accept the one-time Automation prompt) to the app "
    "running this server: System Settings → Privacy & Security → Accessibility. "
    "Screenshots also need Screen Recording permission. Then chart a symbol in "
    "TradingView and retry — or just tell me the ticker directly."
)


def _load_script(name: str) -> str:
    return resources.files(f"{__package__}.applescript").joinpath(name).read_text(encoding="utf-8")


def _run(name: str, timeout: int = 8) -> str:
    """Run an allowlisted .applescript file (app-name substituted) and return stdout."""
    s = get_settings()
    script = _load_script(name).replace("__APP_NAME__", s.tv_app_name)
    p = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or "").strip()
    return out or (p.stderr or "").strip()


# ── symbol ────────────────────────────────────────────────────────────────────
def read_symbol() -> dict:
    s = get_settings()
    try:
        out = _run("get_symbol.applescript")
    except Exception as e:
        return {"error": f"osascript failed: {e}", "hint": _PERM_HINT, "raw_title": ""}

    if out.startswith("ERR:NOT_RUNNING"):
        return {"error": f"{s.tv_app_name} is not running.",
                "hint": "Open TradingView and chart a symbol, then retry.", "raw_title": ""}
    if out.startswith("ERR:NO_WINDOW"):
        return {"error": f"{s.tv_app_name} has no open window.",
                "hint": "Open a chart in TradingView, then retry.", "raw_title": ""}
    if out.startswith("ERR:") or not out:
        return {"error": out or "no output", "hint": _PERM_HINT, "raw_title": out}

    parsed = parse_title(out)
    parsed["raw_title"] = out
    if not parsed.get("symbol"):
        parsed["error"] = "Could not parse a ticker from the TradingView window title."
        parsed["hint"] = "Tell me the ticker directly and I'll analyze it."
    return parsed


def read_all_symbols() -> list[dict]:
    """Parse a symbol from every open TradingView window (watchlist proxy)."""
    try:
        out = _run("get_watchlist.applescript")
    except Exception:
        return []
    if not out or out.startswith("ERR:"):
        return []
    seen: set[str] = set()
    result: list[dict] = []
    for title in out.split(", "):
        parsed = parse_title(title.strip())
        sym = parsed.get("symbol")
        if sym and sym not in seen:
            seen.add(sym)
            parsed["raw_title"] = title.strip()
            result.append(parsed)
    return result


# ── screenshot ──────────────────────────────────────────────────────────────────
_REGION = re.compile(r"^(-?\d+),(-?\d+),(\d+),(\d+)$")


def screenshot() -> dict:
    """Capture ONLY the TradingView window and return base64 PNG (stays on-machine
    until Claude reads it — nothing is uploaded by this tool)."""
    s = get_settings()
    try:
        out = _run("screenshot_region.applescript")
    except Exception as e:
        return {"error": f"osascript failed: {e}", "hint": _PERM_HINT}

    if out.startswith("ERR:NOT_RUNNING"):
        return {"error": f"{s.tv_app_name} is not running.", "hint": "Open TradingView, then retry."}
    if out.startswith("ERR:NO_WINDOW"):
        return {"error": f"{s.tv_app_name} has no open window.", "hint": "Open a chart, then retry."}
    m = _REGION.match(out)
    if not m:
        return {"error": f"could not read window bounds: {out!r}", "hint": _PERM_HINT}

    x, y, w, h = (int(v) for v in m.groups())
    if w <= 0 or h <= 0:
        return {"error": "TradingView window has zero size (minimized?)."}

    path = os.path.join(s.capture_dir, f"tv_{uuid.uuid4().hex}.png")
    try:
        # -x: silent. -R x,y,w,h: capture exactly that region (the TV window).
        cap = subprocess.run(["screencapture", "-x", f"-R{x},{y},{w},{h}", path],
                             capture_output=True, text=True, timeout=10)
        if cap.returncode != 0 or not os.path.exists(path):
            return {"error": f"screencapture failed: {cap.stderr.strip()}",
                    "hint": "Grant Screen Recording permission, then retry."}
        with open(path, "rb") as fh:
            data = fh.read()
    finally:
        try:
            if os.path.exists(path):
                os.remove(path)  # don't leave the user's chart on disk
        except OSError:
            pass

    sym = read_symbol()
    return {
        "format": "png",
        "base64": base64.b64encode(data).decode("ascii"),
        "bytes": len(data),
        "region": {"x": x, "y": y, "w": w, "h": h},
        "symbol": sym.get("symbol"),
        "interval": sym.get("interval"),
        "note": "Captured only the TradingView window. The PNG was deleted from disk "
                "immediately after encoding; it is not uploaded anywhere by this tool.",
    }


# ── alerts (read-only, best-effort) ──────────────────────────────────────────────
_ALERT_HINT = re.compile(r"(cross|above|below|>=|<=|alert|once|every time|greater|less)", re.I)


def read_alerts() -> dict:
    """READ-ONLY, best-effort dump of visible alert-like text. Never creates,
    modifies, or deletes an alert — there is no code path that could."""
    try:
        out = _run("read_alerts.applescript", timeout=10)
    except Exception as e:
        return {"alerts": [], "readable": False, "error": str(e), "hint": _PERM_HINT,
                "note": "READ-ONLY: this tool can never create or modify an alert."}

    if not out or out.startswith("ERR:"):
        return {"alerts": [], "readable": False,
                "note": "Could not read the alerts panel (TradingView UI scripting is "
                        "version-fragile). This means 'could not read', not 'no alerts'. "
                        "This tool is read-only and never modifies alerts.",
                "hint": _PERM_HINT}

    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    alerts = [ln for ln in lines if _ALERT_HINT.search(ln)]
    return {
        "alerts": alerts,
        "readable": True,
        "scanned_lines": len(lines),
        "note": "Best-effort READ of on-screen alert text. This tool is read-only by "
                "construction — it cannot create, modify, or delete any alert.",
    }
