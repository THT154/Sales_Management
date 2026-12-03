"""SalesPage (POS) — bán hàng: catalog thẻ sản phẩm, giỏ hàng, thanh toán."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
    QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget,
)

from ...models.entities import CartModel
from ...styles.colors import Colors
from ...styles.icons import AppIcons, product_image_pixmap
from ..components.base_page import BasePage, money
from ..components.payment_dialog import PaymentDialog
from ..components.receipt_pdf import save_receipt_pdf


class ProductCard(QFrame):
    """Clickable product tile in the POS catalog."""

    def __init__(self, product: dict, image_data: bytes, on_add) -> None:
        super().__init__()
        self.product = product
        self.on_add = on_add
        self.setObjectName("posProductCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(145, 178)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)

        image = QLabel()
        image.setAlignment(Qt.AlignCenter)
        image.setPixmap(product_image_pixmap(image_data, 92))
        image.setAttribute(Qt.WA_TransparentForMouseEvents)

        name = QLabel(product["name"])
        name.setObjectName("posProductName")
        name.setWordWrap(True)
        name.setMaximumHeight(38)
        name.setAttribute(Qt.WA_TransparentForMouseEvents)

        price = QLabel(money(product["sell_price"]))
        price.setObjectName("posProductPrice")
        price.setAttribute(Qt.WA_TransparentForMouseEvents)

        stock = QLabel(f"Còn {product['stock_qty']} {product.get('unit', '')}")
        stock.setObjectName("posProductStock")
        stock.setAttribute(Qt.WA_TransparentForMouseEvents)

        layout.addWidget(image, 1)
        layout.addWidget(name)
        layout.addWidget(price)
        layout.addWidget(stock)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.on_add(self.product)


class SalesPage(BasePage):
    """Full POS page: searchable product catalog + cart + payment."""

    def __init__(self, controller) -> None:
        super().__init__(controller)
        self.cart = CartModel()
        self.products: list[dict] = []
        self._product_images: dict[int, bytes] = {}
        self._loaded = False
        self._last_fetch_at = 0.0
        self.applied_voucher: dict | None = None
        self._voucher_subtotal: float | None = None
        self._voucher_customer_id: int | None = None
        self.selected_customer_id: int | None = None
        self.pending_payment: dict | None = None
        self.cards: list[ProductCard] = []

        columns = QHBoxLayout()
        columns.setSpacing(16)

        # ── Product catalog ───────────────────────────────────────
        catalog = QFrame()
        catalog.setObjectName("posPanel")
        cl = QVBoxLayout(catalog)
        cl.setContentsMargins(16, 16, 16, 16)
        cl.setSpacing(12)

        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm hoặc quét mã sản phẩm...")
        self.search.textChanged.connect(self._filter_products)
        self.search.addAction(AppIcons.search(18), QLineEdit.LeadingPosition)
        search_row.addWidget(self.search)
        find_btn = QPushButton("Tìm")
        find_btn.setIcon(AppIcons.named("search", color=Colors.WHITE))
        find_btn.clicked.connect(self._filter_products)
        search_row.addWidget(find_btn)
        cl.addLayout(search_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(2, 2, 2, 2)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        for col in range(3):
            self.grid.setColumnStretch(col, 1)
        self.scroll.setWidget(self.grid_host)
        cl.addWidget(self.scroll, 1)
        columns.addWidget(catalog, stretch=6)

        # ── Cart panel ────────────────────────────────────────────
        cart_frame = QFrame()
        cart_frame.setObjectName("posPanel")
        cartl = QVBoxLayout(cart_frame)
        cartl.setContentsMargins(16, 16, 16, 16)
        cartl.setSpacing(11)

        cart_title = QLabel("Giỏ hàng")
        cart_title.setObjectName("posCartTitle")
        cartl.addWidget(cart_title)

        self.ct = QTableWidget(0, 5)
        self.ct.setHorizontalHeaderLabels(["Sản phẩm", "SL", "Đơn giá", "Thành tiền", ""])
        self.ct.verticalHeader().setVisible(False)
        self.ct.verticalHeader().setDefaultSectionSize(46)
        self.ct.horizontalHeader().setMinimumHeight(38)
        from PyQt5.QtWidgets import QAbstractItemView, QHeaderView
        self.ct.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ct.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ct.setShowGrid(False)
        h = self.ct.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.Stretch)
        h.setSectionResizeMode(1, QHeaderView.Fixed)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.Fixed)
        self.ct.setColumnWidth(1, 78)
        self.ct.setColumnWidth(4, 38)
        cartl.addWidget(self.ct, 1)

        cust_row = QHBoxLayout()
        cust_row.addWidget(QLabel("SĐT khách hàng"))
        self.customer_phone = QLineEdit()
        self.customer_phone.setPlaceholderText("Nhập số điện thoại")
        self.customer_phone.textEdited.connect(self._customer_phone_edited)
        cust_row.addWidget(self.customer_phone, 1)
        self.customer_scan = QToolButton()
        self.customer_scan.setIcon(AppIcons.named("scan"))
        self.customer_scan.setToolTip("Tra cứu khách hàng theo số điện thoại")
        self.customer_scan.clicked.connect(self._scan_customer)
        cust_row.addWidget(self.customer_scan)
        cartl.addLayout(cust_row)
        self.customer_info = QLabel("Khách lẻ")
        self.customer_info.setObjectName("posCustomerInfo")
        cartl.addWidget(self.customer_info)

        summary = QFrame()
        summary.setObjectName("posSummary")
        sl = QVBoxLayout(summary)
        sl.setContentsMargins(12, 10, 12, 10)
        sl.setSpacing(8)
        self.subtotal_label = QLabel("Tiền hàng: 0 ₫")
        sl.addWidget(self.subtotal_label)
        voucher_row = QHBoxLayout()
        voucher_row.addWidget(QLabel("Mã khuyến mãi"))
        self.voucher_code = QComboBox()
        self.voucher_code.setEditable(True)
        self.voucher_code.setInsertPolicy(QComboBox.NoInsert)
        self.voucher_code.lineEdit().setPlaceholderText("Chọn hoặc nhập mã")
        voucher_row.addWidget(self.voucher_code, 1)
        apply_voucher = QToolButton()
        apply_voucher.setIcon(AppIcons.named("check"))
        apply_voucher.setToolTip("Áp dụng mã khuyến mãi")
        apply_voucher.clicked.connect(self._apply_voucher)
        voucher_row.addWidget(apply_voucher)
        clear_voucher = QToolButton()
        clear_voucher.setIcon(AppIcons.named("close"))
        clear_voucher.setToolTip("Bỏ mã khuyến mãi")
        clear_voucher.clicked.connect(self._clear_voucher)
        voucher_row.addWidget(clear_voucher)
        sl.addLayout(voucher_row)
        self.voucher_status = QLabel("Chưa áp dụng mã khuyến mãi")
        self.voucher_status.setObjectName("posVoucherStatus")
        voucher_status_font = self.voucher_status.font()
        voucher_status_font.setBold(True)
        self.voucher_status.setFont(voucher_status_font)
        sl.addWidget(self.voucher_status)
        self.discount_label = QLabel("Giảm giá: 0 ₫")
        self.discount_label.setObjectName("posDiscount")
        sl.addWidget(self.discount_label)
        self.total_label = QLabel("Tổng tiền: 0 ₫")
        self.total_label.setObjectName("posTotal")
        sl.addWidget(self.total_label)
        cartl.addWidget(summary)

        pay = QPushButton("Thanh toán")
        pay.setObjectName("posPayButton")
        pay.setIcon(AppIcons.named("payment", color=Colors.WHITE))
        pay.setProperty("variant", "success")
        pay.clicked.connect(self._checkout)
        cartl.addWidget(pay)

        actions = QHBoxLayout()
        reset = QPushButton("Làm mới")
        reset.setIcon(AppIcons.named("refresh"))
        reset.setProperty("variant", "secondary")
        reset.clicked.connect(self._reset_cart)
        actions.addWidget(reset)
        cartl.addLayout(actions)

        columns.addWidget(cart_frame, stretch=5)
        self.layout.addLayout(columns, 1)

        # ── Toast ─────────────────────────────────────────────────
        self.toast = QFrame()
        self.toast.setObjectName("posToast")
        tl = QHBoxLayout(self.toast)
        tl.setContentsMargins(12, 5, 12, 5)
        self.toast_icon = QLabel("✓")
        self.toast_icon.setObjectName("posToastIcon")
        tl.addWidget(self.toast_icon)
        self.toast_text = QLabel("")
        self.toast_text.setObjectName("posToastText")
        tl.addWidget(self.toast_text, 1)
        close_btn = QPushButton("×")
        close_btn.setObjectName("posToastClose")
        close_btn.clicked.connect(self.toast.hide)
        tl.addWidget(close_btn)
        self.layout.addWidget(self.toast)
        self.toast.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast.hide)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def refresh(self, force: bool = False) -> None:
        if self._loaded and not force and monotonic() - self._last_fetch_at < 30:
            return
        customer_id = getattr(self, "selected_customer_id", None)
        self.run_async(self._fetch, self._on_data, None, customer_id)

    def _fetch(self, customer_id: int | None = None) -> dict:
        with ThreadPoolExecutor(max_workers=4) as pool:
            products_future = pool.submit(self.controller.products, "")
            vouchers_future = pool.submit(self.controller.vouchers, customer_id)
            products = products_future.result()
            vouchers = vouchers_future.result()

        image_products = [p for p in products if p.get("image_path")]
        images: dict[int, bytes] = {}
        if image_products:
            def _load_image(product: dict) -> tuple[int, bytes]:
                try:
                    return product["id"], self.controller.image(product["id"])
                except Exception:
                    return product["id"], b""

            with ThreadPoolExecutor(max_workers=6) as pool:
                for product_id, data in pool.map(_load_image, image_products):
                    images[product_id] = data
        return {"products": products, "vouchers": vouchers, "images": images,
                "voucher_customer_id": customer_id}

    def _on_data(self, data: dict) -> None:
        self.products = data["products"]
        self._product_images = data["images"]
        self._loaded = True
        self._last_fetch_at = monotonic()
        self._render_products(self.products)
        if self.selected_customer_id != data.get("voucher_customer_id"):
            self._load_customer_vouchers(self.selected_customer_id)
        else:
            self._set_vouchers(data["vouchers"], data.get("voucher_customer_id"))

    def _customer_phone_edited(self, *_args) -> None:
        if not hasattr(self, "voucher_code"):
            return
        if self.selected_customer_id is None:
            return
        self.selected_customer_id = None
        self.customer_info.setText("Khách lẻ · chưa tra cứu số điện thoại mới")
        self.applied_voucher = None
        self._voucher_subtotal = None
        self.voucher_status.setText("Khách hàng đã đổi; hãy áp dụng lại mã khuyến mãi.")
        self._render_cart()
        self._load_customer_vouchers(None)

    def _scan_customer(self) -> None:
        phone = self.customer_phone.text().strip()
        if not phone:
            self._show_toast("Nhập số điện thoại khách hàng trước khi tra cứu.", error=True)
            self.customer_phone.setFocus()
            return

        def found(customer: dict) -> None:
            self.selected_customer_id = customer["id"]
            self.customer_info.setText(f"{customer['name']} · {customer.get('phone', phone)}")
            if self.applied_voucher:
                self.applied_voucher = None
                self._voucher_subtotal = None
                self.voucher_status.setText("Khách hàng đã đổi; hãy áp dụng lại mã khuyến mãi.")
                self._render_cart()
            self._load_customer_vouchers(self.selected_customer_id)

        def lookup_failed(message: str) -> None:
            if "Không tìm thấy khách hàng theo số điện thoại này" in message:
                self._create_customer_at_counter(phone)
            else:
                self._show_toast(message, error=True)

        self.run_async(self.controller.customer_by_phone, found, lookup_failed, phone)

    def _create_customer_at_counter(self, phone: str) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Tạo hồ sơ khách hàng")
        form = QFormLayout(dialog)
        form.setContentsMargins(20, 18, 20, 18)
        name = QLineEdit()
        name.setMaxLength(140)
        name.setPlaceholderText("Tên khách hàng")
        phone_field = QLineEdit(phone)
        phone_field.setReadOnly(True)
        address = QLineEdit()
        address.setMaxLength(250)
        address.setPlaceholderText("Không bắt buộc")
        form.addRow("Tên khách hàng", name)
        form.addRow("Số điện thoại", phone_field)
        form.addRow("Địa chỉ", address)

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Để sau")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(dialog.reject)
        actions.addWidget(cancel)
        create = QPushButton("Tạo và chọn khách")
        create.setIcon(AppIcons.named("check", color=Colors.WHITE))

        def accept_customer() -> None:
            if len(name.text().strip()) < 2:
                QMessageBox.warning(dialog, "Thiếu tên khách", "Tên khách hàng cần ít nhất 2 ký tự.")
                name.setFocus()
                return
            dialog.accept()

        create.clicked.connect(accept_customer)
        actions.addWidget(create)
        form.addRow(actions)
        if dialog.exec_() != QDialog.Accepted:
            return
        customer_name = name.text().strip()
        payload = {"name": customer_name, "phone": phone_field.text(),
                   "address": address.text().strip() or None}

        def created(result: dict) -> None:
            self.selected_customer_id = result["id"]
            self.customer_info.setText(f"{customer_name} · {phone_field.text()}")
            self._load_customer_vouchers(self.selected_customer_id)
            self._show_toast("Đã tạo hồ sơ và chọn khách hàng.")

        self.run_async(
            self.controller.create_customer, created,
            lambda message: self._show_toast(message, error=True), payload,
        )

    def _load_customer_vouchers(self, customer_id: int | None) -> None:
        self.run_async(
            self.controller.vouchers,
            lambda vouchers: self._set_vouchers(vouchers, customer_id),
            None,
            customer_id,
        )

    def _set_vouchers(self, vouchers: list[dict], customer_id: int | None) -> None:
        self._voucher_customer_id = customer_id
        self.voucher_code.clear()
        for voucher in vouchers:
            self.voucher_code.addItem(voucher["code"])
        self.voucher_code.setCurrentIndex(-1)
        self.voucher_code.lineEdit().clear()

    # ------------------------------------------------------------------
    # Catalog
    # ------------------------------------------------------------------

    def _filter_products(self, *_) -> None:
        kw = self.search.text().strip().casefold()
        self._render_products([
            p for p in self.products
            if kw in p["name"].casefold() or kw in p["sku"].casefold()
        ])

    def _render_products(self, products: list[dict]) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards = []
        for i, p in enumerate(products):
            img = self._product_images.get(p["id"], b"")
            card = ProductCard(p, img, self._add_to_cart)
            self.cards.append(card)
            self.grid.addWidget(card, i // 3, i % 3)
        if not products:
            empty = QLabel("Không tìm thấy sản phẩm phù hợp.")
            empty.setAlignment(Qt.AlignCenter)
            self.grid.addWidget(empty, 0, 0, 1, 3)

    # ------------------------------------------------------------------
    # Cart
    # ------------------------------------------------------------------

    def _add_to_cart(self, product: dict) -> None:
        if self.cart.quantity(product["id"]) >= product["stock_qty"]:
            self._show_toast("Sản phẩm đã đạt số lượng tồn kho.", error=True)
            return
        self.cart.add(product, 1)
        self._render_cart()
        self._show_toast("Đã thêm sản phẩm vào giỏ hàng.")

    def _render_cart(self) -> None:
        from PyQt5.QtCore import Qt
        rows = self.cart.rows()
        self.ct.setRowCount(len(rows))
        for i, row in enumerate(rows):
            name_item = QTableWidgetItem(row["name"])
            name_item.setData(Qt.UserRole, row)
            self.ct.setItem(i, 0, name_item)
            stock = max(1, next(
                (p["stock_qty"] for p in self.products if p["id"] == row["product_id"]),
                row["quantity"],
            ))
            quantity_cell = QWidget()
            quantity_layout = QHBoxLayout(quantity_cell)
            quantity_layout.setContentsMargins(2, 0, 2, 0)
            quantity_layout.setSpacing(2)
            minus = QPushButton("−")
            minus.setObjectName("cartQuantityButton")
            minus.setProperty("variant", "secondary")
            minus.setFixedSize(22, 24)
            minus.setEnabled(row["quantity"] > 1)
            minus.clicked.connect(
                lambda _=False, pid=row["product_id"], q=row["quantity"]:
                    self._set_quantity(pid, q - 1)
            )
            quantity = QLabel(str(row["quantity"]))
            quantity.setObjectName("cartQuantityValue")
            quantity.setAlignment(Qt.AlignCenter)
            plus = QPushButton("+")
            plus.setObjectName("cartQuantityButton")
            plus.setProperty("variant", "secondary")
            plus.setFixedSize(22, 24)
            plus.setEnabled(row["quantity"] < stock)
            plus.clicked.connect(
                lambda _=False, pid=row["product_id"], q=row["quantity"]:
                    self._set_quantity(pid, q + 1)
            )
            quantity_layout.addWidget(minus)
            quantity_layout.addWidget(quantity, 1)
            quantity_layout.addWidget(plus)
            self.ct.setCellWidget(i, 1, quantity_cell)
            for col, key in ((2, "sell_price"), (3, "total")):
                item = QTableWidgetItem(money(row[key]))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.ct.setItem(i, col, item)
            delete_row = QToolButton()
            delete_row.setObjectName("posRowDelete")
            delete_row.setIcon(AppIcons.named("trash", color=Colors.DANGER))
            delete_row.setToolTip("Xóa món này khỏi giỏ")
            delete_row.clicked.connect(
                lambda _=False, pid=row["product_id"]: self._remove_product(pid)
            )
            self.ct.setCellWidget(i, 4, delete_row)
        raw = self.cart.subtotal
        if self.applied_voucher and self._voucher_subtotal != raw:
            self.applied_voucher = None
            self._voucher_subtotal = None
            self.voucher_status.setText("Giỏ hàng đã đổi; hãy áp dụng lại mã.")
        disc = float(self.applied_voucher["discount"]) if self.applied_voucher else 0
        self.subtotal_label.setText("Tiền hàng: " + money(raw))
        self.discount_label.setText("Giảm giá: " + money(disc))
        self.total_label.setText("Tổng tiền: " + money(raw - disc))

    def _apply_voucher(self) -> None:
        code = self.voucher_code.currentText().strip()
        if not code:
            self._show_toast("Hãy chọn hoặc nhập mã khuyến mãi.", error=True)
            return
        if not self.cart:
            self._show_toast("Thêm sản phẩm vào giỏ trước khi áp dụng mã.", error=True)
            return

        def _applied(result: dict) -> None:
            self.applied_voucher = result
            self._voucher_subtotal = self.cart.subtotal
            self.voucher_code.setEditText(result["code"])
            self.voucher_status.setText(
                f"{result['code']} · {result['name']} · tiết kiệm {money(result['discount'])}"
            )
            self._render_cart()

        self.run_async(
            self.controller.validate_voucher, _applied,
            lambda msg: self._show_toast(msg, error=True),
            code, self.cart.subtotal, self.selected_customer_id,
        )

    def _clear_voucher(self) -> None:
        self.applied_voucher = None
        self._voucher_subtotal = None
        self.voucher_code.setEditText("")
        self.voucher_status.setText("Chưa áp dụng mã khuyến mãi")
        self._render_cart()

    def _set_quantity(self, product_id: int, quantity: int) -> None:
        self.cart.set_quantity(product_id, quantity)
        self._render_cart()

    def _remove_product(self, product_id: int) -> None:
        self.cart.remove(product_id)
        self._render_cart()
        self._show_toast("Đã xóa sản phẩm khỏi giỏ hàng.")

    def _reset_cart(self) -> None:
        self.cart.clear()
        self.applied_voucher = None
        self._voucher_subtotal = None
        self.voucher_code.setEditText("")
        self.voucher_status.setText("Chưa áp dụng mã khuyến mãi")
        self._render_cart()
        self._show_toast("Đã làm mới giỏ hàng.")

    # ------------------------------------------------------------------
    # Checkout
    # ------------------------------------------------------------------

    def _checkout(self) -> None:
        if self.pending_payment:
            self._open_payment_dialog(self.pending_payment)
            return
        if not self.cart:
            self._show_toast("Giỏ hàng đang trống.", error=True)
            return
        customer_id = self.selected_customer_id
        voucher_code = self.applied_voucher["code"] if self.applied_voucher else None

        def _do():
            return self.controller.prepare_checkout(customer_id, voucher_code, self.cart)

        def _prepared(result):
            self.pending_payment = result
            self._open_payment_dialog(result)

        def _err(msg):
            self._show_toast(msg, error=True)

        self.run_async(_do, _prepared, _err)

    def _open_payment_dialog(self, invoice: dict) -> None:
        self.setEnabled(True)
        dialog = PaymentDialog(invoice, self)
        if dialog.exec_() == PaymentDialog.Accepted:
            self.run_async(
                self.controller.confirm_payment,
                self._payment_confirmed,
                lambda msg: self._show_toast(
                    f"Chưa xác nhận được tiền; giao dịch vẫn được giữ để thử lại. {msg}", error=True
                ),
                invoice["id"], dialog.payment_reference(),
            )
        else:
            self.run_async(
                self.controller.cancel_pending,
                self._pending_cancelled,
                lambda msg: self._show_toast(
                    f"Chưa hủy được giao dịch; hóa đơn vẫn đang chờ. {msg}", error=True
                ),
                invoice["id"],
            )

    def _pending_cancelled(self, _result: dict) -> None:
        self.pending_payment = None
        self._show_toast("Đã hủy giao dịch chờ thanh toán.")

    def _payment_confirmed(self, result: dict) -> None:
        self.pending_payment = None
        self.cart.clear()
        self.selected_customer_id = None
        self.customer_phone.clear()
        self.customer_info.setText("Khách lẻ")
        self._voucher_customer_id = None
        self.applied_voucher = None
        self._voucher_subtotal = None
        self.voucher_code.setEditText("")
        self.voucher_status.setText("Chưa áp dụng mã khuyến mãi")
        self._render_cart()
        self._show_toast(f"Đã xác nhận thanh toán · {result['invoice_no']} · {money(result['total'])}")
        print_receipt = QMessageBox.question(
            self,
            "Thanh toán thành công",
            f"Hóa đơn {result['invoice_no']} đã được thanh toán.\nBạn có muốn in hóa đơn PDF không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        ) == QMessageBox.Yes
        if print_receipt:
            self.run_async(
                self.controller.invoice_detail,
                lambda invoice: save_receipt_pdf(self, invoice),
                lambda message: self._show_toast(
                    f"Không tải được thông tin hóa đơn để in: {message}", error=True
                ),
                result["id"],
            )
        self._loaded = False
        self.refresh(force=True)

    # ------------------------------------------------------------------
    # Toast notification
    # ------------------------------------------------------------------

    def _show_toast(self, message: str, error: bool = False) -> None:
        self.toast.setProperty("state", "error" if error else "success")
        self.toast.style().unpolish(self.toast)
        self.toast.style().polish(self.toast)
        self.toast_icon.setText("!" if error else "✓")
        self.toast_text.setText(message)
        self.toast.show()
        self._toast_timer.start(4000)
