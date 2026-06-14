# Push instructions

This repo is committed locally on `main` but **not pushed**. Run these yourself when
ready.

## 1. Create the GitHub repo + push

```bash
cd /Users/amh/Developer/_public-staging/claude-tradingview-mcp

gh repo create hmatrades/claude-tradingview-mcp \
  --public \
  --source=. \
  --remote=origin \
  --description "Let Claude see your TradingView desktop charts via AppleScript. Read-only by construction — it can never place a trade." \
  --push
```

## 2. Add discovery topics (SEO — this is where the trend traffic comes from)

```bash
gh repo edit hmatrades/claude-tradingview-mcp \
  --add-topic mcp \
  --add-topic model-context-protocol \
  --add-topic claude \
  --add-topic claude-desktop \
  --add-topic tradingview \
  --add-topic trading \
  --add-topic technical-analysis \
  --add-topic applescript \
  --add-topic macos \
  --add-topic read-only \
  --add-topic ai-agents \
  --add-topic fintech
```

## 3. Before you announce

- [ ] Record `docs/media/demo.gif` (the screenshot → read loop) and the 60s video.
- [ ] Enable GitHub Sponsors for `hmatrades` (FUNDING.yml already points at it).
- [ ] Set up PyPI Trusted Publishing for `claude-tradingview-mcp` (environment `pypi`),
      then `git tag v0.1.0 && git push --tags` to trigger `release.yml`.
- [ ] Confirm CI is green on macOS runners (the `safety-gate` job is the headline).

## 4. Launch

- HN **Show HN** (see suggested title in the build report).
- r/algotrading, r/ClaudeAI, the MCP servers directory / awesome-mcp-servers PR.
- Lead every post with the safety angle + the screenshot demo.

## Pre-push sanity

```bash
.venv/bin/python -m pytest -q          # 29 passing
git log --oneline -1                    # the single v0.1 commit
git remote -v                           # should be empty until step 1
```
