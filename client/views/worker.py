"""
Thin wrapper that runs a callable on a background QThread so API calls never
block the Qt event loop.

Usage
-----
    worker = ApiWorker(self.controller.load)
    worker.result.connect(self._on_data_loaded)
    worker.error.connect(lambda msg: notify_error(self, RuntimeError(msg)))
    worker.finished.connect(lambda: self.set_loading(False))
    worker.start()

The worker is a one-shot QThread: create a new instance for each request.
Keeping it as a plain QThread (rather than QRunnable) lets callers connect
to signals before start() and simplifies error propagation.
"""
from __future__ import annotations

from typing import Any, Callable

from PyQt5.QtCore import QThread, pyqtSignal


class ApiWorker(QThread):
    """Execute *fn(*args, **kwargs)* on a worker thread and emit the result.

    Signals
    -------
    result(object)
        Emitted with the return value of *fn* on success.
    error(str)
        Emitted with ``str(exception)`` when *fn* raises.
    """

    result: pyqtSignal = pyqtSignal(object)
    error: pyqtSignal = pyqtSignal(str)

    def __init__(
        self,
        fn: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    # QThread entry point — do NOT call directly; use .start() instead.
    def run(self) -> None:
        try:
            self.result.emit(self._fn(*self._args, **self._kwargs))
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))
