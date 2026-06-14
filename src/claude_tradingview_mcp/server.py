"""claude-tradingview-mcp — let Claude *see* your TradingView charts, never trade them.

A FastMCP stdio server exposing five READ-ONLY tools and one resource. Every tool is
registered through ``safety.safe_tool``, which refuses to register anything that
isn't on the hardcoded allowlist. ``safety.verify_boot()`` runs before the server
starts and aborts if the registry has drifted. There is no place_order, no
modify_alert, no paper_trade, no withdraw — by construction, not by convention.

    Run:  python -m claude_tradingview_mcp.server
"""

from __future__ import annotations

from fastmcp import FastMCP

from . import indicators, market_data, safety, tradingview

INSTRUCTIONS = (
    "Read-only bridge to the TradingView desktop app (macOS). Claude can SEE your "
    "charts; it can never trade them. Typical flow: get_symbol() to learn what you're "
    "charting, screenshot_chart() to look at the actual chart, extract_indicators() "
    "for an RSI/EMA/MACD/ATR/Bollinger/Supertrend read. There are NO order, alert-write, "
    "or money-movement tools — this server is read-only by construction (see safety.py)."
)

mcp = FastMCP("claude-tradingview-mcp", instructions=INSTRUCTIONS)


@safety.safe_tool(mcp)
def get_symbol() -> dict:
    """Read the symbol + timeframe currently charted in the TradingView desktop app.

    Returns {symbol, exchange, interval, raw_title}. On a permission/parse failure
    returns {error, hint, raw_title} — then just ask the user for the ticker.
    """
    return tradingview.read_symbol()


@safety.safe_tool(mcp)
def get_watchlist() -> dict:
    """Read the symbols TradingView currently exposes (one per open chart window).

    Returns {symbols: [{symbol, exchange, interval, raw_title}], count}. Read-only.
    """
    syms = tradingview.read_all_symbols()
    return {"symbols": syms, "count": len(syms)}


@safety.safe_tool(mcp)
def screenshot_chart() -> dict:
    """Capture ONLY the TradingView window and return a base64 PNG of your chart.

    The chart stays on your machine: the file is deleted from disk immediately after
    encoding, and this tool uploads nothing. Returns {format, base64, bytes, region,
    symbol, interval, note} or {error, hint}.
    """
    return tradingview.screenshot()


@safety.safe_tool(mcp)
def extract_indicators(symbol: str = "", interval: str = "", lookback: int = 200) -> dict:
    """Compute a technical-indicator bundle for the charted (or given) symbol.

    Reads PUBLIC historical candles (yfinance) and computes RSI, EMA20/50/200, MACD,
    ATR, Bollinger, VWAP, Supertrend — plus plain-language signals and a verdict. This
    reads market data only; it cannot and will not place a trade. If symbol/interval
    are omitted, they're read from the current TradingView window.
    """
    if not symbol or not interval:
        cur = tradingview.read_symbol()
        symbol = symbol or (cur.get("symbol") or "")
        interval = interval or (cur.get("interval") or "D")
    if not symbol:
        return {"error": "no symbol charted and none provided",
                "hint": "Chart a symbol in TradingView or pass symbol='AAPL'."}
    try:
        df = market_data.fetch_ohlc(symbol, interval, lookback)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}",
                "hint": "Check the ticker; some symbols aren't on yfinance."}
    ind = indicators.compute(df)
    last = float(df["close"].iloc[-1])
    prev = float(df["close"].iloc[-2]) if len(df) > 1 else last
    sig = indicators.signals(ind, last)
    return {
        "symbol": symbol.upper(),
        "interval": interval,
        "bars": int(len(df)),
        "as_of": str(df.index[-1]),
        "last_price": round(last, 4),
        "change": round(last - prev, 4),
        "change_pct": round(((last - prev) / prev * 100) if prev else 0.0, 2),
        "indicators": ind,
        "signals": sig,
        "verdict": indicators.verdict(sig),
        "data_source": "yfinance (public OHLC, read-only)",
    }


@safety.safe_tool(mcp)
def read_alerts() -> dict:
    """READ-ONLY, best-effort read of your visible TradingView alert configs.

    Returns {alerts, readable, note}. This tool can NEVER create, modify, arm, or
    delete an alert — there is no such code path.
    """
    return tradingview.read_alerts()


@mcp.resource("tradingview://current")
def current() -> dict:
    """The current TradingView context as a resource: charted symbol + open windows.
    Read-only snapshot for clients that prefer a resource over a tool call.
    """
    sym = tradingview.read_symbol()
    return {"current": sym, "watchlist": tradingview.read_all_symbols()}


def main() -> None:
    # Boot-time safety audit: abort if anything outside the allowlist registered, or
    # if any registered tool name collides with a forbidden trade/write verb.
    registered = safety.verify_boot()
    # Belt-and-suspenders: also check FastMCP's live registry for bypasses.
    live = safety.live_tool_names(mcp)
    if live and not live <= safety.ALLOWED_TOOLS:
        raise safety.SafetyViolation(
            f"FastMCP registry contains non-allowlisted tools: "
            f"{sorted(live - safety.ALLOWED_TOOLS)}"
        )
    assert registered == safety.ALLOWED_TOOLS, registered
    try:
        mcp.run(show_banner=False)
    except TypeError:
        mcp.run()


if __name__ == "__main__":
    main()
