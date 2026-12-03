"""Pin Qt5 platform plugins to the DLLs bundled with PyQt5.

Must be imported **before** any PyQt5 widget or QApplication is created.

Problem: when other packages (e.g. matplotlib, qtawesome) add their own
Qt DLL directories to PATH, or when QT_PLUGIN_PATH is set by an IDE,
PyQt5 may try to load an incompatible ``qwindows.dll`` and crash with:

    qt.qpa.plugin: Could not find the Qt platform plugin "windows" in ""

Solution: resolve the plugin root from the PyQt5 package location itself,
set the environment variables *before* Qt loads any plugin, and register
the library path explicitly via QCoreApplication.
"""
from __future__ import annotations

import os

import PyQt5 as _pyqt5

# ---------------------------------------------------------------------------
# Resolve paths from the installed PyQt5 package — not from PATH
# ---------------------------------------------------------------------------

_QT5_DIR = os.path.join(os.path.dirname(_pyqt5.__file__), "Qt5")
_QT_BIN = os.path.join(_QT5_DIR, "bin")
_QT_PLUGIN_ROOT = os.path.join(_QT5_DIR, "plugins")
_QT_PLATFORMS = os.path.join(_QT_PLUGIN_ROOT, "platforms")

# ---------------------------------------------------------------------------
# 1. Add the Qt5/bin DLL directory so Windows can resolve qwindows.dll
# ---------------------------------------------------------------------------

if os.name == "nt" and os.path.isdir(_QT_BIN):
    # add_dll_directory is available on Python 3.8+ / Windows
    try:
        os.add_dll_directory(_QT_BIN)
    except (AttributeError, OSError):
        pass
    # Prepend to PATH as a fallback for older loaders
    os.environ["PATH"] = _QT_BIN + os.pathsep + os.environ.get("PATH", "")

# ---------------------------------------------------------------------------
# 2. Force Qt to look for plugins only inside the PyQt5 package
# ---------------------------------------------------------------------------

# Remove any IDE-injected QT_PLUGIN_PATH that might point at the wrong Qt
os.environ.pop("QT_PLUGIN_PATH", None)

# Point the platform plugin loader at our bundled platforms/ directory
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = _QT_PLATFORMS

# ---------------------------------------------------------------------------
# 3. Register the library path with QCoreApplication (belt-and-suspenders)
#    This runs at import time, before QApplication is instantiated.
# ---------------------------------------------------------------------------

if os.path.isdir(_QT_PLUGIN_ROOT):
    # QCoreApplication.addLibraryPath can be called before QApplication exists
    from PyQt5.QtCore import QCoreApplication
    QCoreApplication.addLibraryPath(_QT_PLUGIN_ROOT)
