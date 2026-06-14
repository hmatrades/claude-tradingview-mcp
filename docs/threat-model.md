# Threat model

The single promise of this project: **Claude can see your charts; it can never trade
them.** This document explains how that's guaranteed structurally, not by good intentions.

## The guarantee: read-only by construction

Every MCP tool registers through one chokepoint —
[`safety.safe_tool`](../src/claude_tradingview_mcp/safety.py). It enforces:

1. **A hardcoded allowlist** (`ALLOWED_TOOLS`) of exactly five read-only tools.
2. **A forbidden-verb scan**: any tool whose name contains `order`, `trade`, `buy`,
   `sell`, `withdraw`, `transfer`, `place`, `cancel`, `modify`, `execute`, `paper`,
   `position`, `send`, … (case-insensitive) is rejected — even if someone adds it to
   the allowlist by mistake.

Both checks raise `SafetyViolation` **at import/boot time**, before the server can
accept a request. There is no environment variable, flag, or config that disables this.
`server.main()` re-runs the audit (`verify_boot()`) and also inspects FastMCP's live
registry to catch a tool that tried to bypass `safe_tool` via a direct `@mcp.tool`.

`tests/test_safety.py` asserts the registry is exactly the five tools and that the gate
rejects `place_order`, `modify_alert`, `paper_trade`, `withdraw`, and friends. CI runs
it on every push.

## Data exposure

| Asset | Exposure | Mitigation |
|---|---|---|
| Your chart image | sent to your MCP client (Claude) to analyze | captured locally; temp PNG deleted immediately after encoding; not uploaded by this tool |
| Charted symbol / watchlist | returned to Claude | window titles only; no account data |
| Market data | yfinance HTTPS read | public OHLC; no auth, no account linkage |
| Broker / funds | **none** | this server never connects to a broker |

## macOS permissions it needs (and why)

- **Accessibility** — to read window titles and geometry via System Events.
- **Screen Recording** — for `screencapture` of the TradingView window.

Both are read capabilities. The server cannot grant itself more.

## Residual risks (honest list)

- **Prompt injection via chart text.** If your chart contains adversarial text, Claude
  reads it. This server can't act on it (no write tools), but your *other* MCP servers
  might — keep write-capable servers mindful of cross-tool instructions.
- **A malicious fork** could add write tools — but not without removing `safety.py` and
  the CI test, which is a loud, reviewable change. Pin to this repo / a release tag.
- **Watchlist & alert reads are best-effort** UI scripting and may return nothing on
  some TradingView versions; an empty result means "couldn't read", never "act anyway".

## Reporting

Found a way to make it write? That's a critical bug — open a security issue. We treat
any path to a write/trade action as a release blocker.
