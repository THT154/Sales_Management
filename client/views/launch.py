"""Application launch: apply theme, show login dialog, open MainWindow."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import qtawesome as qta
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPainter, QPixmap
from PyQt5.QtWidgets import QDialog

from ..styles.colors import Colors
from ..styles.theme import build_stylesheet
from .login_dialog import LoginDialog
from .main_window import MainWindow


def _make_check_icon_png() -> str:
    """Render the FA6 checkmark as a 18×18 white PNG and return its path.

    QSS ``image: url(...)`` on QCheckBox::indicator:checked needs a raster
    or SVG file path.  We render from qtawesome at runtime so no static asset
    file is needed.

    Returns the absolute POSIX path to a temporary PNG valid for the lifetime
    of the process (temp files on Windows are not auto-deleted until closed).
    """
    icon = qta.icon("fa6s.check", color=Colors.WHITE, scale_factor=0.7)
    pixmap: QPixmap = icon.pixmap(18, 18)

    # Write to a named temp file that persists while the process runs.
    fd, path = tempfile.mkstemp(suffix=".png", prefix="saleshub_check_")
    os.close(fd)
    pixmap.save(path, "PNG")
    return Path(path).as_posix()


def launch(app, controllers) -> int:
    """Wire theme + login + main window, then enter the Qt event loop.

    Parameters
    ----------
    app:
        The QApplication instance created in ``client/main.py``.
    controllers:
        ``AppControllers`` composition root.

    Returns
    -------
    int
        Exit code passed to ``sys.exit()``.
    """
    app.setFont(QFont("Segoe UI", 13))

    # Render the checkbox checkmark from qtawesome (fa6s.check → white PNG).
    # This avoids keeping a static check.svg asset in the resources directory.
    check_icon_path = _make_check_icon_png()
    app.setStyleSheet(build_stylesheet(check_icon_path))

    login = LoginDialog(controllers.auth)
    if login.exec_() != QDialog.Accepted:
        return 0

    window = MainWindow(controllers, login.user)
    window.show()
    # Keep a reference alive for the duration of the Qt event loop.
    app._main_window = window
    return app.exec_()
