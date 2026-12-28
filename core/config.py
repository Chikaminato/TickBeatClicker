"""Configuration management and JSON persistence."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

APP_NAME = "TICK / BEAT 连点器"
APP_VERSION = "1.0.2"
APP_ID = "TickBeat.AutoClicker.v1"


def resource_path(*parts: str) -> Path:
    """Resolve bundled asset paths for both source and PyInstaller exe runs."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


def get_app_icon_path() -> Path:
    """Return path to the multi-size transparent .ico file."""
    return resource_path("assets", "icon.ico")


def get_config_dir() -> Path:
    """Return per-user config directory under %APPDATA%\\TickBeatClicker."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "TickBeatClicker"
    return Path.home() / ".tickbeatclicker"


CONFIG_PATH = get_config_dir() / "settings.json"


@dataclass
class AppSettings:
    """User-configurable settings persisted locally."""

    # Basic clicker settings
    interval_ms: int = 100
    mouse_button: str = "left"  # "left" | "middle" | "right"
    always_on_top: bool = True

    # Advanced anti-detection / automation settings
    random_delay_enabled: bool = False
    random_delay_ms: int = 15  # +/- jitter in ms
    click_limit_enabled: bool = False
    click_limit: int = 100
    lock_position_enabled: bool = False
    lock_x: int = 0
    lock_y: int = 0

    # Recorder playback settings
    playback_loops: int = 1  # 0 = infinite loop
    playback_speed: float = 1.0

    # Custom global hotkeys
    hotkey_click: str = "F6"
    hotkey_record: str = "F7"
    hotkey_playback: str = "F8"

    def clamped(self) -> "AppSettings":
        """Clamp numeric fields to safe operating ranges."""
        self.interval_ms = max(10, min(2000, int(self.interval_ms)))
        if self.mouse_button not in ("left", "middle", "right"):
            self.mouse_button = "left"
        self.random_delay_ms = max(0, min(500, int(self.random_delay_ms)))
        self.click_limit = max(1, min(1_000_000, int(self.click_limit)))
        self.playback_loops = max(0, min(9999, int(self.playback_loops)))
        self.playback_speed = max(0.25, min(4.0, float(self.playback_speed)))
        self.hotkey_click = str(self.hotkey_click or "F6").strip() or "F6"
        self.hotkey_record = str(self.hotkey_record or "F7").strip() or "F7"
        self.hotkey_playback = str(self.hotkey_playback or "F8").strip() or "F8"
        return self


def load_settings(path: Path = CONFIG_PATH) -> AppSettings:
    """Load settings from JSON, returning defaults on missing or invalid file."""
    if not path.exists():
        return AppSettings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppSettings()
        valid_keys = set(AppSettings.__dataclass_fields__.keys())
        filtered = {k: v for k, v in raw.items() if k in valid_keys}
        return AppSettings(**filtered).clamped()
    except Exception:
        return AppSettings()


def save_settings(settings: AppSettings, path: Path = CONFIG_PATH) -> None:
    """Persist settings to JSON atomically, creating parent directory if needed."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(settings.clamped())
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(path)
    except Exception:
        pass
