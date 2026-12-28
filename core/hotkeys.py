"""Global hotkey listener using Windows RegisterHotKey (no focus required)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import sys
import threading
from typing import Callable, Optional

from PySide6.QtCore import QObject, Signal

from .i18n import t

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
MOD_NOREPEAT = 0x4000

HOTKEY_F6 = 1
HOTKEY_F7 = 2
HOTKEY_F8 = 3

VK_F6 = 0x75
VK_F7 = 0x76
VK_F8 = 0x77


class GlobalHotkeyManager(QObject):
    """Emits Qt signals when global F6, F7, or F8 are pressed."""

    toggle_click = Signal()
    toggle_record = Signal()
    toggle_playback = Signal()
    registration_warning = Signal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._thread: Optional[threading.Thread] = None
        self._thread_id: Optional[int] = None
        self._ready = threading.Event()
        self._stopping = False
        self._pynput_listener = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stopping = False
        if sys.platform == "win32":
            self._thread = threading.Thread(
                target=self._win_loop, name="TickBeatHotkeys", daemon=True
            )
            self._thread.start()
            self._ready.wait(timeout=1.0)
        else:
            self._start_pynput_fallback({VK_F6, VK_F7, VK_F8})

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

    def _win_loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()

        msg = ctypes.wintypes.MSG()
        # Force message queue creation before signaling ready
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)

        mapping = [
            (HOTKEY_F6, VK_F6, "F6"),
            (HOTKEY_F7, VK_F7, "F7"),
            (HOTKEY_F8, VK_F8, "F8"),
        ]
        registered: list[int] = []
        failed_vks: set[int] = set()
        failed_names: list[str] = []

        for hk_id, vk, name in mapping:
            if user32.RegisterHotKey(None, hk_id, MOD_NOREPEAT, vk):
                registered.append(hk_id)
            else:
                failed_vks.add(vk)
                failed_names.append(name)

        self._ready.set()

        if failed_vks:
            self._start_pynput_fallback(failed_vks)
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
                    if hk_id == HOTKEY_F6:
                        self.toggle_click.emit()
                    elif hk_id == HOTKEY_F7:
                        self.toggle_record.emit()
                    elif hk_id == HOTKEY_F8:
                        self.toggle_playback.emit()
        finally:
            for hk_id in registered:
                try:
                    user32.UnregisterHotKey(None, hk_id)
                except Exception:
                    pass

    def _start_pynput_fallback(self, target_vks: set[int]) -> None:
        try:
            from pynput import keyboard

            key_map: dict[keyboard.Key, Callable[[], None]] = {}
            if VK_F6 in target_vks:
                key_map[keyboard.Key.f6] = self.toggle_click.emit
            if VK_F7 in target_vks:
                key_map[keyboard.Key.f7] = self.toggle_record.emit
            if VK_F8 in target_vks:
                key_map[keyboard.Key.f8] = self.toggle_playback.emit

            def on_press(key) -> None:
                cb = key_map.get(key)
                if cb is not None:
                    cb()

            self._pynput_listener = keyboard.Listener(on_press=on_press)
            self._pynput_listener.daemon = True
            self._pynput_listener.start()
        except Exception:
            pass
