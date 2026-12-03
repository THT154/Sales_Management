"""Manager interface for creating, tracking and closing voucher campaigns."""
from __future__ import annotations

from datetime import datetime
import re

from PyQt5.QtCore import Qt, QDateTime, QLocale
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView, QAbstractSpinBox, QCheckBox, QComboBox, QDateTimeEdit,
    QDialog, QDoubleSpinBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidgetItem, QVBoxLayout,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import BasePage, money


def _enable_live_grouping(field) -> None:
    """Insert the locale's thousands separator while the user types."""
    edit = field.lineEdit()

    def reformat(text: str) -> None:
        locale = field.locale()
        group = locale.groupSeparator()
        decimal = locale.decimalPoint()
        suffix = field.suffix()
        has_suffix = bool(suffix and text.endswith(suffix))
        raw = text[:-len(suffix)].rstrip() if has_suffix else text
        cursor = edit.cursorPosition()
        prefix = raw[:cursor]

        def grouped(value: str) -> str:
            value = value.replace(group, "") if group else value
            if decimal and decimal in value:
                integer, fraction = value.split(decimal, 1)
                has_decimal = True
            else:
                integer, fraction, has_decimal = value, "", False
            integer = "".join(ch for ch in integer if ch.isdigit())
            fraction = "".join(ch for ch in fraction if ch.isdigit())
            if not integer and not fraction:
                return ""
            if group and integer:
                chunks = []
                while integer:
                    chunks.append(integer[-3:])
                    integer = integer[:-3]
                integer = group.join(reversed(chunks))
            return integer + (decimal + fraction if has_decimal else "")

        formatted = grouped(raw)
        prefix_formatted = grouped(prefix)
        new_text = formatted + (suffix if has_suffix else "")
        if new_text != text:
            edit.setText(new_text)
            edit.setCursorPosition(len(prefix_formatted))

    edit.textEdited.connect(reformat)


class PromotionPage(BasePage):
    def __init__(self, controller, is_manager: bool = False) -> None:
        super().__init__(controller)
        self.is_manager = is_manager
        self.rows: list[dict] = []

        heading = QHBoxLayout()
        title_block = QVBoxLayout()
        title = QLabel("Khuyến mãi")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Tạo mã voucher, theo dõi lượt dùng và chủ động kết thúc chương trình")
        subtitle.setObjectName("pageSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        heading.addLayout(title_block, 1)
        self.add_button = QPushButton("Tạo voucher")
        self.add_button.setIcon(AppIcons.named("plus", color=Colors.WHITE))
        self.add_button.clicked.connect(self._create)
        heading.addWidget(self.add_button)
        self.layout.addLayout(heading)

        tools = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm theo mã hoặc tên chương trình")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(AppIcons.named("search"), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self._filter)
        tools.addWidget(self.search, 1)
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Tất cả trạng thái", "Đang áp dụng", "Sắp bắt đầu", "Đã kết thúc", "Đã đóng", "Hết lượt"])
        self.status_filter.currentIndexChanged.connect(self._filter)
        tools.addWidget(self.status_filter)
        self.close_button = QPushButton("Đóng khuyến mãi")
        self.close_button.setProperty("variant", "danger")
        self.close_button.setIcon(AppIcons.named("close", color=Colors.WHITE))
        self.close_button.setEnabled(False)
        self.close_button.clicked.connect(self._close_selected)
        tools.addWidget(self.close_button)
        self.layout.addLayout(tools)

        self.table_widget = self.table([
            "Mã voucher", "Chương trình", "Ưu đãi", "Điều kiện",
            "Thời hạn", "Lượt dùng", "Trạng thái",
        ])
        self.table_widget.setObjectName("promotionTable")
        self.table_widget.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        header = self.table_widget.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for column in (2, 3, 4, 5, 6):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.table_widget.setColumnWidth(2, 105)
        self.table_widget.setColumnWidth(3, 120)
        self.table_widget.setColumnWidth(4, 170)
        self.table_widget.setColumnWidth(5, 90)
        self.table_widget.setColumnWidth(6, 110)
        self.table_widget.itemSelectionChanged.connect(self._sync_actions)
        self.layout.addWidget(self.table_widget, 1)

    def refresh(self) -> None:
        self.run_async(self._fetch, self._on_data)

    def _fetch(self) -> dict:
        return {"vouchers": self.controller.list()}

    def _on_data(self, data: dict) -> None:
        self.rows = data.get("vouchers", [])
        self._filter()

    @staticmethod
    def _status(voucher: dict, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if not voucher.get("active"):
            return "Đã đóng"
        if voucher.get("usage_limit") is not None and (
            int(voucher.get("used_count", 0)) + int(voucher.get("reserved_count", 0))
        ) >= int(voucher["usage_limit"]):
            return "Hết lượt"
        try:
            start = datetime.fromisoformat(voucher["starts_at"])
            end = datetime.fromisoformat(voucher["ends_at"]) if voucher.get("ends_at") else None
        except (KeyError, TypeError, ValueError):
            return "Không xác định"
        if start > now:
            return "Sắp bắt đầu"
        if end and end < now:
            return "Đã kết thúc"
        return "Đang áp dụng"

    @staticmethod
    def _discount_text(voucher: dict) -> str:
        if voucher.get("discount_type") == "PERCENT":
            result = f"{float(voucher.get('value', 0)):g}%"
            cap = voucher.get("max_discount")
            return result + (f" · tối đa {money(cap)}" if cap else "")
        return money(voucher.get("value", 0))

    @staticmethod
    def _date_text(value: str | None) -> str:
        if not value:
            return "Không giới hạn"
        try:
            return datetime.fromisoformat(value).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            return value

    def _filter(self, *_args) -> None:
        query = self.search.text().strip().casefold()
        mode = self.status_filter.currentText()
        self.table_widget.setRowCount(0)
        for voucher in self.rows:
            status = self._status(voucher)
            if query and query not in (voucher.get("code", "") + " " + voucher.get("name", "")).casefold():
                continue
            if mode != "Tất cả trạng thái" and mode != status:
                continue
            row = self.table_widget.rowCount()
            self.table_widget.insertRow(row)
            limit = voucher.get("usage_limit")
            cells = [
                voucher.get("code", ""), voucher.get("name", ""),
                self._discount_text(voucher),
                f"Từ {money(voucher.get('min_subtotal', 0))}",
                f"{self._date_text(voucher.get('starts_at'))} → {self._date_text(voucher.get('ends_at'))}",
                (
                    f"{int(voucher.get('used_count', 0))}"
                    + (f" (+{int(voucher.get('reserved_count', 0))} chờ)" if voucher.get("reserved_count") else "")
                    + f" / {limit if limit is not None else '∞'}"
                ),
                status,
            ]
            for column, value in enumerate(cells):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.UserRole, voucher)
                if column == 6:
                    color = Colors.SUCCESS if status == "Đang áp dụng" else Colors.TEXT_MUTED
                    if status == "Hết lượt":
                        color = Colors.WARNING
                    self.style_status_item(item, status, color)
                self.table_widget.setItem(row, column, item)
        self._sync_actions()

    def _selected(self) -> dict | None:
        row = self.table_widget.currentRow()
        item = self.table_widget.item(row, 0) if row >= 0 else None
        return item.data(Qt.UserRole) if item else None

    def _sync_actions(self) -> None:
        voucher = self._selected()
        self.close_button.setEnabled(bool(voucher and voucher.get("active")))

    def _create(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Tạo chương trình khuyến mãi")
        dialog.setMinimumWidth(520)
        form = QFormLayout(dialog)
        form.setContentsMargins(22, 20, 22, 20)
        form.setSpacing(10)

        code = QLineEdit()
        code.setMaxLength(40)
        code.setPlaceholderText("Ví dụ: MOCNHIEN10")
        name = QLineEdit()
        name.setMaxLength(120)
        name.setPlaceholderText("Tên chương trình")
        kind = QComboBox()
        kind.addItem("Giảm theo phần trăm", "PERCENT")
        kind.addItem("Giảm số tiền cố định", "FIXED")

        def number_field(maximum: float, step: float, decimals: int = 0) -> QDoubleSpinBox:
            field = QDoubleSpinBox()
            field.setLocale(QLocale(QLocale.English, QLocale.UnitedStates))
            field.setRange(0, maximum)
            field.setDecimals(decimals)
            field.setSingleStep(step)
            field.setGroupSeparatorShown(True)
            field.setButtonSymbols(QAbstractSpinBox.NoButtons)
            _enable_live_grouping(field)
            return field

        value = number_field(100, 1, 1)
        value.setMinimum(0.1)
        minimum = number_field(999_999_999, 1000)
        cap = number_field(999_999_999, 1000)
        value_label = QLabel("Mức giảm (%)")

        def update_discount_unit() -> None:
            is_percent = kind.currentData() == "PERCENT"
            maximum = 100 if is_percent else 999_999_999
            value.setLocale(
                QLocale(QLocale.English, QLocale.UnitedStates)
                if is_percent else QLocale("vi_VN")
            )
            value.setDecimals(1 if is_percent else 0)
            value.setRange(0.1 if is_percent else 1, maximum)
            if value.value() > maximum:
                value.setValue(0.1 if is_percent else 1)
            value.setSuffix(" %" if is_percent else " ₫")
            value_label.setText("Mức giảm (%)" if is_percent else "Mức giảm (₫)")

        kind.currentIndexChanged.connect(update_discount_unit)
        update_discount_unit()
        minimum.setLocale(QLocale("vi_VN"))
        cap.setLocale(QLocale("vi_VN"))
        minimum.setSuffix(" ₫")
        cap.setSuffix(" ₫")

        starts = QDateTimeEdit(QDateTime.currentDateTime())
        starts.setCalendarPopup(True)
        starts.setDisplayFormat("dd/MM/yyyy HH:mm")
        ends = QDateTimeEdit(QDateTime.currentDateTime().addDays(30))
        ends.setCalendarPopup(True)
        ends.setDisplayFormat("dd/MM/yyyy HH:mm")
        no_end = QCheckBox("Không đặt ngày kết thúc")
        no_end.toggled.connect(lambda checked: ends.setDisabled(checked))
        usage = QSpinBox()
        usage.setLocale(QLocale("vi_VN"))
        usage.setRange(0, 10_000_000)
        usage.setGroupSeparatorShown(True)
        usage.setButtonSymbols(QAbstractSpinBox.NoButtons)
        _enable_live_grouping(usage)
        usage.setValue(0)

        form.addRow("Mã voucher", code)
        form.addRow("Tên chương trình", name)
        form.addRow("Loại ưu đãi", kind)
        form.addRow(value_label, value)
        form.addRow("Đơn hàng tối thiểu (₫)", minimum)
        form.addRow("Giảm tối đa (₫, 0 = không giới hạn)", cap)
        form.addRow("Bắt đầu", starts)
        form.addRow("Kết thúc", ends)
        form.addRow("", no_end)
        form.addRow("Số lượt tối đa (0 = không giới hạn)", usage)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Hủy")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(dialog.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Tạo voucher")
        save.setIcon(AppIcons.named("check", color=Colors.WHITE))

        def validate_and_accept() -> None:
            if len(code.text().strip()) < 2 or len(name.text().strip()) < 2:
                QMessageBox.warning(dialog, "Thiếu thông tin", "Nhập mã voucher và tên chương trình hợp lệ.")
                return
            for field, field_name in (
                (value, "Mức giảm"), (minimum, "Đơn hàng tối thiểu"),
                (cap, "Giảm tối đa"), (usage, "Số lượt tối đa"),
            ):
                raw = field.lineEdit().text().strip()
                suffix = field.suffix().strip()
                if suffix and raw.endswith(suffix):
                    raw = raw[:-len(suffix)].strip()
                locale = field.locale()
                group_separator = locale.groupSeparator()
                decimal_point = locale.decimalPoint()
                if group_separator:
                    raw = raw.replace(group_separator, "")
                if decimal_point != ".":
                    raw = raw.replace(decimal_point, ".")
                if not re.fullmatch(r"\d+(?:\.\d+)?", raw):
                    unit_hint = " số và không nhập ký hiệu ₫." if kind.currentData() == "PERCENT" and field is value else " số, không nhập ký hiệu đơn vị hoặc chữ."
                    QMessageBox.warning(dialog, "Giá trị không hợp lệ", f"{field_name} phải là{unit_hint}")
                    field.setFocus()
                    return
                numeric_value = float(raw)
                if numeric_value < field.minimum() or numeric_value > field.maximum():
                    QMessageBox.warning(
                        dialog, "Giá trị ngoài giới hạn",
                        f"{field_name} phải nằm trong khoảng {field.minimum():g} đến {field.maximum():g}.",
                    )
                    field.setFocus()
                    return
            if kind.currentData() == "PERCENT" and value.value() > 100:
                QMessageBox.warning(dialog, "Phần trăm không hợp lệ", "Mức giảm theo phần trăm không được vượt quá 100%.")
                value.setFocus()
                return
            if not no_end.isChecked() and ends.dateTime() <= starts.dateTime():
                QMessageBox.warning(dialog, "Thời hạn không hợp lệ", "Thời điểm kết thúc phải sau thời điểm bắt đầu.")
                return
            dialog.accept()

        save.clicked.connect(validate_and_accept)
        buttons.addWidget(save)
        form.addRow(buttons)

        if dialog.exec_() != QDialog.Accepted:
            return
        data = {
            "code": code.text().strip().upper(), "name": name.text().strip(),
            "discount_type": kind.currentData(), "value": value.value(),
            "min_subtotal": minimum.value(),
            "max_discount": cap.value() if kind.currentData() == "PERCENT" and cap.value() > 0 else None,
            "starts_at": starts.dateTime().toString(Qt.ISODate),
            "ends_at": None if no_end.isChecked() else ends.dateTime().toString(Qt.ISODate),
            "usage_limit": usage.value() or None,
            "customer_id": None,
        }
        self.run_async(self.controller.create, self._on_created, None, data)

    def _on_created(self, _result) -> None:
        self.refresh()

    def _close_selected(self) -> None:
        voucher = self._selected()
        if not voucher or not voucher.get("active"):
            return
        answer = QMessageBox.question(
            self, "Kết thúc khuyến mãi",
            f"Đóng mã {voucher['code']} ngay bây giờ? Mã sẽ không thể áp dụng cho các đơn hàng mới.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.run_async(self.controller.close, lambda _result: self.refresh(), None, voucher["code"])
