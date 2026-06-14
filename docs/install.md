# Install

## 1. Install the server

```bash
pipx install claude-tradingview-mcp        # isolated, recommended
# or
uv tool install claude-tradingview-mcp
# or from source
git clone https://github.com/hmatrades/claude-tradingview-mcp
cd claude-tradingview-mcp && pip install -e .
```

## 2. Register with your MCP client

### Claude Code

```bash
claude mcp add tradingview claude-tradingview-mcp
```

### Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`
(see [`examples/claude-desktop-config.json`](../examples/claude-desktop-config.json)):

```json
{
  "mcpServers": {
    "tradingview": {
      "command": "claude-tradingview-mcp"
    }
  }
}
```

If you installed from source without the console script, use:

```json
{
  "mcpServers": {
    "tradingview": {
      "command": "python",
      "args": ["-m", "claude_tradingview_mcp.server"]
    }
  }
}
```

## 3. Grant macOS permissions

System Settings → Privacy & Security →

- **Accessibility** → enable the app running the server (Terminal, iTerm, or Claude
  Desktop).
- **Screen Recording** → enable the same app (needed for `screenshot_chart`).

You'll also see a one-time **Automation** prompt the first time it talks to
TradingView — allow it.

## 4. Try it

Open the TradingView **desktop** app, chart any symbol, then ask Claude:

> "What's on my screen?"

## Configuration (optional)

| Env var | Default | Meaning |
|---|---|---|
| `TV_APP_NAME` | `TradingView` | macOS process name, if your app differs |
| `TV_CAPTURE_DIR` | `/tmp` | where the transient screenshot is written then deleted |

## Troubleshooting

- **`... is not running`** — open the TradingView desktop app (not the browser).
- **`could not read window bounds` / blank screenshot** — grant Screen Recording, then
  fully quit and reopen the host app so the permission takes effect.
- **`no OHLC data`** — the ticker isn't on yfinance; pass an explicit `symbol`.
