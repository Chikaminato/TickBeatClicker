"""High-precision mouse clicking engine for Windows."""

from __future__ import annotations

import ctypes
import random
import sys
import threading
import time
from typing import Callable, Optional

# Windows SendInput constants
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040

_BUTTON_FLAGS = {
    "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
    "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
}

if sys.platform == "win32":
    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_ulong),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("mi", _MOUSEINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_ulong),
            ("union", _INPUT_UNION),
        ]

    class _POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    _user32 = ctypes.windll.user32
else:
    _user32 = None


def get_cursor_pos() -> tuple[int, int]:
    """Return current screen cursor position (x, y)."""
    if _user32 is not None:
        pt = _POINT()
        if _user32.GetCursorPos(ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
    return 0, 0


def set_cursor_pos(x: int, y: int) -> None:
    """Move cursor to absolute screen coordinates (x, y)."""
    if _user32 is not None:
        _user32.SetCursorPos(int(x), int(y))


def perform_click(button: str = "left", pos: Optional[tuple[int, int]] = None) -> None:
    """Send a single mouse click via Windows SendInput (with pynput fallback)."""
    if pos is not None:
        set_cursor_pos(pos[0], pos[1])

    if _user32 is not None:
        down_flag, up_flag = _BUTTON_FLAGS.get(button, _BUTTON_FLAGS["left"])
        extra = ctypes.c_ulong(0)
        inputs = (_INPUT * 2)()
        inputs[0].type = INPUT_MOUSE
        inputs[0].union.mi = _MOUSEINPUT(0, 0, 0, down_flag, 0, ctypes.pointer(extra))
        inputs[1].type = INPUT_MOUSE
        inputs[1].union.mi = _MOUSEINPUT(0, 0, 0, up_flag, 0, ctypes.pointer(extra))
        sent = _user32.SendInput(2, ctypes.byref(inputs), ctypes.sizeof(_INPUT))
        if sent == 2:
            return

    # Fallback using pynput if SendInput is unavailable
    from pynput.mouse import Button, Controller

    btn_map = {
        "left": Button.left,
        "middle": Button.middle,
        "right": Button.right,
    }
    ctrl = Controller()
    if pos is not None:
        ctrl.position = pos
    ctrl.click(btn_map.get(button, Button.left))


class ClickEngine:
    """Background worker that fires mouse clicks at the configured cadence."""

    def __init__(
        self,
        on_click: Optional[Callable[[int], None]] = None,
        on_finished: Optional[Callable[[], None]] = None,
    ) -> None:
        self._on_click = on_click
        self._on_finished = on_finished
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._running = False

        # Live-updatable parameters
        self.interval_ms: int = 100
        self.button: str = "left"
        self.random_delay_enabled: bool = False
        self.random_delay_ms: int = 15
        self.click_limit_enabled: bool = False
        self.click_limit: int = 100
        self.lock_position_enabled: bool = False
        self.lock_x: int = 0
        self.lock_y: int = 0

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._running

    def start(self) -> bool:
        with self._lock:
            if self._running:
                return False
            self._running = True
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._run_loop, name="TickBeatClicker", daemon=True
            )
            self._thread.start()
            return True

    def stop(self) -> None:
        self._stop_event.set()
        thread = self._thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=0.5)
        with self._lock:
            self._running = False

    def _next_delay_s(self) -> float:
        base_ms = max(10, self.interval_ms)
        if self.random_delay_enabled and self.random_delay_ms > 0:
            jitter = random.uniform(-self.random_delay_ms, self.random_delay_ms)
            base_ms = max(8.0, base_ms + jitter)
        return base_ms / 1000.0

    def _run_loop(self) -> None:
        count = 0
        next_tick = time.perf_counter()
        try:
            while not self._stop_event.is_set():
                pos = (self.lock_x, self.lock_y) if self.lock_position_enabled else None
                perform_click(self.button, pos)
                count += 1
                if self._on_click is not None:
                    try:
                        self._on_click(count)
                    except Exception:
                        pass

                if self.click_limit_enabled and count >= self.click_limit:
                    break

                delay_s = self._next_delay_s()
                next_tick = max(next_tick + delay_s, time.perf_counter() + 0.002)
                remaining = next_tick - time.perf_counter()
                if remaining > 0:
                    if self._stop_event.wait(timeout=remaining):
                        break
        finally:
            with self._lock:
                self._running = False
            if self._on_finished is not None:
                try:
                    self._on_finished()
                except Exception:
                    pass
