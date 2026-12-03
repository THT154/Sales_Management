"""Application composition root: wire services, controllers, then launch views.

Entry points
------------
- ``python run_desktop.py``          (server + UI on the host machine)
- ``python -m client.main``          (UI only on a LAN workstation)
"""
import sys

# qt_setup MUST be the very first client import — it pins the Qt5 platform
# plugin path before QApplication is instantiated.  Moving it lower breaks
# the "windows" platform plugin lookup on Windows.
from . import qt_setup  # noqa: F401

from PyQt5.QtCore import QSettings
from PyQt5.QtWidgets import QApplication

from .api import Api
from .controllers import AppControllers
from .views import launch


def main() -> None:
    app = QApplication(sys.argv)
    api = Api()
    settings = QSettings("SalesHub", "SalesManagement")
    controllers = AppControllers(api, settings)
    sys.exit(launch(app, controllers))


if __name__ == "__main__":
    main()
