"""Mouse trajectory and click recorder / playback engine."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from pynput import mouse

from .click_engine import set_cursor_pos


@dataclass(frozen=True)
class RecordedEvent:
    """Single recorded mouse event with timestamp relative to start (seconds)."""

    t: float
    kind: str  # "move" | "press" | "release" | "scroll"
    x: int
    y: int
    button: str = ""  # "left" | "middle" | "right"
    dx: int = 0
    dy: int = 0


def _button_to_str(btn: mouse.Button) -> str:
    if btn == mouse.Button.right:
        return "right"
    if btn == mouse.Button.middle:
        return "middle"
    return "left"


def _str_to_button(name: str) -> mouse.Button:
    if name == "right":
        return mouse.Button.right
    if name == "middle":
        return mouse.Button.middle
    return mouse.Button.left


class RecordEngine:
    """Records and replays mouse trajectories and clicks."""

    # Throttle move samples so tracks stay compact and crisp
    _MOVE_SAMPLE_INTERVAL_S = 0.016  # ~60 Hz
    _MOVE_MIN_DIST_PX = 2

    def __init__(
        self,
        on_record_tick: Optional[Callable[[float, int], None]] = None,
        on_click_event: Optional[Callable[[str], None]] = None,
        on_playback_progress: Optional[Callable[[float, float, int], None]] = None,
        on_playback_finished: Optional[Callable[[], None]] = None,
    ) -> None:
        self._on_record_tick = on_record_tick
        self._on_click_event = on_click_event
        self._on_playback_progress = on_playback_progress
        self._on_playback_finished = on_playback_finished

        self._lock = threading.Lock()
        self._events: list[RecordedEvent] = []
        self._duration: float = 0.0

        self._recording = False
        self._playing = False
        self._start_time = 0.0
        self._last_move_t = 0.0
        self._last_move_pos = (-1, -1)

        self._listener: Optional[mouse.Listener] = None
        self._stop_play_event = threading.Event()
        self._play_thread: Optional[threading.Thread] = None

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._recording

    @property
    def is_playing(self) -> bool:
        with self._lock:
            return self._playing

    @property
    def has_recording(self) -> bool:
        with self._lock:
            return len(self._events) > 0

    @property
    def event_count(self) -> int:
        with self._lock:
            return len(self._events)

    @property
    def click_count(self) -> int:
        with self._lock:
            return sum(1 for e in self._events if e.kind == "press")

    @property
    def duration(self) -> float:
        with self._lock:
            return self._duration

    def density_bins(self, num_bins: int = 24) -> list[float]:
        """Return normalized event density [0..1] for the compact timeline bar."""
        with self._lock:
            events = list(self._events)
            duration = self._duration
        if not events or duration <= 0.001 or num_bins <= 0:
            return [0.0] * max(1, num_bins)
        bins = [0.0] * num_bins
        for ev in events:
            idx = min(num_bins - 1, max(0, int((ev.t / duration) * num_bins)))
            bins[idx] += 3.0 if ev.kind == "press" else 0.5
        peak = max(bins) or 1.0
        return [v / peak for v in bins]

    def clear(self) -> None:
        if self.is_recording or self.is_playing:
            return
        with self._lock:
            self._events.clear()
            self._duration = 0.0

    def start_recording(self) -> bool:
        with self._lock:
            if self._recording or self._playing:
                return False
            self._events.clear()
            self._duration = 0.0
            self._start_time = time.perf_counter()
            self._last_move_t = 0.0
            self._last_move_pos = (-1, -1)
            self._recording = True

        self._listener = mouse.Listener(
            on_move=self._handle_move,
            on_click=self._handle_click,
            on_scroll=self._handle_scroll,
        )
        self._listener.start()
        return True

    def stop_recording(self) -> float:
        with self._lock:
            if not self._recording:
                return self._duration
            self._recording = False
            self._duration = max(0.0, time.perf_counter() - self._start_time)
            # Trim trailing hotkey jitter if any
            listener = self._listener
            self._listener = None
            duration = self._duration

        if listener is not None:
            try:
                listener.stop()
            except Exception:
                pass
        return duration

    def _handle_move(self, x: int, y: int) -> None:
        if not self.is_recording:
            return
        now = time.perf_counter() - self._start_time
        if now - self._last_move_t < self._MOVE_SAMPLE_INTERVAL_S:
            return
        lx, ly = self._last_move_pos
        if abs(x - lx) + abs(y - ly) < self._MOVE_MIN_DIST_PX:
            return
        self._last_move_t = now
        self._last_move_pos = (int(x), int(y))
        with self._lock:
            if not self._recording:
                return
            self._events.append(RecordedEvent(now, "move", int(x), int(y)))
            self._duration = now
            count = len(self._events)
        if self._on_record_tick is not None:
            try:
                self._on_record_tick(now, count)
            except Exception:
                pass

    def _handle_click(self, x: int, y: int, button: mouse.Button, pressed: bool) -> None:
        if not self.is_recording:
            return
        now = time.perf_counter() - self._start_time
        btn_name = _button_to_str(button)
        kind = "press" if pressed else "release"
        with self._lock:
            if not self._recording:
                return
            self._events.append(RecordedEvent(now, kind, int(x), int(y), btn_name))
            self._duration = now
            count = len(self._events)
        if pressed and self._on_click_event is not None:
            try:
                self._on_click_event(btn_name)
            except Exception:
                pass
        if self._on_record_tick is not None:
            try:
                self._on_record_tick(now, count)
            except Exception:
                pass

    def _handle_scroll(self, x: int, y: int, dx: int, dy: int) -> None:
        if not self.is_recording:
            return
        now = time.perf_counter() - self._start_time
        with self._lock:
            if not self._recording:
                return
            self._events.append(RecordedEvent(now, "scroll", int(x), int(y), dx=int(dx), dy=int(dy)))
            self._duration = now

    def start_playback(self, loops: int = 1, speed: float = 1.0) -> bool:
        with self._lock:
            if self._playing or self._recording or not self._events:
                return False
            self._playing = True
            self._stop_play_event.clear()
            events = list(self._events)
            total_duration = max(0.01, self._duration)

        self._play_thread = threading.Thread(
            target=self._playback_loop,
            args=(events, total_duration, loops, max(0.25, speed)),
            name="TickBeatPlayback",
            daemon=True,
        )
        self._play_thread.start()
        return True

    def stop_playback(self) -> None:
        self._stop_play_event.set()
        thread = self._play_thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=0.5)
        with self._lock:
            self._playing = False

    def _playback_loop(
        self,
        events: list[RecordedEvent],
        total_duration: float,
        loops: int,
        speed: float,
    ) -> None:
        controller = mouse.Controller()
        pressed_buttons: set[str] = set()
        loop_idx = 0
        try:
            while not self._stop_play_event.is_set():
                loop_idx += 1
                start_t = time.perf_counter()
                for ev in events:
                    if self._stop_play_event.is_set():
                        break
                    target_t = start_t + (ev.t / speed)
                    wait_s = target_t - time.perf_counter()
                    if wait_s > 0.001:
                        if self._stop_play_event.wait(timeout=wait_s):
                            break

                    if ev.kind == "move":
                        set_cursor_pos(ev.x, ev.y)
                    elif ev.kind == "press":
                        set_cursor_pos(ev.x, ev.y)
                        controller.press(_str_to_button(ev.button))
                        pressed_buttons.add(ev.button)
                        if self._on_click_event is not None:
                            try:
                                self._on_click_event(ev.button)
                            except Exception:
                                pass
                    elif ev.kind == "release":
                        set_cursor_pos(ev.x, ev.y)
                        controller.release(_str_to_button(ev.button))
                        pressed_buttons.discard(ev.button)
                    elif ev.kind == "scroll":
                        set_cursor_pos(ev.x, ev.y)
                        controller.scroll(ev.dx, ev.dy)

                    if self._on_playback_progress is not None:
                        try:
                            self._on_playback_progress(ev.t, total_duration, loop_idx)
                        except Exception:
                            pass

                if self._stop_play_event.is_set():
                    break
                if loops > 0 and loop_idx >= loops:
                    break
                # Brief pause between loops
                if self._stop_play_event.wait(timeout=0.05):
                    break
        finally:
            # Always release any held buttons so user's mouse never gets stuck
            for btn_name in list(pressed_buttons):
                try:
                    controller.release(_str_to_button(btn_name))
                except Exception:
                    pass
            with self._lock:
                self._playing = False
            if self._on_playback_finished is not None:
                try:
                    self._on_playback_finished()
                except Exception:
                    pass
