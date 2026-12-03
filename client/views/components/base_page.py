"""BasePage — lớp cha cho mọi trang nghiệp vụ.

Cung cấp:
- run_async / set_loading  : gọi API không block UI thread
- heading                  : tiêu đề trang
- table / fill             : tạo và điền QTableWidget chuẩn
- fill_product_table       : điền bảng sản phẩm kèm thumbnail ảnh
"""
from __future__ import annotations

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QIcon
from PyQt5.QtWidgets import (
    QAbstractItemView, QHeaderView, QLabel, QMessageBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ...styles.icons import product_image_pixmap
from ...styles.colors import Colors
from ..worker import ApiWorker


# Keep active workers alive even if their page is switched out while an API
# request is finishing. A QThread must never be garbage-collected while running.
_ACTIVE_WORKERS: set[ApiWorker] = set()


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------

def money(value) -> str:
    """Format a numeric value as Vietnamese đồng: 1,234,567 ₫"""
    return f"{value:,.0f} ₫"


def notify_error(parent, exc) -> None:
    """Show a warning dialog with the exception message."""
    QMessageBox.warning(parent, "Có lỗi", str(exc))


# ---------------------------------------------------------------------------
# BasePage
# ---------------------------------------------------------------------------

class BasePage(QWidget):
    """Base class for all feature pages.

    Each page receives its controller at construction time and must not
    import or instantiate controllers itself (dependency injection).
    """

    def __init__(self, controller) -> None:
        super().__init__()
        self.controller = controller
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 16, 18, 18)
        self.layout.setSpacing(11)
        self._workers: set[ApiWorker] = set()

    # ------------------------------------------------------------------
    # Async helper
    # ------------------------------------------------------------------

    def run_async(self, fn, on_result, on_error=None, *args, **kwargs) -> None:
        """Run *fn* on a background QThread and route the result back to
        the main thread via Qt signals.

        Parameters
        ----------
        fn:
            Callable executed off the main thread (a controller method).
        on_result:
            Slot called with the return value of *fn* on success.
        on_error:
            Slot called with ``str(exception)`` on failure.
            Defaults to showing a QMessageBox.
        *args / **kwargs:
            Forwarded verbatim to *fn*.
        """
        def _default_error(msg: str) -> None:
            notify_error(self, RuntimeError(msg))

        worker = ApiWorker(fn, *args, **kwargs)
        self._workers.add(worker)
        _ACTIVE_WORKERS.add(worker)
        self.set_loading(True)
        worker.result.connect(on_result)
        worker.error.connect(on_error or _default_error)
        worker.finished.connect(lambda w=worker: self._worker_finished(w))
        worker.start()

    def _worker_finished(self, worker: ApiWorker) -> None:
        self._workers.discard(worker)
        _ACTIVE_WORKERS.discard(worker)
        worker.deleteLater()
        self.set_loading(bool(self._workers))

    def set_loading(self, loading: bool) -> None:
        """Disable/re-enable the page while an API call is in flight.

        Subclasses may override to show a spinner overlay instead.
        """
        self.setEnabled(not loading)

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------

    def heading(self, title: str, subtitle: str = "") -> None:
        """Add a page title and optional subtitle label to the layout."""
        h = QLabel(title)
        h.setObjectName("pageTitle")
        self.layout.addWidget(h)
        if subtitle:
            detail = QLabel(subtitle)
            detail.setObjectName("pageSubtitle")
            self.layout.addWidget(detail)

    def table(self, headers: list[str]) -> QTableWidget:
        """Create and return a styled, read-only QTableWidget."""
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        # Keep selectable data tables consistent; the shared stylesheet adds
        # the blue highlighted-row state to every selected row.
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setAlternatingRowColors(True)
        t.setShowGrid(False)
        t.verticalHeader().setVisible(False)
        t.verticalHeader().setDefaultSectionSize(38)
        t.horizontalHeader().setMinimumHeight(38)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        return t

    def fill(self, t: QTableWidget, rows: list[dict], keys: list[str]) -> None:
        """Populate *t* with *rows*, formatting money columns automatically.

        The raw row dict is stored in ``Qt.UserRole`` on the first cell of
        every row so callers can retrieve it via ``item.data(Qt.UserRole)``.
        """
        t.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                v = row.get(key, "")
                item = QTableWidgetItem(
                    money(v) if key in ("total", "sell_price", "cost_price") else str(v)
                )
                if key == "status":
                    self.style_status_item(item, v)
                t.setItem(r, c, item)
            t.item(r, 0).setData(Qt.UserRole, row)

    @staticmethod
    def style_status_item(item: QTableWidgetItem, value, color: str | None = None) -> None:
        """Emphasize status text consistently and retain semantic colors."""
        text = str(value or "").strip().casefold()
        if color is None:
            if any(term in text for term in ("ngừng", "hủy", "đã khóa", "hết hàng", "không hoạt động")):
                color = Colors.DANGER
            elif any(term in text for term in ("chờ", "sắp hết", "hết lượt", "sắp bắt đầu")):
                color = Colors.WARNING
            elif any(term in text for term in ("đang", "đủ hàng", "còn hàng", "đã thanh toán", "hoạt động")):
                color = Colors.SUCCESS
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        if color:
            item.setForeground(QColor(color))

    def fill_product_table(
        self,
        t: QTableWidget,
        rows: list[dict],
        keys: list[str],
        image_controller,
    ) -> None:
        """Fill *t* with product rows, prepending a 48×48 thumbnail column."""
        t.setRowCount(len(rows))
        t.setIconSize(QSize(48, 48))
        for r, row in enumerate(rows):
            try:
                data = image_controller.image(row["id"])
            except Exception:
                data = b""
            picture = QTableWidgetItem()
            picture.setIcon(QIcon(product_image_pixmap(data, 48)))
            t.setItem(r, 0, picture)
            for c, key in enumerate(keys, 1):
                value = row.get(key, "")
                item = QTableWidgetItem(
                    money(value) if key in ("sell_price", "cost_price") else str(value)
                )
                t.setItem(r, c, item)
            t.item(r, 1).setData(Qt.UserRole, row)
            t.setRowHeight(r, 60)
