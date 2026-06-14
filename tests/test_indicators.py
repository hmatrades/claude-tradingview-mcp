"""Indicator tests on synthetic OHLC — pure pandas, no network, no AGPL."""

import numpy as np
import pandas as pd

from claude_tradingview_mcp import indicators


def _synthetic(n=300, seed=7):
    rng = np.random.default_rng(seed)
    # a gently trending random walk so EMAs/RSI are well-defined
    close = 100 + np.cumsum(rng.normal(0.05, 1.0, n))
    high = close + rng.uniform(0.1, 1.0, n)
    low = close - rng.uniform(0.1, 1.0, n)
    open_ = close + rng.normal(0, 0.5, n)
    vol = rng.uniform(1e5, 5e5, n)
    idx = pd.date_range("2024-01-01", periods=n, freq="D")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": vol}, index=idx)


def test_bundle_has_all_indicators():
    df = _synthetic()
    out = indicators.compute(df)
    for key in ("rsi", "ema20", "ema50", "ema200", "macd", "atr", "bbands", "vwap", "supertrend"):
        assert key in out


def test_rsi_in_range():
    out = indicators.compute(_synthetic())
    rsi = out["rsi"]["value"]
    assert rsi is None or 0.0 <= rsi <= 100.0


def test_bollinger_ordering():
    out = indicators.compute(_synthetic())
    bb = out["bbands"]
    assert bb["lower"] <= bb["mid"] <= bb["upper"]


def test_supertrend_direction_is_up_or_down():
    out = indicators.compute(_synthetic())
    assert out["supertrend"]["direction"] in ("up", "down", None)


def test_signals_and_verdict_are_strings():
    df = _synthetic()
    out = indicators.compute(df)
    last = float(df["close"].iloc[-1])
    sig = indicators.signals(out, last)
    assert set(sig) >= {"trend", "rsi_zone", "macd_momentum", "supertrend", "bollinger"}
    v = indicators.verdict(sig)
    assert "not financial advice" in v.lower()


def test_no_agpl_import():
    """Guard: importing indicators must not pull in openalgo (AGPL). Pure pandas only."""
    import sys
    import claude_tradingview_mcp.indicators  # noqa: F401
    assert "openalgo" not in sys.modules
