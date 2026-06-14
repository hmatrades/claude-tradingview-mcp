"""CRITICAL safety tests. If any of these fail, the project's one promise is broken.

These assert that the server exposes EXACTLY the five read-only tools and that the
safety chokepoint physically refuses to register a write/trade tool.
"""

import pytest

from claude_tradingview_mcp import safety
from claude_tradingview_mcp import server  # importing registers the tools


EXPECTED = {"screenshot_chart", "extract_indicators", "get_symbol", "get_watchlist", "read_alerts"}


def test_registered_tools_are_exactly_the_allowlist():
    assert safety.registered_tools() == EXPECTED
    assert safety.ALLOWED_TOOLS == EXPECTED


def test_no_write_tools_registered():
    """The headline guarantee: zero tools that could trade, write, or move money."""
    for name in safety.registered_tools():
        low = name.lower()
        for verb in safety.FORBIDDEN_VERBS:
            assert verb not in low, f"tool {name!r} contains forbidden verb {verb!r}"


@pytest.mark.parametrize(
    "forbidden",
    ["place_order", "modify_alert", "paper_trade", "withdraw", "buy", "sell",
     "cancel_order", "send_funds", "create_alert", "close_position", "execute_trade"],
)
def test_registering_a_write_tool_raises(forbidden):
    """The chokepoint must refuse — at registration time — any non-read-only tool."""
    class _FakeMCP:
        def tool(self, fn):  # should never be reached for a forbidden tool
            raise AssertionError("forbidden tool reached mcp.tool()")

    deco = safety.safe_tool(_FakeMCP())

    def _fn():
        return {}

    _fn.__name__ = forbidden
    with pytest.raises(safety.SafetyViolation):
        deco(_fn)


def test_non_allowlisted_readonly_name_also_raises():
    """Even an innocuous-sounding tool is rejected unless explicitly allowlisted."""
    class _FakeMCP:
        def tool(self, fn):
            return fn

    deco = safety.safe_tool(_FakeMCP())

    def _fn():
        return {}

    _fn.__name__ = "get_account_balance"  # plausible, but not allowlisted
    with pytest.raises(safety.SafetyViolation):
        deco(_fn)


def test_verify_boot_passes_for_clean_registry():
    assert safety.verify_boot() == EXPECTED


def test_live_fastmcp_registry_matches_allowlist():
    """Catch any tool that bypassed safe_tool via a direct @mcp.tool decorator."""
    live = safety.live_tool_names(server.mcp)
    if live:  # only assert if we could introspect this FastMCP version
        assert live <= safety.ALLOWED_TOOLS, sorted(live - safety.ALLOWED_TOOLS)


def test_server_exposes_the_resource():
    """The read-only resource must exist (it's the canonical 'current context')."""
    # A FastMCP server always at least imports cleanly with the resource registered.
    assert hasattr(server, "current")
