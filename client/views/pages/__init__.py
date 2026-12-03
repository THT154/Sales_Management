"""Feature page package."""
from .dashboard_page import DashboardPage
from .product_page import ProductPage
from .customer_page import CustomerPage
from .sales_page import SalesPage
from .invoice_page import InvoicePage
from .inventory_page import InventoryPage
from .report_page import ReportPage
from .user_page import UserPage
from .promotion_page import PromotionPage

__all__ = [
    "DashboardPage", "ProductPage", "CustomerPage", "SalesPage",
    "InvoicePage", "InventoryPage", "ReportPage", "UserPage", "PromotionPage",
]
