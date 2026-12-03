"""Staff account management for store managers and administrators."""
from __future__ import annotations

import re

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidgetItem, QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import BasePage

ROLE_LABELS = {
    "ADMIN": "Quản trị viên",
    "MANAGER": "Quản lý cửa hàng",
    "EMPLOYEE": "Nhân viên",
    "CASHIER": "Thu ngân",
    "SERVICE": "Phục vụ",
    "BARISTA": "Pha chế",
    "INVENTORY": "Nhân viên kho",
}
ROLE_OPTIONS = [
    ("Thu ngân", "CASHIER"),
    ("Phục vụ", "SERVICE"),
    ("Pha chế", "BARISTA"),
    ("Nhân viên kho", "INVENTORY"),
    ("Nhân viên", "EMPLOYEE"),
    ("Quản lý cửa hàng", "MANAGER"),
]


class UserPage(BasePage):
    def __init__(self, controller, is_admin: bool = False, current_user_id: int | None = None) -> None:
        super().__init__(controller)
        self.is_admin = is_admin
        self.current_user_id = current_user_id
        self.rows: list[dict] = []
        self.heading("Tài khoản nhân viên", "Quản lý thông tin liên hệ, chức vụ và mật khẩu nhân viên")

        actions = QHBoxLayout()
        actions.addStretch()
        self.add_button = QPushButton("Tạo tài khoản")
        self.add_button.setIcon(AppIcons.named("plus", color=Colors.WHITE))
        self.add_button.clicked.connect(self._add)
        actions.addWidget(self.add_button)
        self.edit_button = QPushButton("Sửa thông tin")
        self.edit_button.setIcon(AppIcons.named("edit"))
        self.edit_button.setProperty("variant", "secondary")
        self.edit_button.clicked.connect(self._edit)
        actions.addWidget(self.edit_button)
        self.reset_button = QPushButton("Đặt lại mật khẩu")
        self.reset_button.setIcon(AppIcons.named("lock"))
        self.reset_button.setProperty("variant", "secondary")
        self.reset_button.clicked.connect(self._reset_password)
        actions.addWidget(self.reset_button)
        self.layout.addLayout(actions)

        self.t = self.table(["Tên đăng nhập", "Họ tên", "Số điện thoại", "Email", "Chức vụ", "Trạng thái"])
        self.t.setObjectName("userTable")
        self.t.itemSelectionChanged.connect(self._sync_actions)
        self.layout.addWidget(self.t, 1)
        self._sync_actions()

    def refresh(self) -> None:
        self.run_async(self.controller.list, self._show_users)

    def _show_users(self, rows: list[dict]) -> None:
        self.rows = rows
        self.t.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [
                row.get("username", ""), row.get("full_name", ""),
                row.get("phone", "") or "—", row.get("email", "") or "—",
                ROLE_LABELS.get(row.get("role", ""), row.get("role", "")),
                "Đang hoạt động" if row.get("active") else "Đã khóa",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.UserRole, row)
                elif column == 5:
                    self.style_status_item(
                        item, value,
                        Colors.SUCCESS if row.get("active") else Colors.DANGER,
                    )
                self.t.setItem(index, column, item)
        self._sync_actions()

    def _selected(self) -> dict | None:
        selected = self.t.selectionModel().selectedRows()
        row = selected[0].row() if selected else -1
        item = self.t.item(row, 0) if row >= 0 else None
        return item.data(Qt.UserRole) if item else None

    def _sync_actions(self) -> None:
        user = self._selected()
        allowed = bool(user and (self.is_admin or user.get("role") != "MANAGER"))
        self.edit_button.setEnabled(allowed)
        self.reset_button.setEnabled(allowed and user.get("id") != self.current_user_id)

    def _role_items(self, combo: QComboBox, selected: str | None = None) -> None:
        for label, role in ROLE_OPTIONS:
            if role == "MANAGER" and not self.is_admin:
                continue
            combo.addItem(label, role)
        if selected:
            index = combo.findData(selected)
            if index >= 0:
                combo.setCurrentIndex(index)

    def _account_dialog(self, user: dict | None = None) -> dict | None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Sửa hồ sơ nhân viên" if user else "Tạo tài khoản nhân viên")
        dialog.setMinimumWidth(460)
        form = QFormLayout(dialog)
        form.setContentsMargins(22, 20, 22, 20)
        form.setSpacing(10)

        username = QLineEdit(str((user or {}).get("username", "")))
        username.setMaxLength(64)
        username.setEnabled(user is None)
        full_name = QLineEdit(str((user or {}).get("full_name", "")))
        full_name.setMaxLength(120)
        phone = QLineEdit(str((user or {}).get("phone", "")))
        phone.setMaxLength(24)
        phone.setPlaceholderText("Ví dụ: 0901234567")
        email = QLineEdit(str((user or {}).get("email", "")))
        email.setMaxLength(160)
        email.setPlaceholderText("name@example.com")
        role = QComboBox()
        self._role_items(role, (user or {}).get("role"))
        form.addRow("Tên đăng nhập", username)
        form.addRow("Họ và tên", full_name)
        form.addRow("Số điện thoại", phone)
        form.addRow("Email", email)
        form.addRow("Chức vụ", role)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Hủy")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(dialog.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Lưu thông tin" if user else "Tạo tài khoản")
        save.setIcon(AppIcons.named("check", color=Colors.WHITE))

        def accept_valid() -> None:
            if len(username.text().strip()) < 3 or len(full_name.text().strip()) < 2:
                QMessageBox.warning(dialog, "Thiếu thông tin", "Tên đăng nhập cần ít nhất 3 ký tự và họ tên ít nhất 2 ký tự.")
                return
            if email.text().strip() and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.text().strip()):
                QMessageBox.warning(dialog, "Email không hợp lệ", "Kiểm tra lại định dạng email.")
                email.setFocus()
                return
            dialog.accept()

        save.clicked.connect(accept_valid)
        buttons.addWidget(save)
        form.addRow(buttons)
        if dialog.exec_() != QDialog.Accepted:
            return None

        data = {
            "full_name": full_name.text().strip(),
            "phone": phone.text().strip() or None,
            "email": email.text().strip() or None,
            "role": role.currentData(),
        }
        if user is None:
            data["username"] = username.text().strip()
        return data

    def _add(self) -> None:
        data = self._account_dialog()
        if data:
            def created(result: dict) -> None:
                self._show_temporary_password(data["username"], result["temporary_password"])
                self.refresh()

            self.run_async(self.controller.create, created, None, data)

    def _edit(self) -> None:
        user = self._selected()
        if not user:
            return
        data = self._account_dialog(user)
        if data:
            self.run_async(self.controller.update, lambda _result: self.refresh(), None, user["id"], data)

    def _reset_password(self) -> None:
        user = self._selected()
        if not user:
            return
        answer = QMessageBox.question(
            self, "Đặt lại mật khẩu",
            f"Tạo mật khẩu tạm mới cho {user['username']}? Nhân viên sẽ phải đổi mật khẩu khi đăng nhập.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        def reset_done(result: dict) -> None:
            self._show_temporary_password(user["username"], result["temporary_password"])

        self.run_async(
            self.controller.reset_password,
            reset_done, None, user["id"],
        )

    def _show_temporary_password(self, username: str, password: str) -> None:
        message = QMessageBox(self)
        message.setIcon(QMessageBox.Information)
        message.setWindowTitle("Mật khẩu tạm")
        message.setText(f"Tài khoản: {username}\nMật khẩu tạm: {password}")
        message.setInformativeText(
            "Hãy gửi mật khẩu này trực tiếp cho nhân viên. Mật khẩu chỉ hiển thị lần này; "
            "nhân viên phải đổi ngay sau khi đăng nhập."
        )
        message.setTextInteractionFlags(Qt.TextSelectableByMouse)
        message.exec_()
