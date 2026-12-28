"""Global hotkey listener using Windows RegisterHotKey (no focus required)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import sys
import threading
from typing import Callable, Optional

from PySide6.QtCore import QObject, Qt, Signal

from .i18n import t

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000

HOTKEY_CLICK = 1
HOTKEY_RECORD = 2
HOTKEY_PLAYBACK = 3

# Map canonical uppercase key name -> Windows Virtual-Key code
_KEY_TO_VK: dict[str, int] = {
    **{f"F{i}": 0x6F + i for i in range(1, 13)},  # F1 (0x70) .. F12 (0x7B)
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{str(d): 0x30 + d for d in range(10)},
    "SPACE": 0x20,
    "TAB": 0x09,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PAGEDOWN": 0x22,
    "PAUSE": 0x13,
    "SCROLLLOCK": 0x91,
    "NUMPAD0": 0x60,
    "NUMPAD1": 0x61,
    "NUMPAD2": 0x62,
    "NUMPAD3": 0x63,
    "NUMPAD4": 0x64,
    "NUMPAD5": 0x65,
    "NUMPAD6": 0x66,
    "NUMPAD7": 0x67,
    "NUMPAD8": 0x68,
    "NUMPAD9": 0x69,
    "`": 0xC0,
    "-": 0xBD,
    "=": 0xBB,
    "[": 0xDB,
    "]": 0xDD,
    ";": 0xBA,
    "'": 0xDE,
    ",": 0xBC,
    ".": 0xBE,
    "/": 0xBF,
}

_PRETTY_KEY: dict[str, str] = {
    "SPACE": "Space",
    "TAB": "Tab",
    "INSERT": "Insert",
    "DELETE": "Delete",
    "HOME": "Home",
    "END": "End",
    "PAGEUP": "PageUp",
    "PAGEDOWN": "PageDown",
    "PAUSE": "Pause",
    "SCROLLLOCK": "ScrollLock",
}

_QT_KEY_NAMES: dict[int, str] = {
    int(Qt.Key.Key_Space): "Space",
    int(Qt.Key.Key_Tab): "Tab",
    int(Qt.Key.Key_Insert): "Insert",
    int(Qt.Key.Key_Delete): "Delete",
    int(Qt.Key.Key_Home): "Home",
    int(Qt.Key.Key_End): "End",
    int(Qt.Key.Key_PageUp): "PageUp",
    int(Qt.Key.Key_PageDown): "PageDown",
    int(Qt.Key.Key_Pause): "Pause",
    int(Qt.Key.Key_ScrollLock): "ScrollLock",
}


def qt_event_to_hotkey_str(key: int, modifiers: Qt.KeyboardModifier) -> Optional[str]:
    """Convert a Qt keyPressEvent into a normalized hotkey string like 'F6' or 'Ctrl+F6'."""
    # Ignore bare modifier presses
    if key in (
        int(Qt.Key.Key_Control),
        int(Qt.Key.Key_Shift),
        int(Qt.Key.Key_Alt),
        int(Qt.Key.Key_Meta),
        int(Qt.Key.Key_unknown),
    ):
        return None

    name: Optional[str] = None
    if int(Qt.Key.Key_F1) <= key <= int(Qt.Key.Key_F12):
        name = f"F{key - int(Qt.Key.Key_F1) + 1}"
    elif int(Qt.Key.Key_A) <= key <= int(Qt.Key.Key_Z):
        name = chr(key)
    elif int(Qt.Key.Key_0) <= key <= int(Qt.Key.Key_9):
        name = chr(key)
    elif key in _QT_KEY_NAMES:
        name = _QT_KEY_NAMES[key]
    elif key in (
        int(Qt.Key.Key_QuoteLeft),
        int(Qt.Key.Key_Minus),
        int(Qt.Key.Key_Equal),
        int(Qt.Key.Key_BracketLeft),
        int(Qt.Key.Key_BracketRight),
        int(Qt.Key.Key_Semicolon),
        int(Qt.Key.Key_Apostrophe),
        int(Qt.Key.Key_Comma),
        int(Qt.Key.Key_Period),
        int(Qt.Key.Key_Slash),
    ):
        name = chr(key)

    if name is None:
        return None

    parts: list[str] = []
    if modifiers & Qt.KeyboardModifier.ControlModifier:
        parts.append("Ctrl")
    if modifiers & Qt.KeyboardModifier.AltModifier:
        parts.append("Alt")
    if modifiers & Qt.KeyboardModifier.ShiftModifier:
        parts.append("Shift")
    parts.append(name)
    return "+".join(parts)


def parse_hotkey(spec: str) -> Optional[tuple[int, int, str]]:
    """Parse hotkey string like 'Ctrl+F6' into (win_mods, vk_code, display_name)."""
    if not spec:
        return None
    tokens = [tok.strip() for tok in spec.split("+") if tok.strip()]
    if not tokens:
        return None

    mods = 0
    key_tok = tokens[-1].upper()
    mod_tokens = [tok.upper() for tok in tokens[:-1]]

    pretty_parts: list[str] = []
    for mt in mod_tokens:
        if mt in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
            if "Ctrl" not in pretty_parts:
                pretty_parts.append("Ctrl")
        elif mt == "ALT":
            mods |= MOD_ALT
            if "Alt" not in pretty_parts:
                pretty_parts.append("Alt")
        elif mt == "SHIFT":
            mods |= MOD_SHIFT
            if "Shift" not in pretty_parts:
                pretty_parts.append("Shift")

    vk = _KEY_TO_VK.get(key_tok)
    if vk is None:
        return None

    pretty_key = _PRETTY_KEY.get(key_tok, key_tok)
    pretty_parts.append(pretty_key)
    return mods, vk, "+".join(pretty_parts)


class GlobalHotkeyManager(QObject):
    """Emits Qt signals when configured global hotkeys are pressed."""

    toggle_click = Signal()
    toggle_record = Signal()
    toggle_playback = Signal()
    registration_warning = Signal(str)

    def __init__(
        self,
        parent: Optional[QObject] = None,
        click_key: str = "F6",
        record_key: str = "F7",
        playback_key: str = "F8",
    ) -> None:
        super().__init__(parent)
        self._click_key = click_key
        self._record_key = record_key
        self._playback_key = playback_key
        self._thread: Optional[threading.Thread] = None
        self._thread_id: Optional[int] = None
        self._ready = threading.Event()
        self._stopping = False
        self._pynput_listener = None

    def set_hotkeys(self, click_key: str, record_key: str, playback_key: str) -> None:
        """Update configured hotkeys and re-register immediately if running."""
        self._click_key = click_key
        self._record_key = record_key
        self._playback_key = playback_key
        if self._thread is not None or self._pynput_listener is not None:
            self.stop()
            self.start()

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stopping = False
        self._ready.clear()
        if sys.platform == "win32":
            self._thread = threading.Thread(
                target=self._win_loop, name="TickBeatHotkeys", daemon=True
            )
            self._thread.start()
            self._ready.wait(timeout=1.0)
        else:
            specs = self._build_specs()
            self._start_pynput_fallback({(m, vk): hk_id for hk_id, m, vk, _ in specs})

    def stop(self) -> None:
        self._stopping = True
        if sys.platform == "win32" and self._thread_id is not None:
            try:
                ctypes.windll.user32.PostThreadMessageW(
                    self._thread_id, WM_QUIT, 0, 0
                )
            except Exception:
                pass
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        self._thread = None
        self._thread_id = None

        if self._pynput_listener is not None:
            try:
                self._pynput_listener.stop()
            except Exception:
                pass
            self._pynput_listener = None

    def _build_specs(self) -> list[tuple[int, int, int, str]]:
        """Return list of (hk_id, mods, vk, display_name)."""
        entries = [
            (HOTKEY_CLICK, self._click_key, "F6"),
            (HOTKEY_RECORD, self._record_key, "F7"),
            (HOTKEY_PLAYBACK, self._playback_key, "F8"),
        ]
        result: list[tuple[int, int, int, str]] = []
        for hk_id, raw, fallback in entries:
            parsed = parse_hotkey(raw) or parse_hotkey(fallback)
            if parsed is not None:
                mods, vk, display = parsed
                result.append((hk_id, mods, vk, display))
        return result

    def _win_loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()

        msg = ctypes.wintypes.MSG()
        # Force message queue creation before signaling ready
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)

        specs = self._build_specs()
        registered: list[int] = []
        fallback_targets: dict[tuple[int, int], int] = {}
        failed_names: list[str] = []

        for hk_id, mods, vk, name in specs:
            if user32.RegisterHotKey(None, hk_id, MOD_NOREPEAT | mods, vk):
                registered.append(hk_id)
            else:
                fallback_targets[(mods, vk)] = hk_id
                failed_names.append(name)

        self._ready.set()

        if fallback_targets:
            self._start_pynput_fallback(fallback_targets)
            self.registration_warning.emit(
                t("hotkey_warn", keys="/".join(failed_names))
            )

        try:
            while not self._stopping:
                res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res <= 0:
                    break
                if msg.message == WM_HOTKEY:
                    hk_id = msg.wParam
                    if hk_id == HOTKEY_CLICK:
                        self.toggle_click.emit()
                    elif hk_id == HOTKEY_RECORD:
                        self.toggle_record.emit()
                    elif hk_id == HOTKEY_PLAYBACK:
                        self.toggle_playback.emit()
        finally:
            for hk_id in registered:
                try:
                    user32.UnregisterHotKey(None, hk_id)
                except Exception:
                    pass

    def _start_pynput_fallback(self, targets: dict[tuple[int, int], int]) -> None:
        try:
            from pynput import keyboard

            id_to_cb: dict[int, Callable[[], None]] = {
                HOTKEY_CLICK: self.toggle_click.emit,
                HOTKEY_RECORD: self.toggle_record.emit,
                HOTKEY_PLAYBACK: self.toggle_playback.emit,
            }
            pressed_mods = {"ctrl": False, "alt": False, "shift": False}

            def _key_to_vk(key) -> Optional[int]:
                vk = getattr(key, "vk", None)
                if vk is not None:
                    return int(vk)
                val = getattr(key, "value", None)
                if val is not None:
                    vk = getattr(val, "vk", None)
                    if vk is not None:
                        return int(vk)
                return None

            def on_press(key) -> None:
                if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                    pressed_mods["ctrl"] = True
                    return
                if key in (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r):
                    pressed_mods["alt"] = True
                    return
                if key in (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r):
                    pressed_mods["shift"] = True
                    return

                vk = _key_to_vk(key)
                if vk is None:
                    return
                mods = 0
                if pressed_mods["ctrl"]:
                    mods |= MOD_CONTROL
                if pressed_mods["alt"]:
                    mods |= MOD_ALT
                if pressed_mods["shift"]:
                    mods |= MOD_SHIFT
                hk_id = targets.get((mods, vk))
                if hk_id is not None:
                    cb = id_to_cb.get(hk_id)
                    if cb is not None:
                        cb()

            def on_release(key) -> None:
                if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                    pressed_mods["ctrl"] = False
                elif key in (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r):
                    pressed_mods["alt"] = False
                elif key in (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r):
                    pressed_mods["shift"] = False

            self._pynput_listener = keyboard.Listener(
                on_press=on_press, on_release=on_release
            )
            self._pynput_listener.daemon = True
            self._pynput_listener.start()
        except Exception:
            pass
