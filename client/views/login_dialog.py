"""LoginDialog — màn hình đăng nhập split-panel brand/form."""
from __future__ import annotations

from pathlib import Path
from dataclasses import replace

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtWidgets import (
    QCheckBox, QDialog, QFrame, QGraphicsDropShadowEffect,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ..styles.colors import Colors
from ..styles.icons import AppIcons

# Path to the brand artwork image (PNG/JPG placed in client/resources/).
_ARTWORK_PATH = Path(__file__).resolve().parent.parent / "resources" / "saleshub_login_left.png"


class LoginDialog(QDialog):
    """Split-panel login dialog: left brand artwork, right credential form."""

    def __init__(self, auth_controller) -> None:
        super().__init__()
        self.auth_controller = auth_controller
        self.user = None

        self.setWindowTitle("Đăng nhập · SalesHub")
        self.setWindowIcon(AppIcons.app_logo(64))
        self.resize(1160, 650)
        self.setMinimumSize(1040, 600)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Left: brand panel ─────────────────────────────────────
        brand_panel = QFrame()
        brand_panel.setObjectName("loginBrandPanel")
        brand_panel.setFixedWidth(490)
        left = QVBoxLayout(brand_panel)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(0)

        # Artwork: scale the image to fill the panel keeping aspect ratio.
        artwork = QLabel()
        artwork.setAlignment(Qt.AlignCenter)
        artwork.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        artwork.setScaledContents(True)
        if _ARTWORK_PATH.is_file():
            artwork.setPixmap(QPixmap(str(_ARTWORK_PATH)))
        else:
            # Fallback: solid navy background with app logo centred
            artwork.setStyleSheet(f"background:{Colors.NAVY};")
            logo = QLabel(artwork)
            logo.setPixmap(AppIcons.app_logo(96).pixmap(96, 96))
            logo.setAlignment(Qt.AlignCenter)
        left.addWidget(artwork)
        outer.addWidget(brand_panel)

        # ── Right: form panel ─────────────────────────────────────
        right = QWidget()
        right.setObjectName("loginRightPanel")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(48, 32, 48, 24)
        right_layout.addStretch(1)

        card = QFrame()
        card.setObjectName("loginCard")
        card.setMinimumWidth(460)
        card.setMaximumWidth(500)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(13, 46, 96, 45))
        card.setGraphicsEffect(shadow)

        form = QVBoxLayout(card)
        form.setContentsMargins(28, 26, 28, 26)
        form.setSpacing(12)

        title = QLabel("ĐĂNG NHẬP")
        title.setObjectName("loginTitle")
        title.setAlignment(Qt.AlignCenter)
        form.addWidget(title)

        subtitle = QLabel("Vui lòng đăng nhập để tiếp tục")
        subtitle.setObjectName("loginSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        form.addWidget(subtitle)

        form.addSpacing(7)
        form.addWidget(QLabel("Tên đăng nhập / Email"))

        self.username = QLineEdit()
        self.username.setObjectName("loginInput")
        self.username.setPlaceholderText("Tên đăng nhập / Email")
        self.username.addAction(AppIcons.user(), QLineEdit.LeadingPosition)
        saved = self.auth_controller.remembered_username
        self.username.setText(saved)
        form.addWidget(self.username)

        form.addWidget(QLabel("Mật khẩu"))

        self.password = QLineEdit()
        self.password.setObjectName("loginInput")
        self.password.setPlaceholderText("Mật khẩu")
        self.password.setEchoMode(QLineEdit.Password)
        self.password.addAction(AppIcons.lock(), QLineEdit.LeadingPosition)
        self._toggle_action = self.password.addAction(AppIcons.eye_off(), QLineEdit.TrailingPosition)
        self._toggle_action.triggered.connect(self._toggle_password)
        self.password.returnPressed.connect(self._submit)
        form.addWidget(self.password)

        self.remember = QCheckBox("Ghi nhớ tên đăng nhập")
        self.remember.setChecked(bool(saved))
        form.addWidget(self.remember)

        self.error_label = QLabel("")
        self.error_label.setObjectName("loginError")
        self.error_label.setWordWrap(True)
        form.addWidget(self.error_label)

        submit_btn = QPushButton("Đăng nhập")
        submit_btn.setObjectName("loginSubmit")
        submit_btn.clicked.connect(self._submit)
        form.addWidget(submit_btn)

        right_layout.addWidget(card, 0, Qt.AlignHCenter)
        right_layout.addStretch(1)

        version = QLabel("Phiên bản 1.0.0")
        version.setObjectName("loginVersion")
        version.setAlignment(Qt.AlignRight)
        right_layout.addWidget(version)

        outer.addWidget(right, 1)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _toggle_password(self) -> None:
        visible = self.password.echoMode() == QLineEdit.Password
        self.password.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)
        self._toggle_action.setIcon(AppIcons.eye() if visible else AppIcons.eye_off())

    def _submit(self) -> None:
        self.error_label.clear()
        try:
            self.user = self.auth_controller.login(
                self.username.text(), self.password.text(), self.remember.isChecked()
            )
            if self.user.must_change_password:
                if not self._force_password_change(self.password.text()):
                    self.user = None
                    return
                self.user = replace(self.user, must_change_password=False)
            self.accept()
        except Exception as e:
            self.error_label.setText(str(e))

    def _force_password_change(self, current_password: str) -> bool:
        while True:
            dialog = QDialog(self)
            dialog.setWindowTitle("Đổi mật khẩu tạm")
            dialog.setModal(True)
            form = QFormLayout(dialog)
            form.setContentsMargins(22, 20, 22, 20)
            form.setSpacing(12)
            form.addRow(QLabel(
                "Đây là mật khẩu tạm. Hãy tạo mật khẩu mới để tiếp tục sử dụng SalesHub."
            ))
            new_password = QLineEdit()
            new_password.setEchoMode(QLineEdit.Password)
            confirm_password = QLineEdit()
            confirm_password.setEchoMode(QLineEdit.Password)
            form.addRow("Mật khẩu mới (tối thiểu 5 ký tự)", new_password)
            form.addRow("Nhập lại mật khẩu", confirm_password)

            actions = QHBoxLayout()
            actions.addStretch()
            submit = QPushButton("Cập nhật mật khẩu")
            submit.clicked.connect(dialog.accept)
            actions.addWidget(submit)
            form.addRow(actions)
            if dialog.exec_() != QDialog.Accepted:
                return False

            if len(new_password.text()) < 5:
                QMessageBox.warning(self, "Mật khẩu quá ngắn", "Mật khẩu mới cần ít nhất 5 ký tự.")
                continue
            if new_password.text() != confirm_password.text():
                QMessageBox.warning(self, "Mật khẩu không khớp", "Hai mật khẩu mới chưa giống nhau.")
                continue
            try:
                self.auth_controller.change_password(current_password, new_password.text())
                return True
            except Exception as exc:
                QMessageBox.warning(self, "Không đổi được mật khẩu", str(exc))
