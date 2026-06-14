"""Technical-indicator bundle — pure pandas, zero AGPL.

The original openalgo-bridge could use openalgo's Numba ``ta`` engine, which is
**AGPL**. This read-only fork deliberately drops that dependency and ships only the
operator's own pandas formulas (MIT), so the whole project stays permissively
licensed. Inputs are a normalized OHLCV DataFrame with lowercase columns
(open/high/low/close/volume) and a DatetimeIndex.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


# ── formulas ────────────────────────────────────────────────────────────────────
def m_ema(close: pd.Series, span: int) -> pd.Series:
    return close.ewm(span=span, adjust=False, min_periods=span).mean()


def m_rsi(close: pd.Series, window: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    avg_loss = loss.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def m_macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    ema_fast = close.ewm(span=fast, adjust=False, min_periods=fast).mean()
    ema_slow = close.ewm(span=slow, adjust=False, min_periods=slow).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False, min_periods=signal).mean()
    return macd, sig, macd - sig


def m_bbands(close: pd.Series, window: int = 20, n_std: float = 2.0):
    ma = close.rolling(window=window, min_periods=window).mean()
    std = close.rolling(window=window, min_periods=window).std(ddof=0)
    return ma + n_std * std, ma, ma - n_std * std


def m_vwap(df: pd.DataFrame) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3
    vol = df["volume"].fillna(0)
    return (tp * vol).cumsum() / vol.cumsum().replace(0, np.nan)


def m_atr(df: pd.DataFrame, window: int = 14) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    prev = close.shift(1)
    tr = pd.concat([(high - low), (high - prev).abs(), (low - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()


def m_supertrend(df: pd.DataFrame, period: int = 10, mult: float = 3.0):
    """Pure-pandas Supertrend (replaces the AGPL openalgo.ta version).

    Returns (supertrend_series, direction_series) where direction is +1 (up) / -1
    (down). Standard ATR-band construction with the usual carry-forward rule.
    """
    atr = m_atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2
    upper = hl2 + mult * atr
    lower = hl2 - mult * atr
    close = df["close"]

    st = pd.Series(index=df.index, dtype="float64")
    direction = pd.Series(index=df.index, dtype="float64")
    final_upper = upper.copy()
    final_lower = lower.copy()

    for i in range(len(df)):
        if i == 0 or math.isnan(atr.iloc[i]):
            st.iloc[i] = np.nan
            direction.iloc[i] = 1.0
            continue
        # carry the band forward unless price has broken through it
        if close.iloc[i - 1] <= final_upper.iloc[i - 1]:
            final_upper.iloc[i] = min(upper.iloc[i], final_upper.iloc[i - 1])
        if close.iloc[i - 1] >= final_lower.iloc[i - 1]:
            final_lower.iloc[i] = max(lower.iloc[i], final_lower.iloc[i - 1])

        prev_dir = direction.iloc[i - 1]
        if close.iloc[i] > final_upper.iloc[i - 1]:
            direction.iloc[i] = 1.0
        elif close.iloc[i] < final_lower.iloc[i - 1]:
            direction.iloc[i] = -1.0
        else:
            direction.iloc[i] = prev_dir
        st.iloc[i] = final_lower.iloc[i] if direction.iloc[i] > 0 else final_upper.iloc[i]

    return st, direction


# ── helpers ───────────────────────────────────────────────────────────────────
def _last(x) -> float:
    a = np.asarray(x, dtype="float64").ravel()
    a = a[~np.isnan(a)]
    return float(a[-1]) if a.size else float("nan")


def _clean(v):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(v, 4)


def compute(df: pd.DataFrame) -> dict:
    """Indicator bundle for a normalized OHLCV DataFrame."""
    close, high, low = df["close"], df["high"], df["low"]
    out: dict = {}

    out["rsi"] = {"value": _clean(_last(m_rsi(close, 14)))}
    for span in (20, 50, 200):
        out[f"ema{span}"] = {"value": _clean(_last(m_ema(close, span)))}

    macd, sig, hist = m_macd(close)
    out["macd"] = {"macd": _clean(_last(macd)), "signal": _clean(_last(sig)), "hist": _clean(_last(hist))}

    out["atr"] = {"value": _clean(_last(m_atr(df, 14)))}

    bu, bm, bl = m_bbands(close)
    bu_v, bm_v, bl_v = _last(bu), _last(bm), _last(bl)
    last_close = _last(close)
    pct_b = ((last_close - bl_v) / (bu_v - bl_v) * 100) if (bu_v - bl_v) else float("nan")
    out["bbands"] = {"upper": _clean(bu_v), "mid": _clean(bm_v), "lower": _clean(bl_v), "pct_b": _clean(pct_b)}

    out["vwap"] = {"value": _clean(_last(m_vwap(df)))}

    try:
        st_val, st_dir = m_supertrend(df)
        d = _last(st_dir)
        out["supertrend"] = {"value": _clean(_last(st_val)),
                             "direction": ("up" if d > 0 else "down" if d < 0 else None)}
    except Exception:
        out["supertrend"] = {"value": None, "direction": None}

    return out


def signals(ind: dict, last: float) -> dict:
    """Plain-language signal read derived from the indicator bundle."""
    ema50 = (ind.get("ema50") or {}).get("value")
    ema200 = (ind.get("ema200") or {}).get("value")
    rsi = (ind.get("rsi") or {}).get("value")
    hist = (ind.get("macd") or {}).get("hist")
    st_dir = (ind.get("supertrend") or {}).get("direction")
    pct_b = (ind.get("bbands") or {}).get("pct_b")

    if ema50 is not None and ema200 is not None:
        trend = "uptrend" if (last > ema50 > ema200) else "downtrend" if (last < ema50 < ema200) else "mixed"
        cross = "golden (50>200)" if ema50 > ema200 else "death (50<200)"
    else:
        trend, cross = "unknown", "unknown"

    if rsi is None:
        rsi_zone = "unknown"
    elif rsi >= 70:
        rsi_zone = "overbought"
    elif rsi <= 30:
        rsi_zone = "oversold"
    else:
        rsi_zone = "neutral"

    momentum = "unknown" if hist is None else ("bullish" if hist >= 0 else "bearish")
    bb_pos = "unknown" if pct_b is None else ("upper-band" if pct_b > 80 else "lower-band" if pct_b < 20 else "mid-band")

    return {"trend": trend, "ema_cross": cross, "rsi_zone": rsi_zone,
            "macd_momentum": momentum, "supertrend": st_dir or "unknown", "bollinger": bb_pos}


def verdict(sig: dict) -> str:
    bull = sum([sig["trend"] == "uptrend", sig["macd_momentum"] == "bullish",
                sig["supertrend"] == "up", sig["rsi_zone"] in ("neutral", "oversold")])
    bear = sum([sig["trend"] == "downtrend", sig["macd_momentum"] == "bearish",
                sig["supertrend"] == "down", sig["rsi_zone"] in ("neutral", "overbought")])
    bias = "leaning bullish" if bull > bear else "leaning bearish" if bear > bull else "mixed / no clear edge"
    return (f"{bias} — trend {sig['trend']}, MACD {sig['macd_momentum']}, RSI {sig['rsi_zone']}, "
            f"supertrend {sig['supertrend']}, price at {sig['bollinger']}. "
            "(Analysis only — not financial advice. This tool cannot and will not trade.)")
