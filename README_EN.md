[中文](README.md) | English

# TICK / BEAT Clicker `v1.0.2`

A minimalist warm-paper Windows desktop auto clicker and mouse trajectory recorder/player built with Python and PySide6.

- Compact frameless layout: `280 × 430 px`, draggable, always-on-top toggle
- Visual palette: warm paper `#F7F6F2` · charcoal 1px ink `#181818` · mint accent `#3BB273`
- Dual-language releases: standalone portable Chinese & English `.exe` builds

> Screenshot placeholder: `docs/screenshot_en.png` (optional)

## Core Features
- **Auto Clicking**: Switch between Left / Middle / Right button; stepless click interval slider from `10 ms` to `1000 ms` (scroll wheel fine-tuning, hold `Shift` for `1 ms` steps)
- **Visual Feedback**: Minimalist geometric mouse icon with concentric mint-green ripples radiating from the active button center (matching the app icon) and a breathing action pill
- **Record & Playback**: Captures global mouse movement, clicks, and scrolls with a compact event density timeline
- **Custom Global Hotkeys**: Works even when unfocused via Windows `RegisterHotKey` (with automatic `pynput` fallback if a key is occupied); rebind Click / Record / Playback hotkeys in Settings with live updates
- **Settings Drawer**: Random jitter delay (`±ms`), click count limit, cursor position lock (3-second countdown picker), playback loop count (`0` = infinite), and custom hotkeys (persisted to `%APPDATA%\TickBeatClicker\settings.json` instead of cluttering the exe folder)
- **System Tray**: Click the tray icon to show/hide the window; right-click to toggle clicking or quit

## Hotkeys (Default)
Customize these anytime from the top-right gear **Settings** drawer (supports single keys like `F1`–`F12` or combos like `Ctrl+F6`). Changes take effect immediately and update button hints.

| Default Hotkey | Action |
| :--- | :--- |
| **F6** | Start / Stop auto clicking |
| **F7** | Start / Stop recording mouse trajectory |
| **F8** | Start / Stop trajectory playback |

### Click Interval Reference (ms to CPS)
| Interval (UI) | In Seconds | Clicks Per Second (CPS) | Recommended Use Case |
| :--- | :--- | :--- | :--- |
| **1000 ms** | 1 s | 1 click/s | Slow idle tasks, page turning, auto-confirm |
| **500 ms** | 0.5 s | 2 clicks/s | Light repetitive clicking |
| **100 ms** | 0.1 s | 10 clicks/s | Default recommended (roughly fast human speed) |
| **50 ms** | 0.05 s | 20 clicks/s | Fast rapid clicking (sniping, fast dialogue skip) |
| **10 ms** | 0.01 s | 100 clicks/s (theoretical) | Ultra-fast clicking |

## Usage

### Option 1: Portable Release Executables (Recommended)
Download the standalone build from **Releases** and double-click to run:
- English: `TickBeatClicker_v1.0.2_EN.exe`
- Chinese: `TickBeatClicker_v1.0.2_CN.exe`

### Option 2: Run from Source
```powershell
pip install -r requirements.txt
python entry_en.py
```
For the Chinese UI:
```powershell
python main.py
```

### Build Both Release Executables
```powershell
build_exe.bat
```
Both single-file executables are output to `release_output/`.

## Project Structure
```text
.
├── main.py                  # Chinese edition entry point
├── entry_en.py              # English edition entry point
├── core/
│   ├── config.py            # Settings & frozen/source resource paths
│   ├── i18n.py              # Chinese / English string table
│   ├── click_engine.py      # Windows SendInput click engine
│   ├── recorder.py          # Mouse trajectory record & playback engine
│   └── hotkeys.py           # Global hotkey listener
├── ui/
│   ├── theme.py             # Palette & font tokens
│   ├── icons.py             # 1px geometric vector icon buttons
│   ├── widgets.py           # Custom animated widgets
│   └── main_window.py       # Main window & system tray
├── assets/
│   ├── icon.svg             # Pure vector source icon
│   ├── icon.png             # 1024×1024 transparent PNG
│   └── icon.ico             # Multi-size transparent ICO (256/128/64/48/32/16)
├── scripts/
│   └── generate_icon.py     # Vector icon generator script
├── TickBeat连点器.spec      # PyInstaller spec (Chinese)
├── TickBeatClicker.spec     # PyInstaller spec (English)
├── build_exe.bat            # Dual-language build script
├── 启动连点器.bat            # Double-click launcher (no console)
└── requirements.txt
```

## Version
- Current release: **v1.0.2**
  - Added customizable global hotkeys (Click / Record / Playback) with live re-registration and persistence in `%APPDATA%\TickBeatClicker\settings.json`
  - Redesigned mouse ripple animation to concentric mint-green circles radiating from the active button center to match the app icon
  - Standardized release filenames to ASCII-only `_CN.exe` / `_EN.exe`
