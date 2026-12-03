"""BaseFormDialog — lớp cha cho các popup Thêm/Sửa.

Cung cấp:
- Layout QFormLayout chuẩn với nút Lưu / Hủy
- Cơ chế validate: subclass override ``validate()`` để kiểm tra dữ liệu
  trước khi accept; trả về chuỗi lỗi hoặc None nếu hợp lệ.
- Helper ``add_field()`` để thêm hàng label+widget một dòng.
"""
from __future__ import annotations

from PyQt5.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons


class BaseFormDialog(QDialog):
    """Reusable form dialog with Save/Cancel buttons and validation support.

    Usage::

        class ProductDialog(BaseFormDialog):
            def __init__(self, parent, product=None):
                super().__init__(parent, title="Thông tin sản phẩm")
                self.name = self.add_field("Tên sản phẩm", QLineEdit())
                self.sku  = self.add_field("Mã SKU", QLineEdit())
                self._populate(product)
                self._finish()          # adds Save/Cancel row

            def validate(self):
                if not self.name.text().strip():
                    return "Tên sản phẩm không được để trống"
                return None

            def get_data(self):
                return {"name": self.name.text().strip(), ...}

    After ``dialog.exec_() == QDialog.Accepted`` the caller reads
    ``dialog.get_data()``.
    """

    def __init__(self, parent=None, title: str = "Thông tin") -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(420)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Form area
        form_widget = QWidget()
        self._form = QFormLayout(form_widget)
        self._form.setContentsMargins(24, 20, 24, 12)
        self._form.setSpacing(12)
        self._form.setLabelAlignment(Qt.AlignRight)
        outer.addWidget(form_widget, 1)

        # Error label (hidden until validate() returns a string)
        self._error_label = QLabel("")
        self._error_label.setObjectName("loginError")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        outer.addWidget(self._error_label)

        # Button row (added by _finish())
        self._btn_row: QHBoxLayout | None = None

    # ------------------------------------------------------------------
    # Building helpers
    # ------------------------------------------------------------------

    def add_field(self, label: str, widget) -> any:
        """Add a label+widget row to the form and return the widget."""
        self._form.addRow(label, widget)
        return widget

    def _finish(self) -> None:
        """Call at the end of __init__ to append Save/Cancel buttons."""
        from PyQt5.QtCore import Qt
        row = QHBoxLayout()
        row.setContentsMargins(24, 8, 24, 20)
        row.setSpacing(8)
        row.addStretch()

        cancel = QPushButton("Hủy")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)

        save = QPushButton("Lưu thay đổi")
        save.setIcon(AppIcons.named("plus", color=Colors.WHITE))
        save.clicked.connect(self._on_save)
        row.addWidget(save)

        self.layout().addLayout(row)

    # ------------------------------------------------------------------
    # Template method
    # ------------------------------------------------------------------

    def validate(self) -> str | None:
        """Return an error message string, or None if data is valid.

        Override in subclasses to add field-level validation.
        """
        return None

    def get_data(self) -> dict:
        """Return the form values as a dict.  Override in subclasses."""
        return {}

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _on_save(self) -> None:
        error = self.validate()
        if error:
            self._error_label.setText(error)
            self._error_label.show()
        else:
            self._error_label.hide()
            self.accept()


# Fix missing Qt import inside the class method
from PyQt5.QtCore import Qt  # noqa: E402 (keep at module level for clarity)
