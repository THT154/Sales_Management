"""CrudPage — lớp cha cho các trang quản lý danh sách (Product, Customer...).

Cung cấp sẵn:
- Thanh tìm kiếm chuẩn (QLineEdit + nút Tìm kiếm)
- Nút Thêm mới hiển thị có điều kiện theo phân quyền
- QTableWidget dữ liệu chính
- Phương thức template (abstract) buộc subclass implement:
    get_headers()         → list[str]
    on_search()           → gọi refresh với query hiện tại
    open_create_dialog()  → hiển thị dialog tạo mới
"""
from __future__ import annotations

from abc import abstractmethod

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QPushButton

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from .base_page import BasePage, notify_error


class CrudPage(BasePage):
    """Abstract base for list-management pages.

    Subclasses must implement ``get_headers``, ``on_search``, and
    ``open_create_dialog``.  They receive a pre-built toolbar with a
    search field and an optional "Add" button, plus the main table widget
    ``self.t``.

    Parameters
    ----------
    controller:
        Feature controller for this page.
    is_manager:
        When True the "Add" button is shown.
    search_placeholder:
        Placeholder text for the search input.
    add_label:
        Text label on the add button (default "Thêm mới").
    """

    def __init__(
        self,
        controller,
        is_manager: bool = False,
        search_placeholder: str = "Tìm kiếm...",
        add_label: str = "Thêm mới",
    ) -> None:
        super().__init__(controller)
        self.is_manager = is_manager
        self.layout.setContentsMargins(18, 16, 18, 18)
        self.layout.setSpacing(10)

        # ── Toolbar ───────────────────────────────────────────────
        self._bar = QHBoxLayout()
        self._bar.setSpacing(8)

        self.search = QLineEdit()
        self.search.setPlaceholderText(search_placeholder)
        self.search.setClearButtonEnabled(True)
        self.search.addAction(AppIcons.named("search"), QLineEdit.LeadingPosition)
        self.search.returnPressed.connect(self._trigger_search)
        self._bar.addWidget(self.search, 1)

        self._build_toolbar_extras(self._bar)

        find_btn = QPushButton("Tìm kiếm")
        find_btn.setIcon(AppIcons.named("search", color=Colors.WHITE))
        find_btn.clicked.connect(self._trigger_search)
        self._bar.addWidget(find_btn)

        if is_manager:
            add_btn = QPushButton(add_label)
            add_btn.setIcon(AppIcons.named("plus", color=Colors.WHITE))
            add_btn.clicked.connect(self._on_add_clicked)
            self._bar.addWidget(add_btn)
            self._build_manager_toolbar(self._bar)

        self.layout.addLayout(self._bar)

        # ── Main table ────────────────────────────────────────────
        self.t = self.table(self.get_headers())
        self.layout.addWidget(self.t, 1)

    # ------------------------------------------------------------------
    # Template methods — subclasses must override
    # ------------------------------------------------------------------

    @abstractmethod
    def get_headers(self) -> list[str]:
        """Return column header labels for the main table."""

    @abstractmethod
    def on_search(self, query: str) -> None:
        """Called when the user triggers a search.

        Typically calls ``self.run_async(self.controller.list, ...)``.
        """

    @abstractmethod
    def open_create_dialog(self) -> None:
        """Open the create-new dialog and call ``self.refresh()`` on success."""

    # ------------------------------------------------------------------
    # Extension hooks — subclasses may override to add extra toolbar widgets
    # ------------------------------------------------------------------

    def _build_toolbar_extras(self, bar: QHBoxLayout) -> None:
        """Hook: add filter combos or other widgets between search and find btn."""

    def _build_manager_toolbar(self, bar: QHBoxLayout) -> None:
        """Hook: add manager-only buttons (Edit, Delete…) after the Add button."""

    # ------------------------------------------------------------------
    # Internal slots
    # ------------------------------------------------------------------

    def _trigger_search(self) -> None:
        self.on_search(self.search.text().strip())

    def _on_add_clicked(self) -> None:
        self.open_create_dialog()

    # ------------------------------------------------------------------
    # Convenience: selected row data
    # ------------------------------------------------------------------

    def selected_row(self) -> dict | None:
        """Return the UserRole dict attached to the currently selected row."""
        from PyQt5.QtCore import Qt
        row = self.t.currentRow()
        if row < 0:
            return None
        item = self.t.item(row, 0)
        return item.data(Qt.UserRole) if item else None
