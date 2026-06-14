# How it works

TradingView's desktop app exposes no public API. So this server reads what macOS
hands any app for free, and nothing more.

## The read path

```
Claude  ──MCP──▶  server.py  ──▶  tradingview.py  ──osascript──▶  TradingView window
                      │                  │                              (read only)
                      │                  └── screencapture -R x,y,w,h ──▶ PNG (then deleted)
                      └── market_data.py ──https──▶ yfinance (public OHLC) ──▶ indicators.py
```

1. **`get_symbol()`** runs `applescript/get_symbol.applescript`, which returns
   `name of front window`. `parsers/title.py` turns `"AAPL · 1D · NASDAQ — TradingView"`
   into `{symbol, exchange, interval}`.
2. **`screenshot_chart()`** reads the window's `position` and `size` via AppleScript,
   then `screencapture -x -R x,y,w,h` captures **only that rectangle** — your
   TradingView window, not the whole screen, not other apps. The PNG is base64-encoded
   and the temp file is deleted immediately.
3. **`extract_indicators()`** fetches public OHLC candles from yfinance for the charted
   symbol and computes the bundle in `indicators.py` (pure pandas). It reads market
   data; it cannot trade.
4. **`get_watchlist()`** reads `name of every window` (a permission-light proxy for the
   symbols you have open).
5. **`read_alerts()`** reads visible static text in the window, best-effort. It never
   opens the alert dialog or presses a button.

## What it cannot do

There is no AppleScript here that clicks, types, or sends a keystroke, and no Python
that calls a broker. The capability simply isn't in the codebase — see
[threat-model.md](threat-model.md).

## Why AppleScript and not a TradingView integration

Because there is no TradingView desktop API. The window title + a region screenshot are
the highest-signal, lowest-privilege things available — and they're exactly what a
human glances at. That's the unfair advantage: Claude sees the chart you see.
