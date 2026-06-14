"""Settings, read once from the environment. No secrets, no API keys — this bridge
talks to nothing that needs authentication. The only knob is the app name (in case
your TradingView desktop process is named differently)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    tv_app_name: str       # macOS process name of the TradingView desktop app
    capture_dir: str       # where transient screenshots are written then deleted


def get_settings() -> Settings:
    return Settings(
        tv_app_name=os.getenv("TV_APP_NAME", "TradingView").strip() or "TradingView",
        capture_dir=os.getenv("TV_CAPTURE_DIR", "/tmp").strip() or "/tmp",
    )
