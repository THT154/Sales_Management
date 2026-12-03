"""Payment confirmation dialog for staff-assisted personal QR transfers."""
from __future__ import annotations

import os
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from .base_page import money


class PaymentDialog(QDialog):
    def __init__(self, invoice: dict, parent=None) -> None:
        super().__init__(parent)
        self.invoice = invoice
        self.setWindowTitle("Xác nhận thanh toán")
        self.setWindowIcon(AppIcons.app_logo(32))
        self.setMinimumWidth(430)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Khách thanh toán bằng QR")
        title.setObjectName("paymentDialogTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        invoice_label = QLabel(f"Hóa đơn {invoice['invoice_no']}")
        invoice_label.setObjectName("paymentDialogMeta")
        invoice_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(invoice_label)

        amount = QLabel(money(invoice["total"]))
        amount.setObjectName("paymentDialogAmount")
        amount.setAlignment(Qt.AlignCenter)
        layout.addWidget(amount)

        self.qr = QLabel()
        self.qr.setObjectName("paymentQrImage")
        self.qr.setAlignment(Qt.AlignCenter)
        self.qr.setFixedSize(240, 240)
        project_root = Path(__file__).resolve().parents[3]
        configured_path = os.getenv("PAYMENT_QR_IMAGE", "client/resources/payment_qr.png")
        qr_path = Path(configured_path).expanduser()
        if not qr_path.is_absolute():
            qr_path = project_root / qr_path
        pixmap = QPixmap(str(qr_path))
        if not pixmap.isNull():
            self.qr.setPixmap(pixmap.scaled(224, 224, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            layout.addWidget(self.qr, 0, Qt.AlignCenter)
        else:
            self.qr.setText("Chưa cấu hình ảnh QR cá nhân\n\nĐặt PAYMENT_QR_IMAGE trong .env")
            self.qr.setWordWrap(True)
            layout.addWidget(self.qr, 0, Qt.AlignCenter)

        instruction = QLabel(
            "Đây là QR tài khoản cá nhân. Nếu mã không gắn sẵn số tiền, hướng dẫn khách "
            "nhập đúng số tiền và nội dung chuyển khoản bên dưới. Chỉ xác nhận sau khi "
            "đã kiểm tra tiền vào ứng dụng ngân hàng của cửa hàng."
        )
        instruction.setObjectName("paymentDialogInstruction")
        instruction.setWordWrap(True)
        instruction.setAlignment(Qt.AlignCenter)
        layout.addWidget(instruction)

        memo = QLabel(f"Nội dung chuyển khoản: {invoice['invoice_no']}")
        memo.setObjectName("paymentDialogMemo")
        memo.setAlignment(Qt.AlignCenter)
        memo.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(memo)

        self.reference = QLineEdit()
        self.reference.setPlaceholderText("Mã giao dịch ngân hàng (không bắt buộc)")
        layout.addWidget(self.reference)

        actions = QHBoxLayout()
        cancel = QPushButton("Hủy giao dịch")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(self._confirm_cancel)
        actions.addWidget(cancel)
        confirm = QPushButton("Xác nhận đã nhận tiền")
        confirm.setIcon(AppIcons.named("check", color=Colors.WHITE))
        confirm.setProperty("variant", "success")
        confirm.clicked.connect(self.accept)
        actions.addWidget(confirm, 1)
        layout.addLayout(actions)

    def payment_reference(self) -> str | None:
        value = self.reference.text().strip()
        return value or None

    def _confirm_cancel(self) -> None:
        answer = QMessageBox.question(
            self, "Hủy giao dịch chờ",
            "Chỉ hủy nếu khách chưa chuyển tiền. Hệ thống sẽ trả hàng đã giữ về tồn kho.\n\n"
            "Bạn xác nhận hủy giao dịch?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.reject()
