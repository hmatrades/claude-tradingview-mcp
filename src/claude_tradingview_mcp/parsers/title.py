"""Parse a TradingView window title into {symbol, exchange, interval}.

TradingView exposes no API. The one thing the OS hands us for free is the front
window's title bar, which TradingView populates with the charted symbol. This
parser is defensive: it returns whatever it can and leaves ``symbol`` ``None`` when
nothing usable is present, so the caller can fall back to asking the user.
"""

from __future__ import annotations

import re

_TV_SUFFIX = re.compile(r"\s*[—\-|]\s*TradingView\b")
_SEP = re.compile(r"\s*[·•,]\s*")
_TICKER_OK = re.compile(r"^[A-Z0-9][A-Z0-9.\-:&]{0,19}$")
_TICKER_ANY = re.compile(r"\b[A-Z0-9][A-Z0-9.\-]{0,14}\b")


def parse_title(title: str) -> dict:
    """Handle the common title shapes, e.g.::

        "TSLA · 1D · NASDAQ — TradingView"
        "NASDAQ:TSLA, 1D — TradingView"
        "SATS / Aiden Chart — TradingView"   (desktop layout-name form)
    """
    raw = (title or "").strip()
    raw = _TV_SUFFIX.split(raw, maxsplit=1)[0].strip()

    # Desktop app titles are "SYMBOL / <chart layout name>" — keep the symbol head.
    if " / " in raw:
        raw = raw.split(" / ", 1)[0].strip()

    parts = [p.strip() for p in _SEP.split(raw) if p.strip()]
    symbol = exchange = interval = None

    if parts:
        first = parts[0]
        if ":" in first:  # EXCHANGE:SYMBOL
            ex, _, sym = first.partition(":")
            exchange = ex.strip().upper() or None
            symbol = sym.strip().upper() or None
        else:
            symbol = first.strip().upper() or None
        if len(parts) >= 2:
            interval = parts[1].strip() or None
        if len(parts) >= 3 and not exchange:
            exchange = parts[2].strip().upper() or None

    if symbol and not _TICKER_OK.match(symbol):
        tok = _TICKER_ANY.search(raw.upper())
        symbol = tok.group(0) if tok else None

    return {"symbol": symbol, "exchange": exchange, "interval": interval}
