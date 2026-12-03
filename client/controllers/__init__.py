"""Controller package — composition root giữ nguyên API công khai.

``client/main.py`` chỉ cần import ``AppControllers`` từ đây, không cần
biết về cấu trúc bên trong của từng controller.
"""
from __future__ import annotations

from .auth_ctrl import AuthController
from .dashboard_ctrl import DashboardController
from .product_ctrl import ProductController
from .customer_ctrl import CustomerController
from .sales_ctrl import SalesController
from .invoice_ctrl import InvoiceController
from .inventory_ctrl import InventoryController
from .report_ctrl import ReportController
from .user_ctrl import UserController
from .promotion_ctrl import PromotionController


class AppControllers:
    """Wire tất cả feature controllers chia sẻ chung một API client.

    Giữ nguyên interface để ``client/main.py`` không cần thay đổi::

        controllers = AppControllers(api, settings)
        # Truy cập:  controllers.products.list(...)
        #            controllers.auth.login(...)
    """

    def __init__(self, api, settings) -> None:
        self.auth = AuthController(api, settings)
        self.dashboard = DashboardController(api)
        self.products = ProductController(api)
        self.customers = CustomerController(api)
        self.promotions = PromotionController(api)
        self.sales = SalesController(api, self.products)
        self.invoices = InvoiceController(api)
        self.inventory = InventoryController(api, self.products)
        self.reports = ReportController(api)
        self.users = UserController(api)


__all__ = ["AppControllers"]
