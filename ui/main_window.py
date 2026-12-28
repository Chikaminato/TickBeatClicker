"""Main frameless 280x430 window for TICK / BEAT Auto Clicker."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from core.click_engine import ClickEngine, get_cursor_pos
from core.config import (
    APP_VERSION,
    get_app_icon_path,
    load_settings,
    save_settings,
)
from core.hotkeys import GlobalHotkeyManager
from core.i18n import t
from core.recorder import RecordEngine
from .theme import (
    BG_PAPER,
    FAINT_TEXT,
    Q_BG,
    Q_INK,
    WIN_HEIGHT,
    WIN_WIDTH,
    mono_font,
    sans_font,
)
from .widgets import (
    ActionButton,
    ButtonSegment,
    IntervalPanel,
    MouseVisualizer,
    PillToggle,
    RecordTrackPanel,
    SettingsDrawer,
    StatusPill,
    TitleBar,
)


class MainWindow(QWidget):
    """Compact vertical paper-white auto clicker window."""

    # Thread-safe UI bridge signals from background workers
    _click_fired = Signal(int)
    _click_stopped = Signal()
    _record_tick = Signal(float, int)
    _record_click_vis = Signal(str)
    _playback_progress = Signal(float, float, int)
    _playback_stopped = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()

        # Core engines
        self.click_engine = ClickEngine(
            on_click=lambda count: self._click_fired.emit(count),
            on_finished=lambda: self._click_stopped.emit(),
        )
        self.record_engine = RecordEngine(
            on_record_tick=lambda t, cnt: self._record_tick.emit(t, cnt),
            on_click_event=lambda btn: self._record_click_vis.emit(btn),
            on_playback_progress=lambda t, total, loop_idx: self._playback_progress.emit(t, total, loop_idx),
            on_playback_finished=lambda: self._playback_stopped.emit(),
        )
        self.hotkeys = GlobalHotkeyManager(
            self,
            click_key=self.settings.hotkey_click,
            record_key=self.settings.hotkey_record,
            playback_key=self.settings.hotkey_playback,
        )

        self._sync_engine_settings()
        self._drawer_open = False
        self._capture_timer = QTimer(self)
        self._capture_timer.setSingleShot(True)
        self._capture_countdown = 0

        self._setup_window()
        self._build_ui()
        self._setup_tray_icon()
        self._connect_signals()

        self.hotkeys.start()
        self._refresh_action_button()

    def _setup_window(self) -> None:
        self.setWindowTitle(t("app_name"))
        self.setFixedSize(WIN_WIDTH, WIN_HEIGHT)
        icon_path = get_app_icon_path()
        self._app_icon = QIcon(str(icon_path)) if icon_path.exists() else QIcon()
        if not self._app_icon.isNull():
            self.setWindowIcon(self._app_icon)
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window
        if self.settings.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setStyleSheet(f"background: {BG_PAPER};")

    def _setup_tray_icon(self) -> None:
        self.tray_icon: QSystemTrayIcon | None = None
        if not QSystemTrayIcon.isSystemTrayAvailable() or self._app_icon.isNull():
            return
        tray = QSystemTrayIcon(self._app_icon, self)
        tray.setToolTip(f"{t('app_name')} v{APP_VERSION}")

        menu = QMenu(self)
        act_show = QAction(t("tray_show"), self)
        act_show.triggered.connect(self._restore_window)
        self._act_tray_toggle = QAction(
            t("tray_start_click", k=self.settings.hotkey_click), self
        )
        self._act_tray_toggle.triggered.connect(self.toggle_clicking)
        act_quit = QAction(t("tray_quit"), self)
        act_quit.triggered.connect(self.close)

        menu.addAction(act_show)
        menu.addAction(self._act_tray_toggle)
        menu.addSeparator()
        menu.addAction(act_quit)

        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()
        self.tray_icon = tray

    def _restore_window(self) -> None:
        self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self._restore_window()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 1. Titlebar
        self.titlebar = TitleBar(self)
        self.titlebar.set_pinned(self.settings.always_on_top)
        root.addWidget(self.titlebar)

        # Content container
        content = QWidget(self)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(18, 14, 18, 10)
        content_layout.setSpacing(0)

        # 2. Status pill (centered)
        status_row = QHBoxLayout()
        status_row.addStretch(1)
        self.status_pill = StatusPill(content)
        status_row.addWidget(self.status_pill)
        status_row.addStretch(1)
        content_layout.addLayout(status_row)

        content_layout.addSpacing(4)

        # Geometric mouse visualizer with expanding ripples
        self.mouse_vis = MouseVisualizer(content)
        self.mouse_vis.set_button(self.settings.mouse_button)
        content_layout.addWidget(self.mouse_vis)

        content_layout.addSpacing(4)

        # Mode switch: [ 基础连点 | 录制回放 ]
        toggle_row = QHBoxLayout()
        toggle_row.addStretch(1)
        self.mode_toggle = PillToggle(t("mode_basic"), t("mode_record"), content)
        toggle_row.addWidget(self.mode_toggle)
        toggle_row.addStretch(1)
        content_layout.addLayout(toggle_row)

        content_layout.addSpacing(12)

        # 3. Control panels (stacked: Basic Interval vs Record Track)
        self.panel_stack = QStackedWidget(content)
        self.panel_stack.setFixedHeight(88)
        self.interval_panel = IntervalPanel(self.settings.interval_ms, content)
        self.record_panel = RecordTrackPanel(content)
        self.record_panel.set_hotkeys(
            self.settings.hotkey_record, self.settings.hotkey_playback
        )
        self.panel_stack.addWidget(self.interval_panel)
        self.panel_stack.addWidget(self.record_panel)
        content_layout.addWidget(self.panel_stack)

        content_layout.addSpacing(10)

        # Mouse button selector: [ 左键 | 中键 | 右键 ]
        self.btn_segment = ButtonSegment(content)
        self.btn_segment.set_selected(self.settings.mouse_button)
        content_layout.addWidget(self.btn_segment)

        content_layout.addSpacing(14)

        # 4. Action bottom bar
        self.action_btn = ActionButton(content)
        content_layout.addWidget(self.action_btn)

        content_layout.addSpacing(6)

        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(4, 0, 2, 0)
        footer_row.setSpacing(6)

        self.hint_label = QLabel("", content)
        self.hint_label.setFont(sans_font(9))
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.hint_label.setStyleSheet(f"color: {FAINT_TEXT}; background: transparent;")

        self.version_label = QLabel(f"v{APP_VERSION}", content)
        self.version_label.setFont(mono_font(9))
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.version_label.setStyleSheet(f"color: {FAINT_TEXT}; background: transparent;")

        footer_row.addWidget(self.hint_label, 1)
        footer_row.addWidget(self.version_label, 0)
        content_layout.addLayout(footer_row)

        root.addWidget(content, 1)

        # Collapsible Settings Drawer overlay (slides down from beneath titlebar)
        self.drawer = SettingsDrawer(self.settings, self)
        self._drawer_height = 356
        self.drawer.setGeometry(1, 36, WIN_WIDTH - 2, 0)
        self.drawer.hide()

        self._drawer_anim = QPropertyAnimation(self.drawer, b"geometry", self)
        self._drawer_anim.setDuration(190)
        self._drawer_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._drawer_anim.finished.connect(self._on_drawer_anim_finished)

    def _connect_signals(self) -> None:
        # Titlebar
        self.titlebar.pin_toggled.connect(self._on_pin_toggled)
        self.titlebar.minimize_clicked.connect(self.showMinimized)
        self.titlebar.settings_toggled.connect(self._toggle_drawer)
        self.titlebar.close_clicked.connect(self.close)

        # Controls
        self.mode_toggle.mode_changed.connect(self._on_mode_changed)
        self.interval_panel.interval_changed.connect(self._on_interval_changed)
        self.btn_segment.button_changed.connect(self._on_button_changed)
        self.action_btn.clicked.connect(self._on_primary_action)

        # Record track panel
        self.record_panel.record_clicked.connect(self.toggle_recording)
        self.record_panel.playback_clicked.connect(self.toggle_playback)
        self.record_panel.clear_clicked.connect(self._clear_recording)

        # Settings drawer
        self.drawer.settings_changed.connect(self._on_advanced_settings_changed)
        self.drawer.hotkeys_changed.connect(self._on_hotkey_changed)
        self.drawer.hotkey_capturing_changed.connect(self._on_hotkey_capturing)
        self.drawer.capture_pos_requested.connect(self._start_capture_countdown)
        self.drawer.closed.connect(lambda: self._toggle_drawer(False))

        # Global hotkeys
        self.hotkeys.toggle_click.connect(self.toggle_clicking)
        self.hotkeys.toggle_record.connect(self.toggle_recording)
        self.hotkeys.toggle_playback.connect(self.toggle_playback)
        self.hotkeys.registration_warning.connect(self._show_hint_temporarily)

        # Worker bridges
        self._click_fired.connect(self._on_click_fired_ui)
        self._click_stopped.connect(self._on_click_stopped_ui)
        self._record_tick.connect(self._on_record_tick_ui)
        self._record_click_vis.connect(self._on_record_click_vis_ui)
        self._playback_progress.connect(self._on_playback_progress_ui)
        self._playback_stopped.connect(self._on_playback_stopped_ui)

        # Capture timer
        self._capture_timer.timeout.connect(self._capture_step)

    def _sync_engine_settings(self) -> None:
        s = self.settings
        e = self.click_engine
        e.interval_ms = s.interval_ms
        e.button = s.mouse_button
        e.random_delay_enabled = s.random_delay_enabled
        e.random_delay_ms = s.random_delay_ms
        e.click_limit_enabled = s.click_limit_enabled
        e.click_limit = s.click_limit
        e.lock_position_enabled = s.lock_position_enabled
        e.lock_x = s.lock_x
        e.lock_y = s.lock_y

    def _on_pin_toggled(self, pinned: bool) -> None:
        self.settings.always_on_top = pinned
        save_settings(self.settings)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, pinned)
        self.show()

    def _toggle_drawer(self, opened: bool) -> None:
        if opened == self._drawer_open:
            return
        self._drawer_open = opened
        self.titlebar.set_settings_open(opened)
        self._drawer_anim.stop()
        if opened:
            self.drawer.show()
            self.drawer.raise_()
            self._drawer_anim.setStartValue(QRect(1, 36, WIN_WIDTH - 2, self.drawer.height()))
            self._drawer_anim.setEndValue(QRect(1, 36, WIN_WIDTH - 2, self._drawer_height))
        else:
            self._drawer_anim.setStartValue(QRect(1, 36, WIN_WIDTH - 2, self.drawer.height()))
            self._drawer_anim.setEndValue(QRect(1, 36, WIN_WIDTH - 2, 0))
        self._drawer_anim.start()

    def _on_drawer_anim_finished(self) -> None:
        if not self._drawer_open:
            self.drawer.hide()

    def _on_mode_changed(self, idx: int) -> None:
        self.panel_stack.setCurrentIndex(idx)
        if idx == 1:
            self.record_panel.update_track(
                self.record_engine.duration,
                self.record_engine.event_count,
                self.record_engine.density_bins(28),
                progress=0.0,
                recording=self.record_engine.is_recording,
                playing=self.record_engine.is_playing,
            )
        self._refresh_action_button()

    def _on_interval_changed(self, ms: int) -> None:
        self.settings.interval_ms = ms
        self.click_engine.interval_ms = ms
        save_settings(self.settings)

    def _on_button_changed(self, btn: str) -> None:
        self.settings.mouse_button = btn
        self.click_engine.button = btn
        self.mouse_vis.set_button(btn)
        save_settings(self.settings)

    def _on_advanced_settings_changed(self) -> None:
        self._sync_engine_settings()
        save_settings(self.settings)

    def _on_hotkey_capturing(self, capturing: bool) -> None:
        # Pause global hotkeys while recording a new binding so pressing F6 doesn't trigger clicking
        if capturing:
            self.hotkeys.stop()
        else:
            self.hotkeys.set_hotkeys(
                self.settings.hotkey_click,
                self.settings.hotkey_record,
                self.settings.hotkey_playback,
            )
            self.hotkeys.start()

    def _on_hotkey_changed(self, role: str, new_key: str) -> None:
        mapping = {
            "click": self.settings.hotkey_click,
            "record": self.settings.hotkey_record,
            "playback": self.settings.hotkey_playback,
        }
        other_keys = {v.upper() for k, v in mapping.items() if k != role}
        if new_key.upper() in other_keys:
            # Revert duplicate assignment and warn user
            self.drawer.set_hotkey_value(role, mapping[role])
            self._show_hint_temporarily(t("toast_hotkey_dup", k=new_key))
            return

        if role == "click":
            self.settings.hotkey_click = new_key
        elif role == "record":
            self.settings.hotkey_record = new_key
        elif role == "playback":
            self.settings.hotkey_playback = new_key

        save_settings(self.settings)
        self.hotkeys.set_hotkeys(
            self.settings.hotkey_click,
            self.settings.hotkey_record,
            self.settings.hotkey_playback,
        )
        self.record_panel.set_hotkeys(
            self.settings.hotkey_record, self.settings.hotkey_playback
        )
        self._refresh_action_button()

    def _start_capture_countdown(self) -> None:
        self._capture_countdown = 3
        self.drawer.btn_capture.setText("3s")
        self.drawer.btn_capture.setEnabled(False)
        self._capture_timer.start(1000)

    def _capture_step(self) -> None:
        self._capture_countdown -= 1
        if self._capture_countdown > 0:
            self.drawer.btn_capture.setText(f"{self._capture_countdown}s")
            self._capture_timer.start(1000)
        else:
            x, y = get_cursor_pos()
            self.drawer.set_captured_pos(x, y)
            self.drawer.btn_capture.setText(t("settings_capture"))
            self.drawer.btn_capture.setEnabled(True)
            self._show_hint_temporarily(t("toast_locked", x=x, y=y))

    def _show_hint_temporarily(self, msg: str) -> None:
        self.hint_label.setText(msg)
        QTimer.singleShot(2800, lambda: self.hint_label.setText(""))

    def _on_primary_action(self) -> None:
        if self.record_engine.is_recording:
            self.toggle_recording()
        elif self.record_engine.is_playing:
            self.toggle_playback()
        elif self.click_engine.is_running:
            self.toggle_clicking()
        elif self.mode_toggle.current_index() == 1:
            if self.record_engine.has_recording:
                self.toggle_playback()
            else:
                self.toggle_recording()
        else:
            self.toggle_clicking()

    def toggle_clicking(self) -> None:
        if self.click_engine.is_running:
            self.click_engine.stop()
            return
        # Stop recording or playback if active
        if self.record_engine.is_recording:
            self.record_engine.stop_recording()
        if self.record_engine.is_playing:
            self.record_engine.stop_playback()

        self._sync_engine_settings()
        if self.click_engine.start():
            self.status_pill.set_state("clicking", t("status_clicking"))
            self.mouse_vis.set_button(self.settings.mouse_button)
            self.mouse_vis.set_running(True)
            self._refresh_action_button()

    def toggle_recording(self) -> None:
        if self.record_engine.is_recording:
            dur = self.record_engine.stop_recording()
            self.status_pill.set_state("idle", t("status_idle"))
            self.mouse_vis.set_recording(False)
            self.record_panel.update_track(
                dur,
                self.record_engine.event_count,
                self.record_engine.density_bins(28),
                progress=0.0,
                recording=False,
                playing=False,
            )
            self._refresh_action_button()
            return

        if self.click_engine.is_running:
            self.click_engine.stop()
        if self.record_engine.is_playing:
            self.record_engine.stop_playback()

        self.mode_toggle.set_index(1, emit=False)
        self.panel_stack.setCurrentIndex(1)
        if self.record_engine.start_recording():
            self.status_pill.set_state("recording", t("status_recording"))
            self.mouse_vis.set_recording(True)
            self.record_panel.update_track(0.0, 0, [0.0] * 28, recording=True)
            self._refresh_action_button()

    def toggle_playback(self) -> None:
        if self.record_engine.is_playing:
            self.record_engine.stop_playback()
            return
        if self.record_engine.is_recording:
            self.record_engine.stop_recording()
        if self.click_engine.is_running:
            self.click_engine.stop()

        if not self.record_engine.has_recording:
            self._show_hint_temporarily(
                t("toast_no_record", k=self.settings.hotkey_record)
            )
            return

        self.mode_toggle.set_index(1, emit=False)
        self.panel_stack.setCurrentIndex(1)
        if self.record_engine.start_playback(
            loops=self.settings.playback_loops,
            speed=self.settings.playback_speed,
        ):
            self.status_pill.set_state("playback", t("status_playback"))
            self.mouse_vis.set_running(True)
            self.record_panel.update_track(
                self.record_engine.duration,
                self.record_engine.event_count,
                self.record_engine.density_bins(28),
                progress=0.0,
                playing=True,
            )
            self._refresh_action_button()

    def _clear_recording(self) -> None:
        self.record_engine.clear()
        self.record_panel.update_track(0.0, 0, [0.0] * 28)
        self._refresh_action_button()

    def _refresh_action_button(self) -> None:
        hk_c = self.settings.hotkey_click
        hk_r = self.settings.hotkey_record
        hk_p = self.settings.hotkey_playback
        if hasattr(self, "_act_tray_toggle"):
            self._act_tray_toggle.setText(
                t("tray_stop_click", k=hk_c)
                if self.click_engine.is_running
                else t("tray_start_click", k=hk_c)
            )
        if self.click_engine.is_running:
            self.action_btn.set_state(t("action_stop_click", k=hk_c), active=True)
        elif self.record_engine.is_recording:
            self.action_btn.set_state(t("action_stop_record", k=hk_r), recording=True)
        elif self.record_engine.is_playing:
            self.action_btn.set_state(t("action_stop_play", k=hk_p), active=True)
        elif self.mode_toggle.current_index() == 1:
            if self.record_engine.has_recording:
                self.action_btn.set_state(t("action_start_play", k=hk_p), active=False)
            else:
                self.action_btn.set_state(t("action_start_record", k=hk_r), active=False)
        else:
            self.action_btn.set_state(t("action_start_click", k=hk_c), active=False)

    # --- Thread-safe UI slots ---
    def _on_click_fired_ui(self, count: int) -> None:
        self.mouse_vis.trigger_click(self.settings.interval_ms, self.settings.mouse_button)

    def _on_click_stopped_ui(self) -> None:
        if not self.record_engine.is_playing and not self.record_engine.is_recording:
            self.status_pill.set_state("idle", t("status_idle"))
            self.mouse_vis.set_running(False)
        self._refresh_action_button()

    def _on_record_tick_ui(self, t: float, count: int) -> None:
        self.record_panel.update_track(
            t,
            count,
            self.record_engine.density_bins(28),
            progress=0.0,
            recording=True,
        )

    def _on_record_click_vis_ui(self, btn: str) -> None:
        self.mouse_vis.trigger_click(140, btn)

    def _on_playback_progress_ui(self, t: float, total: float, loop_idx: int) -> None:
        progress = min(1.0, t / max(0.01, total))
        self.record_panel.update_track(
            t,
            self.record_engine.event_count,
            self.record_engine.density_bins(28),
            progress=progress,
            playing=True,
        )

    def _on_playback_stopped_ui(self) -> None:
        if not self.click_engine.is_running and not self.record_engine.is_recording:
            self.status_pill.set_state("idle", t("status_idle"))
            self.mouse_vis.set_running(False)
        self.record_panel.update_track(
            self.record_engine.duration,
            self.record_engine.event_count,
            self.record_engine.density_bins(28),
            progress=0.0,
            playing=False,
        )
        self._refresh_action_button()

    def paintEvent(self, event) -> None:
        # Flat warm paper background with crisp 1px charcoal outer border (no shadow/gradient)
        p = QPainter(self)
        p.fillRect(self.rect(), Q_BG)
        p.setPen(QPen(Q_INK, 1.0))
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)
        p.end()

    def closeEvent(self, event) -> None:
        save_settings(self.settings)
        self.click_engine.stop()
        self.record_engine.stop_recording()
        self.record_engine.stop_playback()
        self.hotkeys.stop()
        if self.tray_icon is not None:
            self.tray_icon.hide()
        super().closeEvent(event)
