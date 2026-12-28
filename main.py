"""Entry point for TICK / BEAT Auto Clicker v1.0.1."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.config import APP_ID, APP_VERSION, get_app_icon_path
from core.i18n import t
from ui.main_window import MainWindow


def _set_windows_app_id() -> None:
    """Ensure Windows taskbar uses our custom icon instead of python.exe."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def main() -> int:
    _set_windows_app_id()

    app = QApplication(sys.argv)
    app.setApplicationName(t("app_name"))
    app.setApplicationVersion(APP_VERSION)
    app.setQuitOnLastWindowClosed(True)

    icon_path = get_app_icon_path()
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
