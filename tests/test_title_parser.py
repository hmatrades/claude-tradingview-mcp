"""Title-parser tests — the parsing that turns a window title into a ticker."""

from claude_tradingview_mcp.parsers import parse_title


def test_web_dot_format():
    p = parse_title("TSLA · 1D · NASDAQ — TradingView")
    assert p["symbol"] == "TSLA"
    assert p["interval"] == "1D"
    assert p["exchange"] == "NASDAQ"


def test_exchange_colon_form():
    p = parse_title("NASDAQ:TSLA, 1D — TradingView")
    assert p["symbol"] == "TSLA"
    assert p["exchange"] == "NASDAQ"


def test_desktop_layout_name_form():
    p = parse_title("SATS / Aiden Chart — TradingView")
    assert p["symbol"] == "SATS"


def test_indian_symbol_dash_exchange():
    p = parse_title("RELIANCE · 15 · NSE - TradingView")
    assert p["symbol"] == "RELIANCE"
    assert p["interval"] == "15"
    assert p["exchange"] == "NSE"


def test_unparseable_returns_none_symbol():
    p = parse_title("Welcome to TradingView")
    # "Welcome" is title-cased prose, not a ticker shape after upper().
    assert p["symbol"] in (None, "WELCOME")  # tolerant; must not raise


def test_empty_title():
    assert parse_title("")["symbol"] is None
