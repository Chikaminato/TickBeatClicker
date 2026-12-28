"""Custom minimalist geometric widgets for TICK / BEAT Auto Clicker."""

from __future__ import annotations

import math
import time
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Property,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.config import APP_VERSION
from core.hotkeys import qt_event_to_hotkey_str
from core.i18n import t
from .icons import VectorIconButton
from .theme import (
    BG_PAPER,
    FAINT_TEXT,
    HAIRLINE,
    IDLE_DOT,
    INK,
    MINT,
    MUTED_TEXT,
    Q_BG,
    Q_HAIRLINE,
    Q_IDLE,
    Q_INK,
    Q_MINT,
    Q_MUTED,
    Q_SURFACE_ALT,
    SURFACE_ALT,
    mono_font,
    sans_font,
)


class TitleBar(QWidget):
    """Frameless 36px draggable titlebar with vector controls."""

    pin_toggled = Signal(bool)
    minimize_clicked = Signal()
    settings_toggled = Signal(bool)
    close_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset = None
        self.setFixedHeight(36)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(2)

        # Left brand title
        brand = QLabel("TICK / BEAT", self)
        brand.setFont(mono_font(11, bold=True))
        brand.setStyleSheet(f"color: {INK}; letter-spacing: 0.6px; background: transparent;")

        sub = QLabel(t("title_sub"), self)
        sub.setFont(sans_font(11, bold=False))
        sub.setStyleSheet(f"color: {MUTED_TEXT}; background: transparent;")

        layout.addWidget(brand)
        layout.addSpacing(4)
        layout.addWidget(sub)
        layout.addStretch(1)

        self.btn_pin = VectorIconButton("pin", t("tooltip_pin"), 24, self)
        self.btn_min = VectorIconButton("min", t("tooltip_min"), 24, self)
        self.btn_gear = VectorIconButton("gear", t("tooltip_settings"), 24, self)
        self.btn_close = VectorIconButton("close", t("tooltip_close"), 24, self)

        self.btn_pin.clicked.connect(self._on_pin)
        self.btn_min.clicked.connect(self.minimize_clicked.emit)
        self.btn_gear.clicked.connect(self._on_gear)
        self.btn_close.clicked.connect(self.close_clicked.emit)

        layout.addWidget(self.btn_pin)
        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_gear)
        layout.addWidget(self.btn_close)

    def set_pinned(self, pinned: bool) -> None:
        self.btn_pin.set_active(pinned)

    def set_settings_open(self, opened: bool) -> None:
        self.btn_gear.set_active(opened)

    def _on_pin(self) -> None:
        new_state = not self.btn_pin.is_active()
        self.btn_pin.set_active(new_state)
        self.pin_toggled.emit(new_state)

    def _on_gear(self) -> None:
        new_state = not self.btn_gear.is_active()
        self.btn_gear.set_active(new_state)
        self.settings_toggled.emit(new_state)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if win is not None:
                self._drag_offset = event.globalPosition().toPoint() - win.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            win = self.window()
            if win is not None:
                win.move(event.globalPosition().toPoint() - self._drag_offset)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setPen(QPen(Q_HAIRLINE, 1.0))
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        p.end()


class StatusPill(QWidget):
    """Compact pill showing ● 待机中 / ● 连点中 / ● 录制中 / ● 回放中."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._state = "idle"  # idle | clicking | recording | playback
        self._text = t("status_idle")
        self._blink_phase = 0.0
        self.setFixedHeight(24)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def set_state(self, state: str, label: str | None = None) -> None:
        self._state = state
        default_labels = {
            "idle": t("status_idle"),
            "clicking": t("status_clicking"),
            "recording": t("status_recording"),
            "playback": t("status_playback"),
        }
        self._text = label if label is not None else default_labels.get(state, t("status_idle"))
        if state == "idle":
            self._timer.stop()
            self._blink_phase = 0.0
        else:
            if not self._timer.isActive():
                self._timer.start()
        self.updateGeometry()
        self.update()

    def _tick(self) -> None:
        self._blink_phase += 0.14
        self.update()

    def sizeHint(self):
        fm = self.fontMetrics()
        w = max(78, 30 + int(len(self._text) * 12) + 14)
        from PySide6.QtCore import QSize
        return QSize(w, 24)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        border_color = Q_INK if self._state != "idle" else Q_HAIRLINE
        p.setPen(QPen(border_color, 1.0))
        p.setBrush(Q_BG)
        p.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)

        # Status dot
        if self._state == "idle":
            dot_color = QColor(IDLE_DOT)
        elif self._state == "recording":
            alpha = int(125 + 130 * (0.5 + 0.5 * math.sin(self._blink_phase * 1.4)))
            dot_color = QColor(INK)
            dot_color.setAlpha(alpha)
        else:
            alpha = int(115 + 140 * (0.5 + 0.5 * math.sin(self._blink_phase)))
            dot_color = QColor(MINT)
            dot_color.setAlpha(alpha)

        dot_cx = 13.0
        dot_cy = self.height() / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(dot_color)
        p.drawEllipse(QPointF(dot_cx, dot_cy), 3.4, 3.4)

        # Label text
        p.setFont(sans_font(11, bold=(self._state != "idle")))
        p.setPen(Q_INK if self._state != "idle" else Q_MUTED)
        text_rect = QRectF(21.0, 0.0, self.width() - 28.0, self.height())
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._text)
        p.end()


class MouseVisualizer(QWidget):
    """Minimalist 1px geometric mouse with icon-style concentric button ripples."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(104)
        self._active_button = "left"  # left | middle | right
        self._is_running = False
        self._is_recording = False
        self._run_start = time.perf_counter()
        self._cycle_dur = 0.9
        self._button_flash = 0.0
        self._ripples: list[tuple[float, float, str]] = []  # (spawn_time, duration_s, btn)

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._tick)

    def set_button(self, button: str) -> None:
        if button in ("left", "middle", "right"):
            self._active_button = button
            self.update()

    def set_running(self, running: bool) -> None:
        self._is_running = running
        if running:
            self._is_recording = False
            self._run_start = time.perf_counter()
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._button_flash = 0.0
        self.update()

    def set_recording(self, recording: bool) -> None:
        self._is_recording = recording
        if recording and not self._timer.isActive():
            self._timer.start()
        self.update()

    def trigger_click(self, interval_ms: int = 100, button: str | None = None) -> None:
        """Spawn a mint-green concentric ripple pulse centered on the clicked button."""
        if button in ("left", "middle", "right"):
            self._active_button = button
        now = time.perf_counter()
        # Keep cycle duration gently responsive to click cadence while staying smooth
        self._cycle_dur = max(0.65, min(1.35, (interval_ms / 1000.0) * 4.2))
        dur = max(0.45, min(0.95, (interval_ms / 1000.0) * 3.5))
        if not self._is_running:
            self._ripples.append((now, dur, self._active_button))
            if len(self._ripples) > 4:
                self._ripples = self._ripples[-4:]
        self._button_flash = 1.0
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def _tick(self) -> None:
        now = time.perf_counter()
        self._ripples = [(t0, d, b) for (t0, d, b) in self._ripples if now - t0 < d]
        if self._button_flash > 0.0:
            self._button_flash = max(0.0, self._button_flash - 0.12)
        if not self._ripples and not self._is_running and not self._is_recording and self._button_flash <= 0.0:
            self._timer.stop()
        self.update()

    @staticmethod
    def _button_center(btn: str, body_rect: QRectF, cx: float) -> QPointF:
        """Return exact ripple origin matching the selected mouse button center."""
        mw = body_rect.width()
        if btn == "left":
            return QPointF(cx - mw * 0.25, body_rect.top() + 15.0)
        if btn == "right":
            return QPointF(cx + mw * 0.25, body_rect.top() + 15.0)
        # middle / scroll wheel center
        return QPointF(cx, body_rect.top() + 16.5)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 4.0

        # Mouse body geometry (matches icon proportions)
        mw = 44.0
        mh = 72.0
        body_rect = QRectF(cx - mw / 2.0, cy - mh / 2.0, mw, mh)
        body_path = QPainterPath()
        body_path.addRoundedRect(body_rect, 22.0, 22.0)

        now = time.perf_counter()

        # Icon-style concentric mint-green circular ripples radiating from button center
        r_min = 12.0
        r_max = 35.0
        if self._is_running:
            origin = self._button_center(self._active_button, body_rect, cx)
            base_phase = ((now - self._run_start) / self._cycle_dur) % 1.0
            for i in range(3):
                progress = (base_phase + i / 3.0) % 1.0
                r = r_min + progress * (r_max - r_min)
                # Smooth fade matching icon opacity falloff (inner ~0.72 -> mid ~0.44 -> outer ~0.22 -> 0)
                alpha = int(255 * 0.78 * ((1.0 - progress) ** 1.35))
                if alpha <= 2:
                    continue
                ripple_color = QColor(MINT)
                ripple_color.setAlpha(alpha)
                p.setPen(QPen(ripple_color, 1.55))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(origin, r, r)
        else:
            for t0, dur, btn in self._ripples:
                origin = self._button_center(btn, body_rect, cx)
                progress = min(1.0, (now - t0) / dur)
                eased = 1.0 - (1.0 - progress) ** 2.2
                r = r_min + eased * (r_max - r_min)
                alpha = int(255 * 0.76 * ((1.0 - progress) ** 1.25))
                if alpha <= 2:
                    continue
                ripple_color = QColor(MINT)
                ripple_color.setAlpha(alpha)
                p.setPen(QPen(ripple_color, 1.55))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(origin, r, r)

        # Fill base paper background inside mouse so ripples pass cleanly behind
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(Q_BG)
        p.drawPath(body_path)

        # Highlight active button region in mint green (#3BB273) when running or flashing
        highlight_strength = 0.0
        if self._is_running:
            highlight_strength = 0.88 + 0.12 * self._button_flash
        elif self._button_flash > 0.0:
            highlight_strength = self._button_flash * 0.88

        split_y = body_rect.top() + 30.0
        if highlight_strength > 0.01:
            p.save()
            p.setClipPath(body_path)
            mint_fill = QColor(MINT)
            mint_fill.setAlpha(int(255 * highlight_strength))
            p.setBrush(mint_fill)
            if self._active_button == "left":
                p.drawRect(QRectF(body_rect.left(), body_rect.top(), mw / 2.0, 30.0))
            elif self._active_button == "right":
                p.drawRect(QRectF(cx, body_rect.top(), mw / 2.0, 30.0))
            p.restore()
        elif self._is_recording:
            # Subtle pulsing ink outline while recording
            p.save()
            p.setClipPath(body_path)
            rec_fill = QColor(INK)
            rec_fill.setAlpha(18)
            p.setBrush(rec_fill)
            p.drawRect(QRectF(body_rect.left(), body_rect.top(), mw, 30.0))
            p.restore()

        # Crisp 1px charcoal outer stroke
        pen = QPen(Q_INK, 1.15)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(body_path)

        # Horizontal button divider
        p.drawLine(QPointF(body_rect.left() + 0.5, split_y), QPointF(body_rect.right() - 0.5, split_y))

        # Vertical left/right divider
        p.drawLine(QPointF(cx, body_rect.top() + 0.5), QPointF(cx, split_y))

        # Scroll wheel capsule (fills #3BB273 when middle button active)
        wheel_rect = QRectF(cx - 3.4, body_rect.top() + 10.0, 6.8, 13.0)
        if highlight_strength > 0.01 and self._active_button == "middle":
            wheel_fill = QColor(MINT)
            wheel_fill.setAlpha(int(255 * highlight_strength))
        else:
            wheel_fill = Q_BG
        p.setBrush(wheel_fill)
        p.setPen(QPen(Q_INK, 1.0))
        p.drawRoundedRect(wheel_rect, 3.4, 3.4)

        p.end()


class PillToggle(QWidget):
    """Animated two-option pill toggle: [ 基础连点 | 录制回放 ]."""

    mode_changed = Signal(int)  # 0 = basic, 1 = record/playback

    def __init__(self, left_label: str, right_label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._labels = (left_label, right_label)
        self._index = 0
        self._pos = 0.0
        self.setFixedSize(196, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"slidePos", self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_pos(self) -> float:
        return self._pos

    def _set_pos(self, val: float) -> None:
        self._pos = val
        self.update()

    slidePos = Property(float, _get_pos, _set_pos)

    def current_index(self) -> int:
        return self._index

    def set_index(self, idx: int, emit: bool = False) -> None:
        idx = 1 if idx else 0
        if idx == self._index:
            return
        self._index = idx
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(float(idx))
        self._anim.start()
        if emit:
            self.mode_changed.emit(idx)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            idx = 0 if event.position().x() < self.width() / 2.0 else 1
            self.set_index(idx, emit=True)
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        outer = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        r = outer.height() / 2.0
        p.setPen(QPen(Q_INK, 1.0))
        p.setBrush(Q_BG)
        p.drawRoundedRect(outer, r, r)

        # Sliding charcoal active pill
        pad = 2.5
        pill_w = (outer.width() - pad * 2.0) / 2.0
        pill_x = outer.left() + pad + self._pos * pill_w
        pill_rect = QRectF(pill_x, outer.top() + pad, pill_w, outer.height() - pad * 2.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(Q_INK)
        p.drawRoundedRect(pill_rect, pill_rect.height() / 2.0, pill_rect.height() / 2.0)

        # Labels
        p.setFont(sans_font(11, bold=False))
        left_rect = QRectF(outer.left() + pad, outer.top(), pill_w, outer.height())
        right_rect = QRectF(outer.left() + pad + pill_w, outer.top(), pill_w, outer.height())

        p.setPen(Q_BG if self._pos < 0.5 else Q_INK)
        p.drawText(left_rect, Qt.AlignmentFlag.AlignCenter, self._labels[0])

        p.setPen(Q_BG if self._pos >= 0.5 else Q_INK)
        p.drawText(right_rect, Qt.AlignmentFlag.AlignCenter, self._labels[1])

        p.end()


class TickSlider(QWidget):
    """Ultra-thin horizontal tick slider with #3BB273 circular knob."""

    value_changed = Signal(int)

    def __init__(
        self,
        minimum: int = 10,
        maximum: int = 1000,
        value: int = 100,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._min = minimum
        self._max = maximum
        self._value = max(minimum, min(maximum, value))
        self._dragging = False
        self._hovered = False
        self.setFixedHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def value(self) -> int:
        return self._value

    def set_value(self, val: int, emit: bool = False) -> None:
        clamped = max(self._min, min(self._max, int(val)))
        if clamped != self._value:
            self._value = clamped
            self.update()
            if emit:
                self.value_changed.emit(self._value)

    def _ratio_to_value(self, ratio: float) -> int:
        """Gentle non-linear mapping so 10-200ms has generous precision."""
        r = max(0.0, min(1.0, ratio))
        curved = r ** 1.65
        val = self._min + (self._max - self._min) * curved
        return int(round(val))

    def _value_to_ratio(self, val: int) -> float:
        span = max(1.0, float(self._max - self._min))
        norm = max(0.0, min(1.0, (val - self._min) / span))
        return norm ** (1.0 / 1.65)

    def _update_from_x(self, x: float) -> None:
        margin = 10.0
        track_w = max(1.0, self.width() - margin * 2.0)
        ratio = (x - margin) / track_w
        new_val = self._ratio_to_value(ratio)
        self.set_value(new_val, emit=True)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_from_x(event.position().x())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            self._update_from_x(event.position().x())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._dragging = False
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        step = 10 if abs(delta) >= 120 else 5
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            step = 1
        self.set_value(self._value + (step if delta > 0 else -step), emit=True)
        event.accept()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        margin = 10.0
        track_w = self.width() - margin * 2.0
        cy = self.height() / 2.0

        # Tick marks (ultra-thin geometric ruler)
        num_ticks = 20
        for i in range(num_ticks + 1):
            tx = margin + (i / num_ticks) * track_w
            is_major = (i % 5 == 0)
            tick_h = 8.0 if is_major else 4.0
            pen = QPen(Q_INK if is_major else Q_HAIRLINE, 1.0)
            p.setPen(pen)
            p.drawLine(QPointF(tx, cy - tick_h / 2.0), QPointF(tx, cy + tick_h / 2.0))

        # Horizontal hairline baseline
        p.setPen(QPen(Q_INK, 1.0))
        p.drawLine(QPointF(margin, cy), QPointF(self.width() - margin, cy))

        # Active mint progress accent line
        ratio = self._value_to_ratio(self._value)
        kx = margin + ratio * track_w
        p.setPen(QPen(Q_MINT, 1.5))
        p.drawLine(QPointF(margin, cy), QPointF(kx, cy))

        # Mint circular knob with crisp 1px charcoal rim
        knob_r = 6.2 if (self._dragging or self._hovered) else 5.2
        p.setPen(QPen(Q_INK, 1.0))
        p.setBrush(Q_MINT)
        p.drawEllipse(QPointF(kx, cy), knob_r, knob_r)

        p.end()


class ButtonSegment(QWidget):
    """Three-segment rounded selector: [ 左键 | 中键 | 右键 ]."""

    button_changed = Signal(str)  # "left" | "middle" | "right"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._options = [("left", t("btn_left")), ("middle", t("btn_middle")), ("right", t("btn_right"))]
        self._selected = "left"
        self.setFixedHeight(30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def selected(self) -> str:
        return self._selected

    def set_selected(self, key: str, emit: bool = False) -> None:
        if key not in ("left", "middle", "right"):
            return
        if key != self._selected:
            self._selected = key
            self.update()
            if emit:
                self.button_changed.emit(key)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            idx = int((event.position().x() / max(1, self.width())) * 3)
            idx = max(0, min(2, idx))
            self.set_selected(self._options[idx][0], emit=True)
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        seg_w = rect.width() / 3.0
        radius = 8.0

        clip_path = QPainterPath()
        clip_path.addRoundedRect(rect, radius, radius)

        p.save()
        p.setClipPath(clip_path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(Q_BG)
        p.drawRect(rect)

        for i, (key, label) in enumerate(self._options):
            seg_rect = QRectF(rect.left() + i * seg_w, rect.top(), seg_w, rect.height())
            if key == self._selected:
                p.setBrush(Q_INK)
                p.drawRect(seg_rect)
            p.setFont(sans_font(11, bold=(key == self._selected)))
            p.setPen(Q_BG if key == self._selected else Q_INK)
            p.drawText(seg_rect, Qt.AlignmentFlag.AlignCenter, label)
        p.restore()

        # Crisp 1px outer border and internal dividers
        p.setPen(QPen(Q_INK, 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, radius, radius)
        for i in (1, 2):
            x = rect.left() + i * seg_w
            p.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))

        p.end()


class IntervalPanel(QWidget):
    """Big monospace interval display + caption + ultra-thin tick slider."""

    interval_changed = Signal(int)

    def __init__(self, initial_ms: int = 100, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(88)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(2)

        self._caption = QLabel(t("interval_caption"), self)
        self._caption.setFont(sans_font(10))
        self._caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._caption.setStyleSheet(f"color: {MUTED_TEXT}; background: transparent;")

        self._value_label = QLabel(f"{initial_ms} ms", self)
        self._value_label.setFont(mono_font(30, bold=True))
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._value_label.setStyleSheet(f"color: {INK}; background: transparent;")
        self._value_label.setToolTip(t("interval_tooltip"))

        self.slider = TickSlider(10, 1000, initial_ms, self)
        self.slider.value_changed.connect(self._on_slider_change)

        layout.addWidget(self._caption)
        layout.addWidget(self._value_label)
        layout.addWidget(self.slider)

    def set_interval(self, ms: int) -> None:
        self._value_label.setText(f"{ms} ms")
        self.slider.set_value(ms, emit=False)

    def _on_slider_change(self, ms: int) -> None:
        self._value_label.setText(f"{ms} ms")
        self.interval_changed.emit(ms)

    def wheelEvent(self, event) -> None:
        self.slider.wheelEvent(event)


class MiniTimeline(QWidget):
    """Ultra-thin geometric event density bar for recorded tracks."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bins: list[float] = [0.0] * 28
        self._progress: float = 0.0
        self.setFixedHeight(20)

    def set_data(self, bins: list[float], progress: float = 0.0) -> None:
        self._bins = bins
        self._progress = max(0.0, min(1.0, progress))
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        margin = 10.0
        w = self.width() - margin * 2.0
        cy = self.height() / 2.0

        # Baseline
        p.setPen(QPen(Q_HAIRLINE, 1.0))
        p.drawLine(QPointF(margin, cy), QPointF(self.width() - margin, cy))

        n = max(1, len(self._bins))
        step = w / n
        for i, val in enumerate(self._bins):
            x = margin + i * step + step * 0.5
            frac = i / max(1, n - 1)
            bar_h = 2.0 + val * 12.0
            color = Q_MINT if (self._progress > 0.0 and frac <= self._progress) else (Q_INK if val > 0.02 else Q_HAIRLINE)
            p.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(x, cy - bar_h / 2.0), QPointF(x, cy + bar_h / 2.0))

        # Playhead indicator
        if 0.0 < self._progress < 1.0:
            px = margin + self._progress * w
            p.setPen(QPen(Q_MINT, 1.2))
            p.drawLine(QPointF(px, 1.0), QPointF(px, self.height() - 1.0))

        p.end()


class RecordTrackPanel(QWidget):
    """Track summary & quick controls shown in 录制回放 mode."""

    record_clicked = Signal()
    playback_clicked = Signal()
    clear_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hk_record = "F7"
        self._hk_play = "F8"
        self.setFixedHeight(88)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(2)

        self._caption = QLabel(t("record_track_idle", n=0), self)
        self._caption.setFont(sans_font(10))
        self._caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._caption.setStyleSheet(f"color: {MUTED_TEXT}; background: transparent;")

        self._duration_label = QLabel("0.00 s", self)
        self._duration_label.setFont(mono_font(26, bold=True))
        self._duration_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._duration_label.setStyleSheet(f"color: {INK}; background: transparent;")

        self.timeline = MiniTimeline(self)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(10, 0, 10, 0)
        btn_row.setSpacing(6)

        self.btn_rec = self._mini_btn(t("record_btn_start", k=self._hk_record))
        self.btn_play = self._mini_btn(t("play_btn_start", k=self._hk_play))
        self.btn_clear = self._mini_btn(t("clear_btn"))

        self.btn_rec.clicked.connect(self.record_clicked.emit)
        self.btn_play.clicked.connect(self.playback_clicked.emit)
        self.btn_clear.clicked.connect(self.clear_clicked.emit)

        btn_row.addWidget(self.btn_rec, 1)
        btn_row.addWidget(self.btn_play, 1)
        btn_row.addWidget(self.btn_clear, 0)

        layout.addWidget(self._caption)
        layout.addWidget(self._duration_label)
        layout.addWidget(self.timeline)
        layout.addLayout(btn_row)

    def _mini_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text, self)
        btn.setFixedHeight(20)
        btn.setFont(sans_font(10))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {BG_PAPER};
                color: {INK};
                border: 1px solid {INK};
                border-radius: 5px;
                padding: 0 7px;
            }}
            QPushButton:hover {{
                background: {SURFACE_ALT};
            }}
            QPushButton:disabled {{
                color: {FAINT_TEXT};
                border-color: {HAIRLINE};
            }}
            """
        )
        return btn

    def set_hotkeys(self, record_key: str, playback_key: str) -> None:
        self._hk_record = record_key
        self._hk_play = playback_key
        if self.btn_rec.text() != t("record_btn_stop"):
            self.btn_rec.setText(t("record_btn_start", k=self._hk_record))
        if self.btn_play.text() != t("play_btn_stop"):
            self.btn_play.setText(t("play_btn_start", k=self._hk_play))

    def update_track(
        self,
        duration_s: float,
        event_count: int,
        bins: list[float],
        progress: float = 0.0,
        recording: bool = False,
        playing: bool = False,
    ) -> None:
        if recording:
            self._caption.setText(t("record_track_rec", n=event_count))
            self.btn_rec.setText(t("record_btn_stop"))
            self.btn_play.setEnabled(False)
            self.btn_clear.setEnabled(False)
        elif playing:
            self._caption.setText(t("record_track_play", n=event_count))
            self.btn_rec.setEnabled(False)
            self.btn_play.setText(t("play_btn_stop"))
            self.btn_clear.setEnabled(False)
        else:
            self._caption.setText(t("record_track_idle", n=event_count))
            self.btn_rec.setText(t("record_btn_start", k=self._hk_record))
            self.btn_rec.setEnabled(True)
            self.btn_play.setText(t("play_btn_start", k=self._hk_play))
            self.btn_play.setEnabled(event_count > 0)
            self.btn_clear.setEnabled(event_count > 0)

        self._duration_label.setText(f"{duration_s:.2f} s")
        self.timeline.set_data(bins, progress)


class ActionButton(QWidget):
    """Bottom large pill button with breathing pulse animation when running."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = t("action_start_click", k="F6")
        self._active = False
        self._recording = False
        self._hovered = False
        self._pressed = False
        self._pulse = 0.0
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def set_state(self, text: str, active: bool = False, recording: bool = False) -> None:
        self._text = text
        self._active = active
        self._recording = recording
        if active or recording:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
            self._pulse = 0.0
        self.update()

    def _tick(self) -> None:
        self._pulse += 0.12
        self.update()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self.update()
        if was_pressed and event.button() == Qt.MouseButton.LeftButton:
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        inset = 1.5 if self._pressed else 0.75
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        r = rect.height() / 2.0

        # Subtle breathing border pulse when active
        if self._active:
            wave = 0.5 + 0.5 * math.sin(self._pulse)
            bg = QColor(INK)
            p.setPen(QPen(Q_MINT, 1.4))
            p.setBrush(bg)
            p.drawRoundedRect(rect, r, r)
            # Soft inner mint breathing ring (still flat, no blur/shadow)
            ring_color = QColor(MINT)
            ring_color.setAlpha(int(40 + 75 * wave))
            p.setPen(QPen(ring_color, 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(2.5, 2.5, -2.5, -2.5), r - 2.5, r - 2.5)
            text_color = Q_BG
            dot_color = QColor(MINT)
            dot_color.setAlpha(int(140 + 115 * wave))
        elif self._recording:
            wave = 0.5 + 0.5 * math.sin(self._pulse * 1.4)
            p.setPen(QPen(Q_INK, 1.2))
            p.setBrush(Q_SURFACE_ALT)
            p.drawRoundedRect(rect, r, r)
            text_color = Q_INK
            dot_color = QColor(INK)
            dot_color.setAlpha(int(100 + 155 * wave))
        else:
            bg = Q_SURFACE_ALT if self._hovered else Q_BG
            p.setPen(QPen(Q_INK, 1.0))
            p.setBrush(bg)
            p.drawRoundedRect(rect, r, r)
            text_color = Q_INK
            dot_color = Q_MINT

        # Label
        p.setFont(sans_font(12, bold=True))
        p.setPen(text_color)
        text_rect = QRectF(rect.left() + 8.0, rect.top(), rect.width() - 28.0, rect.height())
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._text)

        # Mint status dot on right
        dot_cx = rect.right() - 20.0
        dot_cy = rect.center().y()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(dot_color)
        p.drawEllipse(QPointF(dot_cx, dot_cy), 4.2, 4.2)

        p.end()


class HotkeyEditButton(QPushButton):
    """Compact button that captures a single hotkey (or modifier combo) when clicked."""

    hotkey_changed = Signal(str)
    capturing_changed = Signal(bool)

    def __init__(self, hotkey: str, parent: QWidget | None = None) -> None:
        super().__init__(hotkey, parent)
        self._hotkey = hotkey
        self._capturing = False
        self.setFixedHeight(22)
        self.setMinimumWidth(62)
        self.setFont(mono_font(10, bold=True))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._apply_style()
        self.clicked.connect(self._begin_capture)

    def hotkey(self) -> str:
        return self._hotkey

    def set_hotkey(self, hotkey: str) -> None:
        self._hotkey = hotkey
        self._capturing = False
        self.setText(hotkey)
        self._apply_style()

    def _apply_style(self) -> None:
        if self._capturing:
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background: {SURFACE_ALT};
                    color: {MINT};
                    border: 1.5px solid {MINT};
                    border-radius: 5px;
                    padding: 0 4px;
                }}
                """
            )
        else:
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background: {BG_PAPER};
                    color: {INK};
                    border: 1px solid {INK};
                    border-radius: 5px;
                    padding: 0 4px;
                }}
                QPushButton:hover {{
                    background: {SURFACE_ALT};
                }}
                """
            )

    def _begin_capture(self) -> None:
        if self._capturing:
            return
        self._capturing = True
        self.setText(t("settings_hk_press"))
        self._apply_style()
        self.setFocus()
        self.grabKeyboard()
        self.capturing_changed.emit(True)

    def _end_capture(self, new_key: str | None = None) -> None:
        if not self._capturing:
            return
        self._capturing = False
        try:
            self.releaseKeyboard()
        except Exception:
            pass
        if new_key is not None:
            self._hotkey = new_key
            self.setText(new_key)
            self._apply_style()
            self.capturing_changed.emit(False)
            self.hotkey_changed.emit(new_key)
        else:
            self.setText(self._hotkey)
            self._apply_style()
            self.capturing_changed.emit(False)

    def keyPressEvent(self, event) -> None:
        if not self._capturing:
            super().keyPressEvent(event)
            return
        event.accept()
        if event.key() == Qt.Key.Key_Escape:
            self._end_capture(None)
            return
        spec = qt_event_to_hotkey_str(int(event.key()), event.modifiers())
        if spec is not None:
            self._end_capture(spec)

    def focusOutEvent(self, event) -> None:
        if self._capturing:
            self._end_capture(None)
        super().focusOutEvent(event)


class SettingsDrawer(QWidget):
    """Collapsible advanced settings overlay drawer (no shadow, 1px hairline)."""

    settings_changed = Signal()
    hotkeys_changed = Signal(str, str)  # (role, new_key)
    hotkey_capturing_changed = Signal(bool)
    capture_pos_requested = Signal()
    closed = Signal()

    def __init__(self, settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"""
            SettingsDrawer {{
                background: {BG_PAPER};
                border-bottom: 1px solid {INK};
            }}
            QCheckBox {{
                color: {INK};
                spacing: 6px;
                background: transparent;
            }}
            QCheckBox::indicator {{
                width: 13px;
                height: 13px;
                border: 1px solid {INK};
                border-radius: 3px;
                background: {BG_PAPER};
            }}
            QCheckBox::indicator:checked {{
                background: {MINT};
                border-color: {INK};
            }}
            QSpinBox {{
                background: {BG_PAPER};
                color: {INK};
                border: 1px solid {INK};
                border-radius: 4px;
                padding: 1px 4px;
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                width: 14px;
                border: none;
                background: transparent;
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel(t("settings_title"), self)
        title.setFont(sans_font(12, bold=True))
        title.setStyleSheet(f"color: {INK};")
        ver = QLabel(f"v{APP_VERSION}", self)
        ver.setFont(mono_font(10))
        ver.setStyleSheet(f"color: {FAINT_TEXT};")
        hdr.addWidget(title)
        hdr.addStretch(1)
        hdr.addWidget(ver)
        root.addLayout(hdr)

        div = QWidget(self)
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {HAIRLINE};")
        root.addWidget(div)

        # 1. Anti-detection random delay
        row_rand = QHBoxLayout()
        self.chk_rand = QCheckBox(t("settings_random"), self)
        self.chk_rand.setFont(sans_font(11))
        self.chk_rand.setChecked(settings.random_delay_enabled)
        self.spn_rand = QSpinBox(self)
        self.spn_rand.setFont(mono_font(11))
        self.spn_rand.setRange(1, 500)
        self.spn_rand.setSuffix(" ms")
        self.spn_rand.setValue(settings.random_delay_ms)
        self.spn_rand.setFixedWidth(74)
        row_rand.addWidget(self.chk_rand)
        row_rand.addStretch(1)
        lbl_pm = QLabel("±", self)
        lbl_pm.setFont(mono_font(11))
        lbl_pm.setStyleSheet(f"color: {MUTED_TEXT};")
        row_rand.addWidget(lbl_pm)
        row_rand.addWidget(self.spn_rand)
        root.addLayout(row_rand)

        # 2. Click count limit
        row_limit = QHBoxLayout()
        self.chk_limit = QCheckBox(t("settings_limit"), self)
        self.chk_limit.setFont(sans_font(11))
        self.chk_limit.setChecked(settings.click_limit_enabled)
        self.spn_limit = QSpinBox(self)
        self.spn_limit.setFont(mono_font(11))
        self.spn_limit.setRange(1, 999999)
        self.spn_limit.setSuffix(t("settings_limit_suffix"))
        self.spn_limit.setValue(settings.click_limit)
        self.spn_limit.setFixedWidth(84)
        row_limit.addWidget(self.chk_limit)
        row_limit.addStretch(1)
        row_limit.addWidget(self.spn_limit)
        root.addLayout(row_limit)

        # 3. Coordinate lock
        row_lock = QHBoxLayout()
        self.chk_lock = QCheckBox(t("settings_lock"), self)
        self.chk_lock.setFont(sans_font(11))
        self.chk_lock.setChecked(settings.lock_position_enabled)
        self.btn_capture = QPushButton(t("settings_capture"), self)
        self.btn_capture.setFont(sans_font(10))
        self.btn_capture.setFixedSize(46, 22)
        self.btn_capture.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_capture.setStyleSheet(
            f"""
            QPushButton {{
                background: {BG_PAPER};
                color: {INK};
                border: 1px solid {INK};
                border-radius: 5px;
            }}
            QPushButton:hover {{ background: {SURFACE_ALT}; }}
            """
        )
        row_lock.addWidget(self.chk_lock)
        row_lock.addStretch(1)
        row_lock.addWidget(self.btn_capture)
        root.addLayout(row_lock)

        row_xy = QHBoxLayout()
        row_xy.setContentsMargins(20, 0, 0, 0)
        lbl_x = QLabel("X", self)
        lbl_x.setFont(mono_font(10))
        lbl_x.setStyleSheet(f"color: {MUTED_TEXT};")
        self.spn_x = QSpinBox(self)
        self.spn_x.setFont(mono_font(10))
        self.spn_x.setRange(-10000, 10000)
        self.spn_x.setValue(settings.lock_x)
        self.spn_x.setFixedWidth(74)
        lbl_y = QLabel("Y", self)
        lbl_y.setFont(mono_font(10))
        lbl_y.setStyleSheet(f"color: {MUTED_TEXT};")
        self.spn_y = QSpinBox(self)
        self.spn_y.setFont(mono_font(10))
        self.spn_y.setRange(-10000, 10000)
        self.spn_y.setValue(settings.lock_y)
        self.spn_y.setFixedWidth(74)
        row_xy.addWidget(lbl_x)
        row_xy.addWidget(self.spn_x)
        row_xy.addStretch(1)
        row_xy.addWidget(lbl_y)
        row_xy.addWidget(self.spn_y)
        root.addLayout(row_xy)

        # 4. Playback loops
        row_loop = QHBoxLayout()
        lbl_loop = QLabel(t("settings_loops"), self)
        lbl_loop.setFont(sans_font(11))
        lbl_loop.setStyleSheet(f"color: {INK};")
        self.spn_loop = QSpinBox(self)
        self.spn_loop.setFont(mono_font(11))
        self.spn_loop.setRange(0, 9999)
        self.spn_loop.setValue(settings.playback_loops)
        self.spn_loop.setFixedWidth(68)
        row_loop.addWidget(lbl_loop)
        row_loop.addStretch(1)
        row_loop.addWidget(self.spn_loop)
        root.addLayout(row_loop)

        # 5. Custom global hotkeys
        hk_div = QWidget(self)
        hk_div.setFixedHeight(1)
        hk_div.setStyleSheet(f"background: {HAIRLINE};")
        root.addWidget(hk_div)

        lbl_hk = QLabel(t("settings_hotkeys"), self)
        lbl_hk.setFont(sans_font(10))
        lbl_hk.setStyleSheet(f"color: {MUTED_TEXT};")
        root.addWidget(lbl_hk)

        hk_row = QHBoxLayout()
        hk_row.setContentsMargins(0, 0, 0, 0)
        hk_row.setSpacing(6)

        self.hk_click_btn = self._add_hk_cell(
            hk_row, t("settings_hk_click"), settings.hotkey_click, "click"
        )
        self.hk_record_btn = self._add_hk_cell(
            hk_row, t("settings_hk_record"), settings.hotkey_record, "record"
        )
        self.hk_play_btn = self._add_hk_cell(
            hk_row, t("settings_hk_play"), settings.hotkey_playback, "playback"
        )
        root.addLayout(hk_row)

        # Wire events
        for w in (self.chk_rand, self.chk_limit, self.chk_lock):
            w.toggled.connect(self._apply)
        for s in (self.spn_rand, self.spn_limit, self.spn_x, self.spn_y, self.spn_loop):
            s.valueChanged.connect(self._apply)
        self.btn_capture.clicked.connect(self.capture_pos_requested.emit)

        # Subtle note & done button
        root.addStretch(1)
        done_btn = QPushButton(t("settings_done"), self)
        done_btn.setFixedHeight(28)
        done_btn.setFont(sans_font(11, bold=True))
        done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        done_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {INK};
                color: {BG_PAPER};
                border: 1px solid {INK};
                border-radius: 14px;
            }}
            QPushButton:hover {{ opacity: 0.9; }}
            """
        )
        done_btn.clicked.connect(self.closed.emit)
        root.addWidget(done_btn)

    def _add_hk_cell(
        self, parent_layout: QHBoxLayout, label_text: str, value: str, role: str
    ) -> HotkeyEditButton:
        cell = QVBoxLayout()
        cell.setSpacing(2)
        lbl = QLabel(label_text, self)
        lbl.setFont(sans_font(9))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(f"color: {MUTED_TEXT};")
        btn = HotkeyEditButton(value, self)
        btn.hotkey_changed.connect(lambda key, r=role: self.hotkeys_changed.emit(r, key))
        btn.capturing_changed.connect(self.hotkey_capturing_changed.emit)
        cell.addWidget(lbl)
        cell.addWidget(btn)
        parent_layout.addLayout(cell, 1)
        return btn

    def set_hotkey_value(self, role: str, value: str) -> None:
        if role == "click":
            self.hk_click_btn.set_hotkey(value)
        elif role == "record":
            self.hk_record_btn.set_hotkey(value)
        elif role == "playback":
            self.hk_play_btn.set_hotkey(value)

    def set_captured_pos(self, x: int, y: int) -> None:
        self.spn_x.blockSignals(True)
        self.spn_y.blockSignals(True)
        self.spn_x.setValue(x)
        self.spn_y.setValue(y)
        self.spn_x.blockSignals(False)
        self.spn_y.blockSignals(False)
        self.chk_lock.setChecked(True)
        self._apply()

    def _apply(self) -> None:
        s = self._settings
        s.random_delay_enabled = self.chk_rand.isChecked()
        s.random_delay_ms = self.spn_rand.value()
        s.click_limit_enabled = self.chk_limit.isChecked()
        s.click_limit = self.spn_limit.value()
        s.lock_position_enabled = self.chk_lock.isChecked()
        s.lock_x = self.spn_x.value()
        s.lock_y = self.spn_y.value()
        s.playback_loops = self.spn_loop.value()
        self.settings_changed.emit()
