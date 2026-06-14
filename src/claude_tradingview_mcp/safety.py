"""Read-only **by construction**.

This module is the single chokepoint through which every MCP tool must register.
The allowlist below is HARDCODED. Registering any tool whose name is not in
``ALLOWED_TOOLS`` — or whose name merely *contains* a trade/write verb — raises
``SafetyViolation`` at import time, before the server can accept a single request.

There is no flag, no environment variable, and no config file that turns this off.
If you fork this project and add a write tool, the server will refuse to boot. That
is the entire safety model, and it is deliberately impossible to disable politely.

See ``docs/threat-model.md`` for the reasoning.
"""

from __future__ import annotations

# ── The allowlist. Every tool the server exposes. Read-only, all of it. ──────────
ALLOWED_TOOLS: frozenset[str] = frozenset(
    {
        "screenshot_chart",   # capture the TradingView window → PNG (stays local)
        "extract_indicators", # compute RSI/EMA/MACD/... from public OHLC (read)
        "get_symbol",         # read the charted symbol + timeframe from the title
        "get_watchlist",      # read symbols TradingView currently exposes
        "read_alerts",        # read alert configs — NEVER create/modify/delete
    }
)

# Defense in depth: any tool name containing one of these substrings (case-
# insensitive) is rejected even if a future contributor mistakenly adds it to
# ALLOWED_TOOLS. The bridge has no business naming a tool any of these.
FORBIDDEN_VERBS: tuple[str, ...] = (
    "order", "trade", "buy", "sell", "withdraw", "deposit", "transfer",
    "place", "cancel", "modify", "execute", "submit", "paper", "position",
    "long", "leverage", "approve", "sign", "send", "delete", "create", "write",
)


class SafetyViolation(RuntimeError):
    """Raised the instant a non-read-only tool tries to register. Fatal by design."""


_registered: set[str] = set()


def _check_name(name: str) -> None:
    """The gate. Raises unless ``name`` is an allowlisted, verb-clean read tool."""
    low = name.lower()
    for verb in FORBIDDEN_VERBS:
        if verb in low:
            raise SafetyViolation(
                f"tool {name!r} contains forbidden verb {verb!r} — "
                "claude-tradingview-mcp is read-only by construction and will not "
                "register any tool that could write, trade, or move money."
            )
    if name not in ALLOWED_TOOLS:
        raise SafetyViolation(
            f"tool {name!r} is not in the hardcoded allowlist "
            f"{sorted(ALLOWED_TOOLS)}. Add it to safety.ALLOWED_TOOLS only if it is "
            "genuinely read-only — and expect the PR to be scrutinized."
        )


def safe_tool(mcp):
    """Decorator factory. Use this — never ``@mcp.tool`` directly — so every tool
    passes the gate. ``@safe_tool(mcp)`` above a function registers it iff allowed.
    """

    def deco(fn):
        _check_name(fn.__name__)
        _registered.add(fn.__name__)
        return mcp.tool(fn)

    return deco


def verify_boot() -> frozenset[str]:
    """Boot-time audit, called from ``server.main`` before ``mcp.run``.

    Re-checks every registered tool against the gate and asserts the registry is
    exactly the allowlist — nothing extra slipped in, nothing forbidden collided.
    Returns the registered set. Raises ``SafetyViolation`` on any drift.
    """
    for name in sorted(_registered):
        _check_name(name)
    extra = _registered - ALLOWED_TOOLS
    if extra:
        raise SafetyViolation(f"unexpected tools registered: {sorted(extra)}")
    return frozenset(_registered)


def registered_tools() -> frozenset[str]:
    """Tools that have registered through the chokepoint so far."""
    return frozenset(_registered)


def live_tool_names(mcp) -> set[str]:
    """Best-effort read of FastMCP's *actual* registry, to catch any tool that
    bypassed ``safe_tool`` by calling ``@mcp.tool`` directly. Version-tolerant.
    """
    mgr = getattr(mcp, "_tool_manager", None)
    tools = getattr(mgr, "_tools", None)
    if isinstance(tools, dict):
        return set(tools.keys())
    # Fallback: async API (FastMCP 2.x). Only used in tests.
    try:
        import asyncio

        result = asyncio.run(mcp.get_tools())
        if isinstance(result, dict):
            return set(result.keys())
    except Exception:
        pass
    return set()
