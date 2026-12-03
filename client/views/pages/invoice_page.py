"""InvoicePage — tra cứu hóa đơn, xem trước và in phiếu."""
from __future__ import annotations

from datetime import date, datetime
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView, QComboBox, QDateEdit, QFrame,
    QHBoxLayout, QHeaderView, QLabel,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QLineEdit,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import BasePage, money, notify_error
from ..components.receipt_pdf import save_receipt_pdf


class InvoicePage(BasePage):
    """Search invoices, preview a selected receipt and print it."""

    def __init__(self, controller, current_user=None) -> None:
        super().__init__(controller)
        self.current_user = current_user
        self.layout.setContentsMargins(18, 16, 18, 18)
        self.layout.setSpacing(11)
        self.detail_data: dict | None = None
        self.all_rows: list[dict] = []

        self.heading("Quản lý hóa đơn", "Tra cứu giao dịch và in hóa đơn")

        # ── Filter bar ────────────────────────────────────────────
        bar = QHBoxLayout()
        bar.setSpacing(8)
        start_lbl = QLabel("Từ ngày:")
        start_lbl.setObjectName("filterLabel")
        bar.addWidget(start_lbl)
        self.start = QDateEdit()
        self.start.setCalendarPopup(True)
        self.start.setDisplayFormat("dd/MM/yyyy")
        self.start.setDate(date.today().replace(day=1))
        self.start.setFixedWidth(150)
        bar.addWidget(self.start)
        end_lbl = QLabel("Đến ngày:")
        end_lbl.setObjectName("filterLabel")
        bar.addWidget(end_lbl)
        self.end = QDateEdit()
        self.end.setCalendarPopup(True)
        self.end.setDisplayFormat("dd/MM/yyyy")
        self.end.setDate(date.today())
        self.end.setFixedWidth(150)
        bar.addWidget(self.end)
        emp_lbl = QLabel("Nhân viên:")
        emp_lbl.setObjectName("filterLabel")
        bar.addWidget(emp_lbl)
        self.employee = QComboBox()
        self.employee.addItem("Tất cả")
        self.employee.setMinimumWidth(130)
        bar.addWidget(self.employee)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Mã hóa đơn")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(AppIcons.named("search"), QLineEdit.LeadingPosition)
        self.search.returnPressed.connect(self.refresh)
        bar.addWidget(self.search, 1)
        find_btn = QPushButton("Tìm kiếm")
        find_btn.setIcon(AppIcons.named("search", color=Colors.WHITE))
        find_btn.clicked.connect(self.refresh)
        bar.addWidget(find_btn)
        self.layout.addLayout(bar)

        # ── Main content ──────────────────────────────────────────
        content = QHBoxLayout()
        content.setSpacing(12)
        left = QVBoxLayout()
        left.setSpacing(10)

        inv_card = QFrame()
        inv_card.setObjectName("invoiceCard")
        inv_layout = QVBoxLayout(inv_card)
        inv_layout.setContentsMargins(8, 8, 8, 8)
        self.t = self.table(["Mã hóa đơn", "Ngày bán", "Khách hàng", "Nhân viên", "Tổng tiền", "Trạng thái"])
        header = self.t.horizontalHeader()
        for column in (0, 1, 3, 4, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        self.t.setColumnWidth(0, 120)
        self.t.setColumnWidth(1, 100)
        self.t.setColumnWidth(3, 120)
        self.t.setColumnWidth(4, 110)
        self.t.setColumnWidth(5, 110)
        self.t.verticalHeader().setDefaultSectionSize(36)
        self.t.setMinimumHeight(260)
        self.t.itemSelectionChanged.connect(self._load_detail)
        inv_layout.addWidget(self.t)
        left.addWidget(inv_card, 1)

        actions = QHBoxLayout()
        actions.setSpacing(7)
        print_btn = QPushButton("In hóa đơn")
        print_btn.setIcon(AppIcons.named("print"))
        print_btn.setProperty("variant", "secondary")
        print_btn.clicked.connect(self._print)
        self.print_btn = print_btn
        actions.addWidget(print_btn)
        self.cancel_pending_btn = QPushButton("Hủy giao dịch chờ")
        self.cancel_pending_btn.setIcon(AppIcons.named("close", color=Colors.WHITE))
        self.cancel_pending_btn.setProperty("variant", "danger")
        self.cancel_pending_btn.clicked.connect(self._cancel_pending)
        self.cancel_pending_btn.setEnabled(False)
        actions.addWidget(self.cancel_pending_btn)
        self.confirm_pending_btn = QPushButton("Xác nhận đã nhận tiền")
        self.confirm_pending_btn.setIcon(AppIcons.named("check", color=Colors.WHITE))
        self.confirm_pending_btn.setProperty("variant", "success")
        self.confirm_pending_btn.clicked.connect(self._confirm_pending)
        self.confirm_pending_btn.setEnabled(False)
        actions.addWidget(self.confirm_pending_btn)
        actions.addStretch()
        left.addLayout(actions)
        content.addLayout(left, 7)

        # ── Receipt preview ───────────────────────────────────────
        receipt = QFrame()
        receipt.setObjectName("receiptPreview")
        receipt.setMinimumWidth(245)
        receipt.setMaximumWidth(320)
        rl = QVBoxLayout(receipt)
        rl.setContentsMargins(14, 16, 14, 14)
        rl.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(AppIcons.app_logo(30).pixmap(30, 30))
        logo.setAlignment(Qt.AlignCenter)
        rl.addWidget(logo)
        brand = QLabel("SALES HUB")
        brand.setObjectName("receiptBrand")
        brand.setAlignment(Qt.AlignCenter)
        rl.addWidget(brand)
        rname = QLabel("HÓA ĐƠN BÁN HÀNG")
        rname.setObjectName("receiptTitle")
        rname.setAlignment(Qt.AlignCenter)
        rl.addWidget(rname)
        self.receipt_no = QLabel("Mã HD: —")
        self.receipt_no.setObjectName("receiptMeta")
        self.receipt_no.setAlignment(Qt.AlignCenter)
        rl.addWidget(self.receipt_no)
        self.receipt_date = QLabel("Ngày: —")
        self.receipt_date.setObjectName("receiptMeta")
        self.receipt_date.setAlignment(Qt.AlignCenter)
        rl.addWidget(self.receipt_date)
        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setObjectName("receiptDivider")
        rl.addWidget(div)
        self.receipt_items = QTableWidget(0, 3)
        self.receipt_items.setObjectName("receiptItems")
        self.receipt_items.setHorizontalHeaderLabels(["Tên", "SL", "Tiền"])
        self.receipt_items.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.receipt_items.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.receipt_items.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.receipt_items.verticalHeader().setVisible(False)
        self.receipt_items.setShowGrid(False)
        self.receipt_items.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.receipt_items.setSelectionMode(QAbstractItemView.NoSelection)
        self.receipt_items.setMaximumHeight(260)
        rl.addWidget(self.receipt_items)
        self.receipt_total = QLabel("Tổng cộng: —")
        self.receipt_total.setObjectName("receiptTotal")
        self.receipt_total.setAlignment(Qt.AlignRight)
        rl.addWidget(self.receipt_total)
        rl.addStretch(1)
        thanks = QLabel("Cảm ơn quý khách!")
        thanks.setObjectName("receiptThanks")
        thanks.setAlignment(Qt.AlignCenter)
        rl.addWidget(thanks)
        content.addWidget(receipt, 2)
        self.layout.addLayout(content, 1)
        self.employee.currentIndexChanged.connect(self._apply_filter)
        self.print_btn.setEnabled(False)
        self.cancel_pending_btn.setEnabled(False)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        self.run_async(
            self.controller.list,
            self._on_data,
            None,
            self.search.text(),
            self.start.date().toString("yyyy-MM-dd"),
            self.end.date().toString("yyyy-MM-dd"),
        )

    def _on_data(self, rows: list[dict]) -> None:
        self.all_rows = rows
        selected = self.employee.currentText()
        names = sorted({r.get("employee", "") for r in rows if r.get("employee")})
        self.employee.blockSignals(True)
        self.employee.clear()
        self.employee.addItem("Tất cả")
        self.employee.addItems(names)
        idx = self.employee.findText(selected)
        self.employee.setCurrentIndex(max(0, idx))
        self.employee.blockSignals(False)
        self._apply_filter()

    def _apply_filter(self, *_) -> None:
        emp = self.employee.currentText()
        rows = self.all_rows if emp == "Tất cả" else [r for r in self.all_rows if r.get("employee") == emp]
        view = []
        for r in rows:
            shown = {
                **r,
                "date": datetime.fromisoformat(r["date"]).strftime("%d/%m/%Y"),
                "status": {
                    "VOID": "Đã hủy hóa đơn",
                    "CANCELLED": "Đã hủy thanh toán",
                    "PENDING": "Chờ thanh toán",
                    "PAID": "Đã thanh toán",
                }.get(r.get("status"), r.get("status", "")),
            }
            view.append(shown)
        self.fill(self.t, view, ["invoice_no", "date", "customer", "employee", "total", "status"])
        for i, r in enumerate(view):
            item = self.t.item(i, 5)
            if item:
                item.setForeground(QColor(Colors.DANGER if r.get("status") in ("Đã hủy hóa đơn", "Đã hủy thanh toán") else Colors.WARNING if r.get("status") == "Chờ thanh toán" else Colors.SUCCESS))
        if rows:
            self.t.selectRow(0)
        else:
            self.detail_data = None
            self._render_detail(None)
            self.print_btn.setEnabled(False)
            self.cancel_pending_btn.setEnabled(False)
            self.confirm_pending_btn.setEnabled(False)

    def _selected(self) -> dict | None:
        r = self.t.currentRow()
        item = self.t.item(r, 0) if r >= 0 else None
        return item.data(Qt.UserRole) if item else None

    def _load_detail(self) -> None:
        inv = self._selected()
        self.print_btn.setEnabled(bool(inv and inv.get("status") == "PAID"))
        can_manage_pending = bool(
            self.current_user
            and self.current_user.role in ("ADMIN", "MANAGER")
        )
        owns_pending = bool(
            inv and self.current_user
            and inv.get("employee") == self.current_user.full_name
        )
        self.cancel_pending_btn.setEnabled(
            bool(inv and inv.get("status") == "PENDING" and (can_manage_pending or owns_pending))
        )
        self.confirm_pending_btn.setEnabled(
            bool(inv and inv.get("status") == "PENDING" and (can_manage_pending or owns_pending))
        )
        if not inv:
            self.detail_data = None
            self._render_detail(None)
            return
        self.run_async(self.controller.detail, self._on_detail, None, inv["id"])

    def _on_detail(self, data: dict) -> None:
        self.detail_data = data
        self._render_detail(data)

    def _render_detail(self, data: dict | None) -> None:
        self.receipt_items.setRowCount(0)
        if not data:
            self.receipt_no.setText("Mã HD: —")
            self.receipt_date.setText("Ngày: —")
            self.receipt_total.setText("Tổng cộng: —")
            return
        self.receipt_no.setText("Mã HD: " + data["invoice_no"])
        self.receipt_date.setText("Ngày: " + data["date"][:16])
        self.receipt_total.setText("Tổng cộng: " + money(data["total"]))
        self.receipt_items.setRowCount(len(data["items"]))
        for row, item in enumerate(data["items"]):
            for col, v in enumerate([item["name"], str(item["quantity"]), money(item["line_total"])]):
                self.receipt_items.setItem(row, col, QTableWidgetItem(v))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _print(self) -> None:
        d = self.detail_data
        if not d or d.get("status") != "PAID":
            return
        try:
            save_receipt_pdf(self, d)
        except Exception as e:
            notify_error(self, e)

    def _cancel_pending(self) -> None:
        invoice = self._selected()
        if not invoice or invoice.get("status") != "PENDING":
            return
        answer = QMessageBox.question(
            self, "Hủy giao dịch chờ",
            "Chỉ xác nhận hủy nếu khách chưa chuyển tiền. Hệ thống sẽ trả hàng đã giữ về tồn kho.\n\n"
            f"Hủy giao dịch {invoice['invoice_no']}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.run_async(
                self.controller.cancel_pending,
                lambda _result: self.refresh(), None, invoice["id"],
            )

    def _confirm_pending(self) -> None:
        invoice = self._selected()
        if not invoice or invoice.get("status") != "PENDING":
            return
        answer = QMessageBox.question(
            self, "Xác nhận thanh toán",
            "Chỉ xác nhận sau khi đã kiểm tra tiền vào tài khoản ngân hàng.\n\n"
            f"Xác nhận hóa đơn {invoice['invoice_no']} đã được thanh toán?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        def confirmed(result: dict) -> None:
            self.refresh()
            print_answer = QMessageBox.question(
                self, "Thanh toán thành công",
                f"Hóa đơn {result['invoice_no']} đã được xác nhận. Bạn có muốn in hóa đơn PDF không?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
            )
            if print_answer == QMessageBox.Yes:
                self.run_async(
                    self.controller.detail,
                    lambda detail: save_receipt_pdf(self, detail),
                    None, result["id"],
                )

        self.run_async(self.controller.confirm_pending, confirmed, None, invoice["id"])

