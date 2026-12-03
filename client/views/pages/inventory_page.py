"""InventoryPage — tồn kho, nhập hàng, donut chart, lịch sử kho."""
from __future__ import annotations

from datetime import datetime

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractSpinBox, QComboBox, QDialog, QDoubleSpinBox, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import BasePage, money
from ..components.chart_widget import ChartWidget
from ..components.stat_card import StatCard


class InventoryPage(BasePage):
    """Inventory management: product list, stock status donut, receive goods."""

    def __init__(self, controller, is_manager: bool = False) -> None:
        super().__init__(controller)
        self.is_manager = is_manager
        self.layout.setContentsMargins(18, 15, 18, 16)
        self.layout.setSpacing(9)
        self.all_products: list[dict] = []
        self.filtered_products: list[dict] = []

        heading_row = QHBoxLayout()
        title_block = QVBoxLayout()
        title_block.setSpacing(3)
        title = QLabel("Kho hàng")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Theo dõi tồn kho, cảnh báo và lịch sử nhập xuất")
        subtitle.setObjectName("pageSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        heading_row.addLayout(title_block, 1)
        if is_manager:
            receive_btn = QPushButton("Nhập hàng")
            receive_btn.setIcon(AppIcons.named("plus", color=Colors.WHITE))
            receive_btn.setProperty("variant", "success")
            receive_btn.clicked.connect(self._receive)
            heading_row.addWidget(receive_btn)
            history_btn = QPushButton("Lịch sử giao dịch")
            history_btn.setIcon(AppIcons.named("history"))
            history_btn.setProperty("variant", "secondary")
            history_btn.clicked.connect(self._show_history)
            heading_row.addWidget(history_btn)
        self.layout.addLayout(heading_row)

        # ── KPI cards ─────────────────────────────────────────────
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(9)
        _specs = [
            ("Tổng mã hàng",       "codes", "product",         "#E1F1FF"),
            ("Tổng sản phẩm tồn",  "units", "inventory_value", "#F0E4FF"),
            ("Sắp chạm ngưỡng",    "low",   "low_stock",        "#FFF0DE"),
            ("Giá trị tồn kho",    "value", "inventory_value",  "#F0E4FF"),
        ]
        self._kpi: dict[str, StatCard] = {}
        for label, key, icon, color in _specs:
            card = StatCard(label, icon, color, icon_size=22, badge_size=36,
                            object_name="inventoryMetric", value_object_name="inventoryMetricValue",
                            min_height=72)
            metrics_row.addWidget(card, 1)
            self._kpi[key] = card
        self.layout.addLayout(metrics_row)

        # ── Content: table + right panel ──────────────────────────
        content = QHBoxLayout()
        content.setSpacing(10)

        list_card = QFrame()
        list_card.setObjectName("inventoryCard")
        ll = QVBoxLayout(list_card)
        ll.setContentsMargins(9, 9, 9, 9)
        ll.setSpacing(6)
        table_toolbar = QHBoxLayout()
        lt = QLabel("Danh sách tồn kho")
        lt.setObjectName("dashboardSectionTitle")
        table_toolbar.addWidget(lt)
        table_toolbar.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm mã hoặc tên sản phẩm")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(AppIcons.named("search"), QLineEdit.LeadingPosition)
        self.search.setMaximumWidth(270)
        self.search.returnPressed.connect(self._apply_filter)
        table_toolbar.addWidget(self.search, 1)
        self.stock_filter = QComboBox()
        self.stock_filter.addItems(["Tất cả trạng thái", "Đủ hàng", "Sắp hết", "Hết hàng"])
        self.stock_filter.setMinimumWidth(138)
        self.stock_filter.currentIndexChanged.connect(self._apply_filter)
        table_toolbar.addWidget(self.stock_filter)
        find = QPushButton("Tìm kiếm")
        find.setIcon(AppIcons.named("search", color=Colors.WHITE))
        find.clicked.connect(self._apply_filter)
        table_toolbar.addWidget(find)
        ll.addLayout(table_toolbar)
        self.t = self.table(["Sản phẩm", "Mã SKU", "Tồn kho", "Ngưỡng cảnh báo", "Đơn vị", "Trạng thái"])
        self.t.setObjectName("inventoryTable")
        header = self.t.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column in (1, 2, 3, 4, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.t.setColumnWidth(1, 105)
        self.t.setColumnWidth(2, 78)
        self.t.setColumnWidth(3, 118)
        self.t.setColumnWidth(4, 72)
        self.t.setColumnWidth(5, 100)
        self.t.verticalHeader().setDefaultSectionSize(52)
        self.t.setMinimumHeight(270)
        self.t.itemDoubleClicked.connect(self._on_product_double_clicked)
        ll.addWidget(self.t, 1)
        content.addWidget(list_card, 7)

        right = QFrame()
        right.setObjectName("inventoryCard")
        right.setMinimumWidth(290)
        right.setMaximumWidth(390)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(12, 10, 12, 12)
        rl.setSpacing(6)

        st = QLabel("Tình trạng kho")
        st.setObjectName("dashboardSectionTitle")
        st.setAlignment(Qt.AlignCenter)
        rl.addWidget(st)
        self._status_chart = ChartWidget("", figsize=(3.4, 1.45), min_canvas_height=120,
                                         object_name="inventoryCard")
        # Remove the title label from ChartWidget (we already have one above)
        self._status_chart._title_label.hide()
        self._status_chart.canvas.setMinimumHeight(185)
        self._status_chart.canvas.setMaximumHeight(225)
        rl.addWidget(self._status_chart.canvas)
        right.setMaximumHeight(270)

        content.addWidget(right, 3)
        self.layout.addLayout(content, 3)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        self.run_async(self._fetch, self._on_data)

    def _fetch(self) -> dict:
        return self.controller.catalog()

    def _on_data(self, data: dict) -> None:
        self.all_products = data["products"]
        active = [p for p in self.all_products if p.get("active", True)]
        low = [p for p in active if 0 < p.get("stock_qty", 0) <= p.get("low_stock_threshold", 5)]
        self._kpi["codes"].set_value(f"{len(active):,}")
        self._kpi["units"].set_value(f"{sum(int(p.get('stock_qty', 0)) for p in active):,}")
        self._kpi["low"].set_value(f"{len(low):02d}")
        self._kpi["value"].set_value(money(sum(float(p.get("cost_price", 0)) * int(p.get("stock_qty", 0)) for p in active)))
        self._draw_status(active)
        self._apply_filter()

    def _apply_filter(self, *_) -> None:
        query = self.search.text().strip().casefold()
        mode = self.stock_filter.currentText()
        products = []
        for p in self.all_products:
            if not p.get("active", True):
                continue
            if query and query not in (p.get("name", "") + " " + p.get("sku", "")).casefold():
                continue
            qty = int(p.get("stock_qty", 0))
            thr = int(p.get("low_stock_threshold", 5))
            if mode == "Đủ hàng" and qty <= thr:
                continue
            if mode == "Sắp hết" and not (0 < qty <= thr):
                continue
            if mode == "Hết hàng" and qty > 0:
                continue
            status = "Hết hàng" if qty <= 0 else "Sắp hết" if qty <= thr else "Đủ hàng"
            products.append({**p, "status": status})
        self.filtered_products = products
        self.t.setRowCount(len(products))
        for row, product in enumerate(products):
            for column, key in enumerate(
                ("name", "sku", "stock_qty", "low_stock_threshold", "unit", "status")
            ):
                self.t.setItem(row, column, QTableWidgetItem(str(product.get(key, ""))))
            self.t.item(row, 0).setData(Qt.UserRole, product)
            self.t.setRowHeight(row, 60)
        for i, p in enumerate(products):
            item = self.t.item(i, 5)
            if item:
                color = (
                    Colors.DANGER if p["status"] == "Hết hàng"
                    else Colors.WARNING if p["status"] == "Sắp hết"
                    else Colors.SUCCESS
                )
                self.style_status_item(item, p["status"], color)
        if products:
            self.t.selectRow(0)

    def _draw_status(self, products: list[dict]) -> None:
        ax = self._status_chart.fresh_axes()
        ax.set_facecolor("white")
        out = sum(1 for p in products if p.get("stock_qty", 0) <= 0)
        low = sum(1 for p in products if 0 < p.get("stock_qty", 0) <= p.get("low_stock_threshold", 5))
        good = max(0, len(products) - out - low)
        values = [good, low, out]
        if sum(values):
            _, _, autotexts = ax.pie(
                values, colors=[Colors.CHART_BLUE, Colors.WARNING, Colors.DANGER],
                startangle=90, counterclock=False,
                center=(-0.55, 0), radius=0.72,
                autopct=lambda pct: f"{pct:.0f}%" if pct >= 8 else "",
                pctdistance=0.76,
                wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": 7, "color": "white"},
            )
            for text in autotexts:
                text.set_fontweight("bold")
            ax.text(-0.55, 0.06, str(len(products)), ha="center", va="center",
                    fontsize=14, fontweight="bold", color=Colors.TEXT_PRIMARY)
            ax.text(-0.55, -0.17, "mã hàng", ha="center", va="center",
                    fontsize=7, color=Colors.TEXT_SECONDARY)
            ax.set_aspect("equal")
            for i, (label, count, color) in enumerate([
                ("Đủ hàng", good, Colors.CHART_BLUE),
                ("Sắp hết", low, Colors.WARNING),
                ("Hết hàng", out, Colors.DANGER),
            ]):
                y = 0.76 - i * 0.25
                ax.scatter([0.61], [y], s=24, color=color,
                           transform=ax.transAxes, clip_on=False)
                ax.text(0.68, y, f"{label}: {count}",
                        transform=ax.transAxes, va="center", fontsize=8, color=Colors.TEXT_SECONDARY)
            ax.set_xlim(-1.35, 1.2)
            ax.set_ylim(-1.0, 1.0)
        else:
            ax.text(0.5, 0.5, "Chưa có sản phẩm", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED)
            ax.set_axis_off()
        self._status_chart.canvas.draw_idle()

    def _on_product_double_clicked(self, item: QTableWidgetItem) -> None:
        if not self.is_manager:
            return
        row_item = self.t.item(item.row(), 0)
        if row_item and row_item.data(Qt.UserRole):
            self.t.selectRow(item.row())
            self._receive()

    def _receive(self) -> None:
        row = self.t.currentRow()
        item = self.t.item(row, 0) if row >= 0 else None
        p = item.data(Qt.UserRole) if item else None
        if not p:
            QMessageBox.information(self, "Chọn sản phẩm", "Hãy chọn sản phẩm cần nhập kho trong bảng.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Lập phiếu nhập kho")
        dialog.setMinimumWidth(440)
        form = QVBoxLayout(dialog)
        form.setContentsMargins(22, 20, 22, 20)
        form.setSpacing(11)

        title = QLabel("Nhập hàng vào kho")
        title.setObjectName("pageTitle")
        form.addWidget(title)
        subtitle = QLabel(f"{p['name']}  ·  SKU {p['sku']}  ·  Tồn hiện tại: {p['stock_qty']} {p.get('unit', '')}")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        form.addWidget(subtitle)

        qty = QSpinBox()
        qty.setRange(1, 1_000_000)
        qty.setValue(1)
        qty.setGroupSeparatorShown(True)
        qty.setButtonSymbols(QAbstractSpinBox.NoButtons)
        form.addWidget(self._field_label("Số lượng nhập", qty))

        unit_cost = QDoubleSpinBox()
        unit_cost.setRange(0, 999_999_999)
        unit_cost.setDecimals(0)
        unit_cost.setSingleStep(1000)
        unit_cost.setGroupSeparatorShown(True)
        unit_cost.setButtonSymbols(QAbstractSpinBox.NoButtons)
        unit_cost.setValue(float(p.get("cost_price", 0)))
        form.addWidget(self._field_label("Giá vốn mỗi đơn vị (₫)", unit_cost))

        note = QLineEdit("Nhập hàng")
        note.setMaxLength(240)
        note.setPlaceholderText("Ví dụ: Nhập từ nhà cung cấp...")
        form.addWidget(self._field_label("Ghi chú", note))

        estimate = QLabel()
        estimate.setObjectName("inventoryReceiveEstimate")
        form.addWidget(estimate)

        def update_estimate(*_args) -> None:
            estimate.setText(f"Giá trị nhập dự kiến: {money(qty.value() * unit_cost.value())}")

        qty.valueChanged.connect(update_estimate)
        unit_cost.valueChanged.connect(update_estimate)
        update_estimate()

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Hủy")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(dialog.reject)
        buttons.addWidget(cancel)
        submit = QPushButton("Xác nhận nhập kho")
        submit.setIcon(AppIcons.named("check", color=Colors.WHITE))
        submit.clicked.connect(dialog.accept)
        buttons.addWidget(submit)
        form.addLayout(buttons)

        if dialog.exec_() == QDialog.Accepted:
            self.run_async(
                self.controller.receive,
                self._on_received,
                None,
                p["id"], qty.value(), unit_cost.value(), note.text().strip(),
            )

    @staticmethod
    def _field_label(caption: str, field) -> QFrame:
        container = QFrame()
        container.setObjectName("inventoryFormField")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        label = QLabel(caption)
        label.setObjectName("productFormLabel")
        layout.addWidget(label)
        layout.addWidget(field)
        return container

    def _on_received(self, result: dict) -> None:
        QMessageBox.information(self, "Đã nhập kho", f"Tồn kho mới: {result.get('stock_qty', '—')}")
        self.refresh()

    def _show_history(self) -> None:
        self.run_async(self.controller.history, self._open_history)

    def _open_history(self, rows: list[dict]) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Lịch sử giao dịch kho")
        dialog.resize(980, 560)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(10)
        heading = QLabel("Lịch sử giao dịch kho")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)
        hint = QLabel("Theo dõi các lần nhập kho, xuất bán và hoàn kho.")
        hint.setObjectName("pageSubtitle")
        layout.addWidget(hint)
        table = self.table(["Thời gian", "Mã hàng", "Sản phẩm", "Loại giao dịch", "Thay đổi", "Ghi chú"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        self._fill_history(table, rows)
        layout.addWidget(table, 1)
        close = QPushButton("Đóng")
        close.setProperty("variant", "secondary")
        close.clicked.connect(dialog.close)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(close)
        layout.addLayout(buttons)
        self._history_dialog = dialog
        dialog.show()

    def _fill_history(self, table: QTableWidget, rows: list[dict]) -> None:
        types = {
            "RECEIVE": "Nhập hàng",
            "PENDING_SALE": "Giữ hàng chờ thanh toán",
            "SALE": "Xuất bán",
            "CANCEL_PENDING": "Hủy giao dịch chờ",
            "SALE_VOID": "Hoàn kho",
        }
        prepared = []
        for source in rows:
            row = dict(source)
            stamp = row.get("date", "")
            try:
                row["date_label"] = datetime.fromisoformat(stamp).strftime("%d/%m/%Y %H:%M")
            except (TypeError, ValueError):
                row["date_label"] = stamp
            row["type_label"] = types.get(row.get("type"), row.get("type", ""))
            change = int(row.get("change", 0))
            row["change_label"] = f"+{change}" if change > 0 else str(change)
            prepared.append(row)
        self.fill(table, prepared, ["date_label", "sku", "product", "type_label", "change_label", "note"])
        for index, row in enumerate(prepared):
            type_item = table.item(index, 3)
            if type_item:
                self.style_status_item(type_item, row["type_label"])
            item = table.item(index, 4)
            if item:
                item.setForeground(QColor(Colors.SUCCESS if row.get("change", 0) > 0 else Colors.DANGER))
