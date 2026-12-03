"""CustomerPage — quản lý khách hàng, profile panel, lịch sử mua."""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import money, notify_error
from ..components.crud_page import CrudPage
from ..components.stat_card import StatCard


class CustomerPage(CrudPage):
    """Customer list with client-side pagination and a detail profile panel."""

    def __init__(self, controller) -> None:
        super().__init__(
            controller,
            is_manager=True,       # everyone can add/edit customers
            search_placeholder="Tìm tên hoặc số điện thoại khách hàng",
            add_label="Thêm khách hàng",
        )
        self.heading("Quản lý khách hàng", "Thông tin khách hàng và lịch sử mua hàng")
        self.all_customers: list[dict] = []
        self.filtered: list[dict] = []
        self.page = 0
        self.page_size = 10
        self.history_data: list[dict] = []

        # Remove default CrudPage table — we rebuild the whole body below.
        self.layout.removeWidget(self.t)
        self.t.setParent(None)

        # ── Metric cards ──────────────────────────────────────────
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(10)
        _specs = [
            ("Tổng khách hàng",       "count",    "customers", "#E1F1FF"),
            ("Có phát sinh đơn",      "buyers",   "invoice",   "#DDF8E7"),
            ("Hóa đơn đã thanh toán", "invoices", "invoice",   "#DDF8E7"),
            ("Tổng chi tiêu",         "revenue",  "revenue",   "#DDF8E7"),
        ]
        self._kpi: dict[str, StatCard] = {}
        for label, key, icon, color in _specs:
            card = StatCard(label, icon, color, icon_size=22, badge_size=36,
                            object_name="customerMetric", value_object_name="customerMetricValue",
                            min_height=76)
            metrics_row.addWidget(card, 1)
            self._kpi[key] = card
        self.layout.addLayout(metrics_row)

        # ── Body: table + profile panel ───────────────────────────
        body = QHBoxLayout()
        body.setSpacing(12)

        # Left: list card
        list_card = QFrame()
        list_card.setObjectName("customerCard")
        list_layout = QVBoxLayout(list_card)
        list_layout.setContentsMargins(10, 10, 10, 8)
        list_layout.setSpacing(6)

        list_header = QHBoxLayout()
        list_title = QLabel("Danh sách khách hàng")
        list_title.setObjectName("dashboardSectionTitle")
        list_header.addWidget(list_title)
        list_header.addStretch()
        self.result_count = QLabel("")
        self.result_count.setObjectName("customerResultCount")
        list_header.addWidget(self.result_count)
        list_layout.addLayout(list_header)

        self.t = self.table(["Khách hàng", "Điện thoại", "Số hóa đơn", "Tổng chi tiêu", "Lần mua gần nhất"])
        self.t.setMinimumHeight(330)
        self.t.itemSelectionChanged.connect(self._load_selected)
        list_layout.addWidget(self.t, 1)

        # Pager
        pager = QHBoxLayout()
        pager.addStretch()
        self.prev_btn = QPushButton("‹")
        self.prev_btn.setProperty("variant", "secondary")
        self.prev_btn.setFixedWidth(38)
        self.prev_btn.clicked.connect(lambda: self._change_page(-1))
        pager.addWidget(self.prev_btn)
        self.page_label = QLabel("1")
        self.page_label.setObjectName("customerPageLabel")
        pager.addWidget(self.page_label)
        self.next_btn = QPushButton("›")
        self.next_btn.setProperty("variant", "secondary")
        self.next_btn.setFixedWidth(38)
        self.next_btn.clicked.connect(lambda: self._change_page(1))
        pager.addWidget(self.next_btn)
        pager.addStretch()
        list_layout.addLayout(pager)
        body.addWidget(list_card, 7)

        # Right: profile panel
        profile = QFrame()
        profile.setObjectName("customerProfile")
        profile.setMinimumWidth(280)
        profile.setMaximumWidth(370)
        pl = QVBoxLayout(profile)
        pl.setContentsMargins(15, 14, 15, 14)
        pl.setSpacing(8)

        ph = QLabel("Thông tin khách hàng")
        ph.setObjectName("dashboardSectionTitle")
        pl.addWidget(ph)

        person = QHBoxLayout()
        person.setSpacing(10)
        self.avatar = QLabel("?")
        self.avatar.setObjectName("customerAvatar")
        self.avatar.setFixedSize(58, 58)
        self.avatar.setAlignment(Qt.AlignCenter)
        person.addWidget(self.avatar, 0, Qt.AlignTop)
        pi = QVBoxLayout()
        self.profile_name = QLabel("Chọn một khách hàng")
        self.profile_name.setObjectName("customerName")
        self.profile_name.setWordWrap(True)
        pi.addWidget(self.profile_name)
        self.profile_phone = QLabel("Điện thoại: —")
        self.profile_phone.setObjectName("customerMeta")
        self.profile_phone.setWordWrap(True)
        pi.addWidget(self.profile_phone)
        self.profile_address = QLabel("Địa chỉ: —")
        self.profile_address.setObjectName("customerMeta")
        self.profile_address.setWordWrap(True)
        pi.addWidget(self.profile_address)
        person.addLayout(pi, 1)
        pl.addLayout(person)

        self.customer_tag = QLabel("Khách hàng")
        self.customer_tag.setObjectName("customerTag")
        self.customer_tag.setAlignment(Qt.AlignCenter)
        self.customer_tag.setMaximumWidth(130)
        pl.addWidget(self.customer_tag, 0, Qt.AlignLeft)

        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setObjectName("receiptDivider")
        pl.addWidget(div)

        st = QLabel("Tổng quan mua hàng")
        st.setObjectName("dashboardSectionTitle")
        pl.addWidget(st)
        self.profile_spend = QLabel("Tổng chi tiêu\n—")
        self.profile_spend.setObjectName("customerSummaryValue")
        pl.addWidget(self.profile_spend)
        self.profile_orders = QLabel("Số hóa đơn\n—")
        self.profile_orders.setObjectName("customerSummaryValue")
        pl.addWidget(self.profile_orders)

        div2 = QFrame()
        div2.setFrameShape(QFrame.HLine)
        div2.setObjectName("receiptDivider")
        pl.addWidget(div2)

        ht = QLabel("Lịch sử mua hàng gần đây")
        ht.setObjectName("dashboardSectionTitle")
        pl.addWidget(ht)
        self.history_list = QListWidget()
        self.history_list.setObjectName("customerHistoryList")
        self.history_list.setMaximumHeight(235)
        pl.addWidget(self.history_list)

        hist_btn = QPushButton("Xem toàn bộ lịch sử")
        hist_btn.setIcon(AppIcons.named("receipt"))
        hist_btn.setProperty("variant", "secondary")
        hist_btn.clicked.connect(self._show_history)
        pl.addWidget(hist_btn)

        body.addWidget(profile, 3)
        self.layout.addLayout(body, 1)

    # ------------------------------------------------------------------
    # CrudPage overrides
    # ------------------------------------------------------------------

    def get_headers(self) -> list[str]:
        return ["Khách hàng", "Điện thoại", "Số hóa đơn", "Tổng chi tiêu", "Lần mua gần nhất"]

    def _build_toolbar_extras(self, bar: QHBoxLayout) -> None:
        self.customer_filter = QComboBox()
        self.customer_filter.addItems(["Tất cả khách hàng", "Có đơn hàng", "Chưa mua hàng"])
        self.customer_filter.setMinimumWidth(155)
        self.customer_filter.currentIndexChanged.connect(self._apply_filter)
        bar.addWidget(self.customer_filter)

    def _build_manager_toolbar(self, bar: QHBoxLayout) -> None:
        edit_btn = QPushButton("Sửa thông tin")
        edit_btn.setIcon(AppIcons.named("edit"))
        edit_btn.setProperty("variant", "secondary")
        edit_btn.clicked.connect(self._edit)
        bar.addWidget(edit_btn)

    def on_search(self, query: str) -> None:
        self.refresh()

    def open_create_dialog(self) -> None:
        self._add()

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        self.run_async(self.controller.list, self._on_data, None, self.search.text())

    def _on_data(self, customers: list[dict]) -> None:
        self.all_customers = customers
        self._kpi["count"].set_value(f"{len(customers):,}")
        self._kpi["buyers"].set_value(f"{sum(1 for c in customers if c.get('invoice_count', 0) > 0):,}")
        self._kpi["invoices"].set_value(f"{sum(int(c.get('invoice_count', 0)) for c in customers):,}")
        self._kpi["revenue"].set_value(money(sum(float(c.get("total_spent", 0)) for c in customers)))
        self.page = 0
        self._apply_filter()

    def _apply_filter(self, *_) -> None:
        mode = self.customer_filter.currentText()
        customers = self.all_customers
        if mode == "Có đơn hàng":
            customers = [c for c in customers if c.get("invoice_count", 0) > 0]
        elif mode == "Chưa mua hàng":
            customers = [c for c in customers if c.get("invoice_count", 0) == 0]
        self.filtered = customers
        self.page = min(self.page, max(0, (len(customers) - 1) // self.page_size))
        self._render_page()

    def _render_page(self) -> None:
        start = self.page * self.page_size
        rows = self.filtered[start:start + self.page_size]
        self.t.setRowCount(len(rows))
        from PyQt5.QtWidgets import QTableWidgetItem
        from PyQt5.QtCore import Qt
        for i, c in enumerate(rows):
            vals = [c.get("name", ""), c.get("phone") or "—",
                    str(c.get("invoice_count", 0)), money(c.get("total_spent", 0)),
                    c.get("last_purchase", "")[:10] or "—"]
            for col, v in enumerate(vals):
                self.t.setItem(i, col, QTableWidgetItem(v))
            self.t.item(i, 0).setData(Qt.UserRole, c)
        pages = max(1, (len(self.filtered) + self.page_size - 1) // self.page_size)
        self.page_label.setText(f"{self.page + 1} / {pages}")
        self.prev_btn.setEnabled(self.page > 0)
        self.next_btn.setEnabled(self.page + 1 < pages)
        self.result_count.setText(
            f"Hiển thị {start + 1 if self.filtered else 0}–{min(start + self.page_size, len(self.filtered))} trên {len(self.filtered)} khách hàng"
        )
        if rows:
            self.t.selectRow(0)
        else:
            self._clear_profile()

    def _change_page(self, delta: int) -> None:
        pages = max(1, (len(self.filtered) + self.page_size - 1) // self.page_size)
        self.page = max(0, min(self.page + delta, pages - 1))
        self._render_page()

    def _load_selected(self) -> None:
        from PyQt5.QtCore import Qt
        row = self.t.currentRow()
        item = self.t.item(row, 0) if row >= 0 else None
        customer = item.data(Qt.UserRole) if item else None
        if not customer:
            return
        initials = "".join(w[0] for w in customer.get("name", "").split()[:2]).upper() or "KH"
        self.avatar.setText(initials)
        self.profile_name.setText(customer.get("name", "Khách hàng"))
        self.profile_phone.setText("Điện thoại: " + (customer.get("phone") or "Chưa cập nhật"))
        self.profile_address.setText("Địa chỉ: " + (customer.get("address") or "Chưa cập nhật"))
        self.profile_spend.setText("Tổng chi tiêu\n" + money(customer.get("total_spent", 0)))
        self.profile_orders.setText("Số hóa đơn\n" + str(customer.get("invoice_count", 0)))
        self.customer_tag.setText("Đã mua hàng" if customer.get("invoice_count", 0) else "Khách mới")
        tag_font = self.customer_tag.font()
        tag_font.setBold(True)
        self.customer_tag.setFont(tag_font)
        self.run_async(self.controller.history, self._on_history, None, customer["id"])

    def _on_history(self, data: dict) -> None:
        self.history_data = data.get("invoices", [])
        self.history_list.clear()
        for inv in self.history_data[:5]:
            day = inv.get("date", "")[:10]
            self.history_list.addItem(f"{inv['invoice_no']}   ·   {day}   ·   {money(inv['total'])}")
        if not self.history_data:
            self.history_list.addItem("Chưa có lịch sử mua hàng")

    def _clear_profile(self) -> None:
        self.history_data = []
        self.avatar.setText("?")
        self.profile_name.setText("Chọn một khách hàng")
        self.profile_phone.setText("Điện thoại: —")
        self.profile_address.setText("Địa chỉ: —")
        self.profile_spend.setText("Tổng chi tiêu\n—")
        self.profile_orders.setText("Số hóa đơn\n—")
        self.customer_tag.setText("Khách hàng")
        self.history_list.clear()

    def _show_history(self) -> None:
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QTableWidgetItem
        row = self.t.currentRow()
        item = self.t.item(row, 0) if row >= 0 else None
        customer = item.data(Qt.UserRole) if item else None
        if not customer:
            return
        d = QDialog(self)
        d.setWindowTitle("Lịch sử mua hàng · " + customer["name"])
        d.resize(620, 420)
        layout = QVBoxLayout(d)
        layout.addWidget(QLabel(f"{customer['name']} · {len(self.history_data)} hóa đơn đã thanh toán"))
        table = self.table(["Mã hóa đơn", "Ngày mua", "Tổng tiền"])
        table.setRowCount(len(self.history_data))
        for r, inv in enumerate(self.history_data):
            for c, v in enumerate([inv["invoice_no"], inv["date"][:16], money(inv["total"])]):
                table.setItem(r, c, QTableWidgetItem(v))
        layout.addWidget(table)
        close = QPushButton("Đóng")
        close.setProperty("variant", "secondary")
        close.clicked.connect(d.accept)
        layout.addWidget(close, 0, Qt.AlignRight)
        d.exec_()

    # ------------------------------------------------------------------
    # CRUD helpers
    # ------------------------------------------------------------------

    def _form_dialog(self, row: dict | None = None) -> dict | None:
        d = QDialog(self)
        f = QFormLayout(d)
        fields = []
        for label, key in [("Họ tên", "name"), ("Điện thoại", "phone"), ("Địa chỉ", "address")]:
            w = QLineEdit((row or {}).get(key, ""))
            f.addRow(label, w)
            fields.append(w)
        b = QPushButton("Lưu thay đổi")
        b.clicked.connect(d.accept)
        f.addRow(b)
        if d.exec_():
            return {"name": fields[0].text(), "phone": fields[1].text() or None, "address": fields[2].text() or None}
        return None

    def _add(self) -> None:
        obj = self._form_dialog()
        if obj:
            try:
                self.controller.create(obj)
                self.refresh()
            except Exception as e:
                notify_error(self, e)

    def _edit(self) -> None:
        from PyQt5.QtCore import Qt
        row = self.t.currentRow()
        if row < 0:
            return
        item = self.t.item(row, 0)
        c = item.data(Qt.UserRole) if item else None
        obj = self._form_dialog(c)
        if obj:
            try:
                self.controller.update(c["id"], obj)
                self.refresh()
            except Exception as e:
                notify_error(self, e)
