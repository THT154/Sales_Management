"""Product catalog page: search, stock overview, CRUD and image management."""
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QIcon
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QInputDialog,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTableWidgetItem,
    QTableWidget,
    QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons, product_image_pixmap
from ..components.base_page import BasePage, money, notify_error
from ..components.chart_widget import ChartWidget
from ..components.stat_card import StatCard


class ProductPage(BasePage):
    """Manage products while keeping every API operation off the UI thread."""

    def __init__(self, controller, is_manager: bool = False) -> None:
        super().__init__(controller)
        self.is_manager = is_manager
        self.all_products: list[dict] = []
        self._statistics_products: list[dict] = []
        self.categories: list[dict] = []
        self._images: dict[int, bytes] = {}

        # Page title and manager actions share the top row as in the approved
        # product screen design.
        heading_row = QHBoxLayout()
        heading_row.setSpacing(12)
        title_block = QVBoxLayout()
        title_block.setSpacing(3)
        title = QLabel("Quản lý sản phẩm")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Danh mục sản phẩm, giá bán và tình trạng tồn kho")
        subtitle.setObjectName("pageSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        heading_row.addLayout(title_block, 1)
        self._build_manager_actions(heading_row)
        self.layout.addLayout(heading_row)

        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(10)
        specs = [
            ("Tổng sản phẩm", "count", "product", "#E1F1FF"),
            ("Đang kinh doanh", "active", "active", "#DDF8E7"),
            ("Sắp hết hàng", "low", "low_stock", "#FFF0DE"),
            ("Giá trị tồn kho", "value", "inventory_value", "#F0E4FF"),
        ]
        self._kpi: dict[str, StatCard] = {}
        for caption, key, icon, color in specs:
            card = StatCard(
                caption,
                icon,
                color,
                icon_size=24,
                badge_size=40,
                object_name="productMetric",
                value_object_name="productMetricValue",
                min_height=78,
            )
            metrics_row.addWidget(card, 1)
            self._kpi[key] = card
        self.layout.addLayout(metrics_row)

        charts = QHBoxLayout()
        charts.setSpacing(10)
        self._stock_chart = ChartWidget(
            "Sản phẩm có tồn kho cao",
            figsize=(4.6, 1.8),
            min_canvas_height=150,
            object_name="productChartCard",
        )
        self._status_chart = ChartWidget(
            "Tình trạng tồn kho",
            figsize=(4.0, 1.8),
            min_canvas_height=150,
            object_name="productChartCard",
        )
        charts.addWidget(self._stock_chart, 6)
        charts.addWidget(self._status_chart, 4)
        self.layout.addLayout(charts, 2)

        table_card = QFrame()
        table_card.setObjectName("productTableCard")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(8, 8, 8, 8)
        table_layout.setSpacing(8)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm theo mã sản phẩm hoặc tên...")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(AppIcons.named("search"), QLineEdit.LeadingPosition)
        self.search.returnPressed.connect(self.refresh)
        filter_row.addWidget(self.search, 1)

        self.stock_filter = QComboBox()
        self.stock_filter.addItems([
            "Tất cả trạng thái",
            "Đang kinh doanh",
            "Đã ngừng kinh doanh",
            "Còn hàng",
            "Sắp hết hàng",
            "Hết hàng",
        ])
        self.stock_filter.setMinimumWidth(165)
        self.stock_filter.currentIndexChanged.connect(self._apply_filters)
        filter_row.addWidget(self.stock_filter)

        find_btn = QPushButton("Tìm kiếm")
        find_btn.setIcon(AppIcons.named("search", color=Colors.WHITE))
        find_btn.clicked.connect(self.refresh)
        filter_row.addWidget(find_btn)
        table_layout.addLayout(filter_row)

        self.t = self.table(
            ["Ảnh", "Mã sản phẩm", "Tên sản phẩm", "Giá vốn", "Giá bán", "Tồn kho", "ĐVT", "Trạng thái"]
        )
        self.t.setObjectName("productTable")
        self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.t.setFocusPolicy(Qt.StrongFocus)
        self.t.setIconSize(self._table_icon_size())
        self.t.setWordWrap(False)
        self.t.setSortingEnabled(False)
        self.t.itemSelectionChanged.connect(self._sync_action_state)
        self.t.currentCellChanged.connect(self._on_current_cell_changed)
        self.t.itemClicked.connect(self._on_item_clicked)
        self.t.itemDoubleClicked.connect(self._on_product_double_clicked)

        header = self.t.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for column in (1, 3, 4, 5, 6, 7):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        for column, width in {0: 62, 1: 115, 3: 105, 4: 105, 5: 78, 6: 65, 7: 112}.items():
            self.t.setColumnWidth(column, width)
        self.t.verticalHeader().setDefaultSectionSize(56)
        self.t.setMinimumHeight(200)
        table_layout.addWidget(self.t)
        self.layout.addWidget(table_card, 4)
        self._sync_action_state()

    @staticmethod
    def _table_icon_size():
        from PyQt5.QtCore import QSize
        return QSize(44, 44)

    def selected_row(self) -> dict | None:
        if not hasattr(self, "t"):
            return None
        selected = self.t.selectionModel().selectedRows()
        row = selected[0].row() if selected else -1
        item = self.t.item(row, 0) if row >= 0 else None
        return item.data(Qt.UserRole) if item else None

    def _on_current_cell_changed(self, row: int, _column: int, _previous_row: int, _previous_column: int) -> None:
        if row >= 0:
            self.t.selectRow(row)
            self._sync_action_state()

    def _on_item_clicked(self, item: QTableWidgetItem) -> None:
        self.t.selectRow(item.row())
        self._sync_action_state()

    def _on_product_double_clicked(self, item: QTableWidgetItem) -> None:
        self.t.selectRow(item.row())
        self._sync_action_state()
        if self.is_manager:
            self._edit()

    def _build_manager_actions(self, row: QHBoxLayout) -> None:
        if not self.is_manager:
            return
        add_btn = QPushButton("Thêm sản phẩm")
        add_btn.setIcon(AppIcons.named("plus", color=Colors.WHITE))
        add_btn.clicked.connect(self._add)
        row.addWidget(add_btn)

        categories_btn = QPushButton("Danh mục")
        categories_btn.setIcon(AppIcons.named("filter"))
        categories_btn.setProperty("variant", "secondary")
        categories_btn.clicked.connect(self._manage_categories)
        row.addWidget(categories_btn)

        self.edit_btn = QPushButton("Sửa sản phẩm")
        self.edit_btn.setIcon(AppIcons.named("edit"))
        self.edit_btn.setProperty("variant", "secondary")
        self.edit_btn.clicked.connect(self._edit)
        row.addWidget(self.edit_btn)

        self.toggle_btn = QPushButton("Ngừng kinh doanh")
        self.toggle_btn.setProperty("variant", "danger")
        self.toggle_btn.clicked.connect(self._toggle_active)
        row.addWidget(self.toggle_btn)

        self.edit_btn.setEnabled(False)
        self.toggle_btn.setEnabled(False)

    # ------------------------------------------------------------------
    # Data loading and selection
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        self.run_async(
            self.controller.list_with_images,
            self._on_data,
            None,
            self.search.text().strip(),
            not self.is_manager,
        )

    def _on_data(self, result: dict) -> None:
        selected = self.selected_row()
        selected_id = selected.get("id") if selected else None
        self.all_products = result.get("products", [])
        self._statistics_products = result.get("all_products", self.all_products)
        self.categories = result.get("categories", [])
        self._images = result.get("images", {})

        active = [product for product in self._statistics_products if product.get("active")]
        low = [
            product for product in active
            if 0 < int(product.get("stock_qty", 0)) <= int(product.get("low_stock_threshold", 5))
        ]
        self._kpi["count"].set_value(f"{len(self._statistics_products):,}")
        self._kpi["active"].set_value(f"{len(active):,}")
        self._kpi["low"].set_value(f"{len(low):,}")
        inventory_value = sum(
            float(product.get("cost_price", 0)) * int(product.get("stock_qty", 0))
            for product in active
        )
        self._kpi["value"].set_value(money(inventory_value))
        self._draw_stock_chart(active)
        self._draw_status_chart(active)
        self._apply_filters(selected_id=selected_id)

    def _apply_filters(self, *_args, selected_id: int | None = None) -> None:
        mode = self.stock_filter.currentText()
        products = self.all_products
        if mode == "Đang kinh doanh":
            products = [product for product in products if product.get("active")]
        elif mode == "Đã ngừng kinh doanh":
            products = [product for product in products if not product.get("active")]
        elif mode == "Còn hàng":
            products = [
                product for product in products
                if product.get("active")
                and int(product.get("stock_qty", 0)) > int(product.get("low_stock_threshold", 5))
            ]
        elif mode == "Sắp hết hàng":
            products = [
                product for product in products
                if product.get("active")
                and 0 < int(product.get("stock_qty", 0)) <= int(product.get("low_stock_threshold", 5))
            ]
        elif mode == "Hết hàng":
            products = [product for product in products if int(product.get("stock_qty", 0)) <= 0]

        rows = [
            {**product, "status": "Đang bán" if product.get("active") else "Ngừng bán"}
            for product in products
        ]
        self._fill_products(rows, selected_id)

    def _fill_products(self, rows: list[dict], selected_id: int | None) -> None:
        self.t.setRowCount(len(rows))
        self.t.setIconSize(self._table_icon_size())
        selected_row = None
        for row_index, product in enumerate(rows):
            image_item = QTableWidgetItem()
            image_item.setFlags(image_item.flags() & ~Qt.ItemIsEditable)
            image_item.setTextAlignment(Qt.AlignCenter)
            image_item.setIcon(QIcon(product_image_pixmap(self._images.get(product["id"], b""), 44)))
            # Keep the row object on the first (image) cell so clicks anywhere
            # on the row resolve to the selected product.
            image_item.setData(Qt.UserRole, product)
            self.t.setItem(row_index, 0, image_item)

            values = [
                product.get("sku", ""),
                product.get("name", ""),
                money(product.get("cost_price", 0)),
                money(product.get("sell_price", 0)),
                str(product.get("stock_qty", 0)),
                product.get("unit", ""),
                product["status"],
            ]
            for column, value in enumerate(values, start=1):
                item = QTableWidgetItem(str(value))
                if column in (3, 4, 5):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if not product.get("active"):
                    item.setForeground(QColor(Colors.DANGER))
                if column == 7:
                    self.style_status_item(
                        item, value,
                        Colors.SUCCESS if product.get("active") else Colors.DANGER,
                    )
                self.t.setItem(row_index, column, item)
            self.t.setRowHeight(row_index, 56)
            if product.get("id") == selected_id:
                selected_row = row_index

        if rows:
            row_to_select = selected_row if selected_row is not None else 0
            self.t.setCurrentCell(row_to_select, 0)
            self.t.selectRow(row_to_select)
        else:
            self.t.clearSelection()
            self._sync_action_state()

    def _sync_action_state(self) -> None:
        if not self.is_manager or not hasattr(self, "toggle_btn"):
            return
        product = self.selected_row()
        has_selection = product is not None
        self.edit_btn.setEnabled(has_selection)
        self.toggle_btn.setEnabled(has_selection)
        active = bool(product.get("active", True)) if product else True
        self.toggle_btn.setText("Ngừng kinh doanh" if active else "Mở bán lại")
        self.toggle_btn.setIcon(
            AppIcons.named("archive", color=Colors.WHITE)
            if active else AppIcons.named("check", color=Colors.WHITE)
        )
        self.toggle_btn.setProperty("variant", "danger" if active else "success")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)

    # ------------------------------------------------------------------
    # Charts
    # ------------------------------------------------------------------

    def _draw_stock_chart(self, products: list[dict]) -> None:
        ax = self._stock_chart.fresh_axes()
        top = sorted(products, key=lambda product: int(product.get("stock_qty", 0)), reverse=True)[:5]
        if top:
            names = [product.get("name", "")[:22] for product in reversed(top)]
            values = [int(product.get("stock_qty", 0)) for product in reversed(top)]
            bars = ax.barh(names, values, color=Colors.CHART_BLUE, height=0.58)
            ax.bar_label(bars, padding=4, fontsize=8, color=Colors.TEXT_SECONDARY)
            ax.set_xlim(0, max(values) * 1.2 if values and max(values) > 0 else 1)
            ax.tick_params(axis="y", labelsize=8, colors=Colors.TEXT_PRIMARY, length=0)
            ax.tick_params(axis="x", labelsize=7, colors=Colors.TEXT_MUTED, length=0)
            ax.grid(axis="x", color=Colors.GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            for spine in ("top", "right", "left"):
                ax.spines[spine].set_visible(False)
            ax.spines["bottom"].set_color(Colors.BORDER)
        else:
            ax.text(0.5, 0.5, "Chưa có sản phẩm", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED)
            ax.set_axis_off()
        self._stock_chart.canvas.draw_idle()

    def _draw_status_chart(self, products: list[dict]) -> None:
        ax = self._status_chart.fresh_axes()
        ax.set_facecolor("white")
        out = sum(int(product.get("stock_qty", 0)) <= 0 for product in products)
        low = sum(
            0 < int(product.get("stock_qty", 0)) <= int(product.get("low_stock_threshold", 5))
            for product in products
        )
        good = max(0, len(products) - out - low)
        values = [good, low, out]
        if sum(values):
            _, _, labels = ax.pie(
                values,
                labels=["Còn hàng", "Sắp hết", "Hết hàng"],
                colors=[Colors.CHART_BLUE, Colors.WARNING, Colors.DANGER],
                startangle=90,
                counterclock=False,
                autopct=lambda pct: f"{pct:.0f}%" if pct >= 8 else "",
                pctdistance=0.72,
                wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": 8, "color": Colors.TEXT_SECONDARY},
            )
            for label in labels:
                label.set_color("white")
                label.set_fontweight("bold")
            ax.set_aspect("equal")
        else:
            ax.text(0.5, 0.5, "Chưa có sản phẩm", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED)
            ax.set_axis_off()
        self._status_chart.canvas.draw_idle()

    # ------------------------------------------------------------------
    # Product forms and manager actions
    # ------------------------------------------------------------------

    def _manage_categories(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Quản lý danh mục sản phẩm")
        dialog.resize(520, 430)
        layout = QVBoxLayout(dialog)
        title = QLabel("Danh mục sản phẩm")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels(["Tên danh mục", "Mã"])
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.verticalHeader().setVisible(False)
        layout.addWidget(table, 1)

        def fill_categories(selected_id: int | None = None) -> None:
            table.setRowCount(len(self.categories))
            selected_row = -1
            for row, category in enumerate(self.categories):
                name_item = QTableWidgetItem(category["name"])
                name_item.setData(Qt.UserRole, category["id"])
                table.setItem(row, 0, name_item)
                table.setItem(row, 1, QTableWidgetItem(str(category["id"])))
                if category["id"] == selected_id:
                    selected_row = row
            if selected_row >= 0:
                table.selectRow(selected_row)
            sync_buttons()

        buttons = QHBoxLayout()
        add_button = QPushButton("Thêm")
        edit_button = QPushButton("Sửa")
        edit_button.setProperty("variant", "secondary")
        close_button = QPushButton("Đóng")
        close_button.setProperty("variant", "secondary")
        buttons.addWidget(add_button)
        buttons.addWidget(edit_button)
        buttons.addStretch()
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        def selected_category() -> dict | None:
            row = table.currentRow()
            item = table.item(row, 0) if row >= 0 else None
            category_id = item.data(Qt.UserRole) if item else None
            return next((c for c in self.categories if c["id"] == category_id), None)

        def sync_buttons() -> None:
            has_selection = selected_category() is not None
            edit_button.setEnabled(has_selection)

        def add_category() -> None:
            name, accepted = QInputDialog.getText(dialog, "Thêm danh mục", "Tên danh mục:")
            if accepted and len(name.strip()) >= 2:
                self.run_async(
                    self.controller.create_category,
                    lambda result: (self.categories.append(result), fill_categories(result["id"])),
                    None, name.strip(),
                )
            elif accepted:
                QMessageBox.warning(dialog, "Tên chưa hợp lệ", "Tên danh mục cần ít nhất 2 ký tự.")

        def edit_category() -> None:
            category = selected_category()
            if not category:
                return
            name, accepted = QInputDialog.getText(
                dialog, "Sửa danh mục", "Tên danh mục:", text=category["name"]
            )
            if accepted and len(name.strip()) >= 2:
                self.run_async(
                    self.controller.update_category,
                    lambda result: self._replace_category(result, fill_categories),
                    None, category["id"], name.strip(),
                )
            elif accepted:
                QMessageBox.warning(dialog, "Tên chưa hợp lệ", "Tên danh mục cần ít nhất 2 ký tự.")

        add_button.clicked.connect(add_category)
        edit_button.clicked.connect(edit_category)
        close_button.clicked.connect(dialog.accept)
        table.itemSelectionChanged.connect(sync_buttons)
        fill_categories()
        self._category_dialog = dialog
        dialog.exec_()

    def _replace_category(self, updated: dict, refill) -> None:
        for index, category in enumerate(self.categories):
            if category["id"] == updated["id"]:
                self.categories[index] = updated
                break
        refill(updated["id"])

    def _form_dialog(self, product: dict | None = None) -> tuple[dict, str] | None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Sửa sản phẩm" if product else "Thêm sản phẩm")
        dialog.setMinimumSize(760, 570)
        dialog.resize(850, 650)
        outer = QVBoxLayout(dialog)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(14)
        columns = QHBoxLayout()
        columns.setSpacing(16)
        left_panel, right_panel = QFrame(), QFrame()
        left_panel.setObjectName("productFormPanel")
        right_panel.setObjectName("productFormPanel")
        left, right = QVBoxLayout(left_panel), QVBoxLayout(right_panel)
        left.setContentsMargins(16, 16, 16, 16)
        right.setContentsMargins(18, 16, 18, 16)
        left.setSpacing(11)
        right.setSpacing(13)
        columns.addWidget(left_panel, 11)
        columns.addWidget(right_panel, 9)
        outer.addLayout(columns, 1)

        image_preview = QLabel()
        image_preview.setObjectName("productFormImagePreview")
        image_preview.setAlignment(Qt.AlignCenter)
        image_preview.setMinimumHeight(175)
        image_preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        current_image = self._images.get(product["id"], b"") if product else b""
        image_preview.setPixmap(product_image_pixmap(current_image, 190))
        image_preview.setText("Thêm ảnh sản phẩm" if not current_image else "")
        left.addWidget(image_preview, 1)

        image_path = {"value": ""}
        image_info = QLabel("Ảnh mặc định sẽ được dùng nếu chưa chọn ảnh")
        image_info.setObjectName("productFormHint")
        choose_image = QPushButton("Chọn ảnh từ máy")
        choose_image.setProperty("variant", "secondary")

        def select_image() -> None:
            path, _ = QFileDialog.getOpenFileName(
                dialog, "Chọn ảnh sản phẩm", "", "Ảnh (*.png *.jpg *.jpeg *.webp *.bmp)"
            )
            if not path:
                return
            image_preview.setPixmap(product_image_pixmap(Path(path).read_bytes(), 190))
            image_preview.setText("")
            image_path["value"] = path
            image_info.setText(Path(path).name)

        choose_image.clicked.connect(select_image)
        left.addWidget(choose_image)
        left.addWidget(image_info)

        sku = QLineEdit(str((product or {}).get("sku", "")))
        sku.setMaxLength(50)
        sku.setPlaceholderText("Ví dụ: MN-CF-001")
        name = QLineEdit(str((product or {}).get("name", "")))
        name.setMaxLength(180)
        name.setPlaceholderText("Nhập tên sản phẩm")
        unit = QLineEdit(str((product or {}).get("unit", "")))
        unit.setMaxLength(30)
        unit.setPlaceholderText("Ví dụ: ly, chai, phần...")

        def add_field(layout: QVBoxLayout, caption: str, widget) -> None:
            label = QLabel(caption)
            label.setObjectName("productFormLabel")
            layout.addWidget(label)
            layout.addWidget(widget)

        add_field(left, "Mã sản phẩm", sku)
        add_field(left, "Tên sản phẩm", name)
        add_field(left, "Đơn vị tính", unit)
        category = QComboBox()
        category.addItem("Không phân loại", None)
        for item in self.categories:
            category.addItem(item["name"], item["id"])
        saved_category_id = (product or {}).get("category_id")
        if saved_category_id is not None and category.findData(saved_category_id) < 0:
            category.addItem("Danh mục đã ngừng sử dụng", saved_category_id)
        category.setCurrentIndex(max(0, category.findData(saved_category_id)))
        add_field(right, "Danh mục", category)
        cost = self._price_field((product or {}).get("cost_price", 0))
        price = self._price_field((product or {}).get("sell_price", 0))
        add_field(right, "Giá vốn", cost)
        add_field(right, "Giá bán", price)

        stock = None
        if product is None:
            stock = QSpinBox()
            stock.setRange(0, 100_000_000)
            stock.setGroupSeparatorShown(True)
            stock.setButtonSymbols(QAbstractSpinBox.NoButtons)
            add_field(right, "Tồn kho ban đầu", stock)
        right.addStretch(1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Hủy")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(dialog.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Lưu sản phẩm")
        save.setIcon(AppIcons.named("check", color=Colors.WHITE))

        def accept_if_valid() -> None:
            for field, title, message in (
                (sku, "Thiếu mã", "Vui lòng nhập mã sản phẩm."),
                (name, "Thiếu tên", "Vui lòng nhập tên sản phẩm."),
                (unit, "Thiếu đơn vị", "Vui lòng nhập đơn vị tính."),
            ):
                if not field.text().strip():
                    QMessageBox.warning(dialog, title, message)
                    field.setFocus()
                    return
            dialog.accept()

        save.clicked.connect(accept_if_valid)
        buttons.addWidget(save)
        outer.addLayout(buttons)
        if dialog.exec_() != QDialog.Accepted:
            return None
        data = {
            "sku": sku.text().strip(),
            "name": name.text().strip(),
            "unit": unit.text().strip(),
            "category_id": category.currentData(),
            "cost_price": cost.value(),
            "sell_price": price.value(),
            "stock_qty": stock.value() if stock is not None else int(product["stock_qty"]),
            "low_stock_threshold": int((product or {}).get("low_stock_threshold", 5)),
        }
        return data, image_path["value"]

    @staticmethod
    def _price_field(value) -> QDoubleSpinBox:
        field = QDoubleSpinBox()
        field.setButtonSymbols(QAbstractSpinBox.NoButtons)
        field.setRange(0, 999_999_999)
        field.setDecimals(0)
        field.setSingleStep(1000)
        field.setGroupSeparatorShown(True)
        field.setValue(float(value or 0))
        return field

    def _add(self) -> None:
        form = self._form_dialog()
        if form is not None:
            data, image_path = form
            self.run_async(self.controller.create_with_image, self._after_mutation, None, data, image_path)

    def _edit(self) -> None:
        product = self.selected_row()
        if not product:
            QMessageBox.information(self, "Chọn sản phẩm", "Hãy chọn một sản phẩm trong bảng trước.")
            return
        form = self._form_dialog(product)
        if form is not None:
            data, image_path = form
            self.run_async(self.controller.update_with_image, self._after_mutation, None, product["id"], data, image_path)

    def _toggle_active(self) -> None:
        product = self.selected_row()
        if not product:
            QMessageBox.information(self, "Chọn sản phẩm", "Hãy chọn một sản phẩm trong bảng trước.")
            return
        active = bool(product.get("active"))
        action = "ngừng kinh doanh" if active else "mở bán lại"
        answer = QMessageBox.question(
            self,
            "Xác nhận",
            f"Bạn muốn {action} sản phẩm ‘{product['name']}’?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        action_fn = self.controller.deactivate if active else self.controller.activate
        self.run_async(action_fn, self._after_mutation, None, product["id"])

    def _after_mutation(self, result) -> None:
        image_error = result.get("image_error") if isinstance(result, dict) else None
        if image_error:
            QMessageBox.warning(
                self,
                "Sản phẩm đã lưu",
                f"Thông tin sản phẩm đã được lưu nhưng ảnh chưa tải lên được:\n{image_error}",
            )
        self.refresh()
