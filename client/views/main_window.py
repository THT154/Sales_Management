"""MainWindow — QMainWindow với sidebar navigation và QStackedWidget."""
from __future__ import annotations

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from ..models.entities import SessionUser
from ..styles.colors import Colors
from ..styles.icons import AppIcons
from .components.base_page import notify_error
from .pages import (
    DashboardPage, CustomerPage, InventoryPage, InvoicePage,
    ProductPage, ReportPage, SalesPage, UserPage,
    PromotionPage,
)


class MainWindow(QMainWindow):
    """Application shell: sidebar + stacked content area.

    Navigation buttons are built from a declarative spec list so adding
    a new page only requires one new tuple — no other changes needed.
    """

    def __init__(self, controllers, user) -> None:
        super().__init__()
        self.controllers = controllers
        self.setWindowIcon(AppIcons.app_logo(64))
        if not isinstance(user, SessionUser):
            user = SessionUser.from_payload(user)
        self.user = user
        self.setWindowTitle("SalesHub · Quản lý bán hàng")
        self.resize(1360, 820)
        self.setMinimumSize(1120, 680)

        # ── Root layout ───────────────────────────────────────────
        root = QWidget()
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.setCentralWidget(root)

        # ── Sidebar ───────────────────────────────────────────────
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(235)
        sl = QVBoxLayout(side)

        brand_row = QWidget()
        brand_row.setObjectName("sideBrandRow")
        bl = QHBoxLayout(brand_row)
        bl.setContentsMargins(3, 8, 3, 8)
        bl.setSpacing(8)
        logo_lbl = QLabel()
        logo_lbl.setObjectName("sideBrandLogo")
        logo_lbl.setFixedSize(34, 34)
        logo_lbl.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        logo_lbl.setPixmap(AppIcons.app_logo(34).pixmap(34, 34))
        bl.addWidget(logo_lbl, 0, Qt.AlignVCenter)
        brand_lbl = QLabel("SalesHub")
        brand_lbl.setObjectName("sideBrand")
        bl.addWidget(brand_lbl, 0, Qt.AlignVCenter)
        sl.addWidget(brand_row)

        role_names = {
            "ADMIN": "Quản trị viên",
            "MANAGER": "Quản lý cửa hàng",
            "CASHIER": "Thu ngân",
            "SERVICE": "Phục vụ",
            "BARISTA": "Pha chế",
            "INVENTORY": "Nhân viên kho",
            "EMPLOYEE": "Nhân viên",
        }
        identity = QLabel(f"{user.full_name}  ·  {role_names.get(user.role, user.role)}")
        identity.setObjectName("sideIdentity")
        sl.addWidget(identity)

        # ── Stack ─────────────────────────────────────────────────
        self.stack = QStackedWidget()
        outer.addWidget(side)
        outer.addWidget(self.stack, 1)

        # ── Navigation spec ───────────────────────────────────────
        # (label, page_instance, visible, icon_name)
        is_manager = user.role in ("ADMIN", "MANAGER")
        specs = [
            ("VẬN HÀNH", "Tổng quan", DashboardPage(controllers.dashboard), True, "dashboard"),
            ("VẬN HÀNH", "Bán hàng (POS)", SalesPage(controllers.sales), True, "cart"),
            ("VẬN HÀNH", "Hóa đơn", InvoicePage(controllers.invoices, user), True, "receipt"),
            ("QUẢN LÝ", "Sản phẩm", ProductPage(controllers.products, is_manager), True, "package"),
            ("QUẢN LÝ", "Khách hàng", CustomerPage(controllers.customers), True, "customers"),
            ("QUẢN LÝ", "Kho hàng", InventoryPage(controllers.inventory, user.role in ("ADMIN", "MANAGER", "INVENTORY")), True, "warehouse"),
            ("QUẢN LÝ", "Khuyến mãi", PromotionPage(controllers.promotions, is_manager), is_manager, "tag"),
            ("QUẢN LÝ", "Báo cáo", ReportPage(controllers.reports), is_manager, "chart"),
            ("QUẢN LÝ", "Tài khoản", UserPage(controllers.users, user.role == "ADMIN", user.id), is_manager, "user"),
        ]

        self.nav_buttons: list[tuple[QPushButton, int]] = []
        current_group = None
        for group, title, page, visible, icon_name in specs:
            if not visible:
                continue
            if group != current_group:
                group_label = QLabel(group)
                group_label.setObjectName("navGroupLabel")
                sl.addWidget(group_label)
                current_group = group
            btn = QPushButton(title)
            btn.setObjectName("navButton")
            btn.setIcon(AppIcons.named(icon_name, color=Colors.PRIMARY_PALE))
            btn.setIconSize(QSize(19, 19))
            btn.setCursor(Qt.PointingHandCursor)
            sl.addWidget(btn)
            idx = self.stack.addWidget(page)
            self.nav_buttons.append((btn, idx))
            btn.clicked.connect(lambda _checked=False, i=idx: self.navigate(i))

        # ── Sidebar footer ────────────────────────────────────────
        sl.addStretch()
        footer_divider = QFrame()
        footer_divider.setObjectName("sidebarDivider")
        footer_divider.setFixedHeight(1)
        sl.addWidget(footer_divider)
        change_btn = QPushButton("Đổi mật khẩu")
        change_btn.setObjectName("navButton")
        change_btn.setIcon(AppIcons.named("lock", color=Colors.PRIMARY_PALE))
        change_btn.setIconSize(QSize(18, 18))
        change_btn.clicked.connect(self._change_password)
        sl.addWidget(change_btn)

        logout_btn = QPushButton("Đăng xuất")
        logout_btn.setObjectName("navButton")
        logout_btn.setIcon(AppIcons.named("logout", color=Colors.PRIMARY_PALE))
        logout_btn.setIconSize(QSize(18, 18))
        logout_btn.clicked.connect(self.close)
        sl.addWidget(logout_btn)

        self.navigate(0)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def navigate(self, index: int) -> None:
        for btn, btn_index in self.nav_buttons:
            btn.setProperty("active", btn_index == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.stack.setCurrentIndex(index)
        page = self.stack.currentWidget()
        if hasattr(page, "refresh"):
            page.refresh()

    # ------------------------------------------------------------------
    # Change password dialog
    # ------------------------------------------------------------------

    def _change_password(self) -> None:
        d = QDialog(self)
        d.setWindowTitle("Đổi mật khẩu")
        f = QFormLayout(d)
        old = QLineEdit()
        old.setEchoMode(QLineEdit.Password)
        new = QLineEdit()
        new.setEchoMode(QLineEdit.Password)
        confirm = QLineEdit()
        confirm.setEchoMode(QLineEdit.Password)
        f.addRow("Mật khẩu hiện tại", old)
        f.addRow("Mật khẩu mới (tối thiểu 5 ký tự)", new)
        f.addRow("Nhập lại mật khẩu mới", confirm)
        btn = QPushButton("Cập nhật")
        btn.clicked.connect(d.accept)
        f.addRow(btn)
        if d.exec_():
            if new.text() != confirm.text():
                QMessageBox.warning(self, "Không khớp", "Hai mật khẩu mới không giống nhau.")
                return
            try:
                self.controllers.auth.change_password(old.text(), new.text())
                QMessageBox.information(self, "Thành công", "Đã đổi mật khẩu.")
            except Exception as e:
                notify_error(self, e)
