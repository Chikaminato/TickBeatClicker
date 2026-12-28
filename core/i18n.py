"""Lightweight bilingual (zh / en) string table for TICK / BEAT."""

from __future__ import annotations

import os
import sys

_STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "app_name": "TICK / BEAT 连点器",
        "title_sub": "连点器",
        "tooltip_pin": "全局置顶",
        "tooltip_min": "最小化",
        "tooltip_settings": "高级设置",
        "tooltip_close": "关闭",
        "status_idle": "待机中",
        "status_clicking": "连点中",
        "status_recording": "录制中",
        "status_playback": "回放中",
        "mode_basic": "基础连点",
        "mode_record": "录制回放",
        "interval_caption": "点击间隔",
        "interval_tooltip": "滚轮微调（按住 Shift 步进 1ms）",
        "btn_left": "左键",
        "btn_middle": "中键",
        "btn_right": "右键",
        "record_track_idle": "录制轨道 · {n} 事件",
        "record_track_rec": "正在录制 · {n} 事件",
        "record_track_play": "正在回放 · {n} 事件",
        "record_btn_start": "{k} 录制",
        "record_btn_stop": "停止录制",
        "play_btn_start": "{k} 回放",
        "play_btn_stop": "停止回放",
        "clear_btn": "清空",
        "action_start_click": "按 {k} 开始连点",
        "action_stop_click": "按 {k} 停止连点",
        "action_start_record": "按 {k} 开始录制",
        "action_stop_record": "按 {k} 停止录制",
        "action_start_play": "按 {k} 开始回放",
        "action_stop_play": "按 {k} 停止回放",
        "settings_title": "高级设置",
        "settings_random": "防检测随机延迟",
        "settings_limit": "点击次数上限",
        "settings_limit_suffix": " 次",
        "settings_lock": "坐标锁定",
        "settings_capture": "捕获",
        "settings_loops": "回放次数 (0=无限)",
        "settings_hotkeys": "自定义快捷键",
        "settings_hk_click": "连点",
        "settings_hk_record": "录制",
        "settings_hk_play": "回放",
        "settings_hk_press": "按键…",
        "settings_done": "完成",
        "toast_locked": "已锁定坐标 ({x}, {y})",
        "toast_no_record": "暂无录制，请先按 {k} 录制",
        "toast_hotkey_dup": "热键 {k} 已被其他功能占用",
        "hotkey_warn": "热键 {keys} 已被占用，已启用备用监听",
        "tray_show": "显示窗口",
        "tray_start_click": "开始连点 ({k})",
        "tray_stop_click": "停止连点 ({k})",
        "tray_quit": "退出",
    },
    "en": {
        "app_name": "TICK / BEAT Clicker",
        "title_sub": "Clicker",
        "tooltip_pin": "Always on Top",
        "tooltip_min": "Minimize",
        "tooltip_settings": "Settings",
        "tooltip_close": "Close",
        "status_idle": "Idle",
        "status_clicking": "Clicking",
        "status_recording": "Recording",
        "status_playback": "Playing",
        "mode_basic": "Auto Click",
        "mode_record": "Rec / Play",
        "interval_caption": "Click Interval",
        "interval_tooltip": "Scroll to adjust (Shift for 1ms step)",
        "btn_left": "Left",
        "btn_middle": "Middle",
        "btn_right": "Right",
        "record_track_idle": "Track · {n} events",
        "record_track_rec": "Recording · {n} events",
        "record_track_play": "Playing · {n} events",
        "record_btn_start": "{k} Rec",
        "record_btn_stop": "Stop Rec",
        "play_btn_start": "{k} Play",
        "play_btn_stop": "Stop",
        "clear_btn": "Clear",
        "action_start_click": "Press {k} to Start",
        "action_stop_click": "Press {k} to Stop",
        "action_start_record": "Press {k} to Record",
        "action_stop_record": "Press {k} to Stop",
        "action_start_play": "Press {k} to Play",
        "action_stop_play": "Press {k} to Stop",
        "settings_title": "Settings",
        "settings_random": "Random jitter",
        "settings_limit": "Click limit",
        "settings_limit_suffix": "",
        "settings_lock": "Lock cursor",
        "settings_capture": "Pick",
        "settings_loops": "Loops (0=infinite)",
        "settings_hotkeys": "Hotkeys",
        "settings_hk_click": "Click",
        "settings_hk_record": "Rec",
        "settings_hk_play": "Play",
        "settings_hk_press": "Key…",
        "settings_done": "Done",
        "toast_locked": "Locked ({x}, {y})",
        "toast_no_record": "No track — press {k} first",
        "toast_hotkey_dup": "Hotkey {k} already in use",
        "hotkey_warn": "Hotkey {keys} in use (fallback active)",
        "tray_show": "Show Window",
        "tray_start_click": "Start Clicking ({k})",
        "tray_stop_click": "Stop Clicking ({k})",
        "tray_quit": "Quit",
    },
}


def detect_lang() -> str:
    """Resolve active UI language from CLI arg or TICKBEAT_LANG env var."""
    for i, arg in enumerate(sys.argv[1:]):
        if arg in ("--lang", "-l") and i + 2 < len(sys.argv):
            val = sys.argv[i + 2].lower()
            if val in _STRINGS:
                return val
        if arg.startswith("--lang="):
            val = arg.split("=", 1)[1].lower()
            if val in _STRINGS:
                return val
    env_val = os.environ.get("TICKBEAT_LANG", "zh").lower()
    return env_val if env_val in _STRINGS else "zh"


_CURRENT_LANG = detect_lang()


def get_lang() -> str:
    return _CURRENT_LANG


def set_lang(lang: str) -> None:
    global _CURRENT_LANG
    if lang in _STRINGS:
        _CURRENT_LANG = lang


def t(key: str, **kwargs) -> str:
    table = _STRINGS.get(_CURRENT_LANG, _STRINGS["zh"])
    text = table.get(key, _STRINGS["zh"].get(key, key))
    return text.format(**kwargs) if kwargs else text
