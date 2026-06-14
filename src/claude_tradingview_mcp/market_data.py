"""Read-only OHLC fetch via yfinance, for the indicator math.

This is the *only* network call in the project, and it is strictly read: public
historical candles for a ticker. It never authenticates, never touches a broker,
and never sends an order anywhere. If yfinance is unavailable or the symbol is
unknown, ``fetch_ohlc`` raises and the caller degrades gracefully.

The chart *image* never comes from here — that comes from your actual TradingView
window (see ``tradingview.screenshot``). This module only supplies numbers.
"""

from __future__ import annotations

import pandas as pd

# TradingView interval token -> (yfinance interval, yfinance period).
_INTERVAL_MAP = {
    "1": ("1m", "5d"), "1m": ("1m", "5d"), "3": ("2m", "5d"), "5": ("5m", "1mo"),
    "5m": ("5m", "1mo"), "15": ("15m", "1mo"), "15m": ("15m", "1mo"),
    "30": ("30m", "1mo"), "30m": ("30m", "1mo"), "60": ("60m", "3mo"),
    "1h": ("60m", "3mo"), "h": ("60m", "3mo"), "120": ("90m", "3mo"),
    "d": ("1d", "1y"), "1d": ("1d", "1y"), "day": ("1d", "1y"),
    "w": ("1wk", "5y"), "1w": ("1wk", "5y"), "week": ("1wk", "5y"),
    "m": ("1mo", "10y"), "1mo": ("1mo", "10y"), "month": ("1mo", "10y"),
}


def _map_interval(interval: str) -> tuple[str, str]:
    return _INTERVAL_MAP.get((interval or "D").strip().lower(), ("1d", "1y"))


def fetch_ohlc(symbol: str, interval: str = "D", lookback: int = 200) -> pd.DataFrame:
    """Return a normalized lowercase OHLCV DataFrame (DatetimeIndex), most-recent
    ``lookback`` bars. Raises on empty/unknown symbol."""
    import yfinance as yf  # imported lazily so `import safety` stays dependency-free

    yf_interval, period = _map_interval(interval)
    df = yf.Ticker(symbol).history(period=period, interval=yf_interval, auto_adjust=False)
    if df is None or df.empty:
        raise ValueError(f"no OHLC data for {symbol!r} ({interval})")

    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    return df.tail(max(lookback, 60))
