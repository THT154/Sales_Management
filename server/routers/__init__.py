"""Feature routers — imported by server/main.py."""
from . import auth, customers, dashboard, inventory, invoices, products, reports, sales, users, vouchers

__all__ = ["auth", "customers", "dashboard", "inventory", "invoices", "products", "reports", "sales", "users", "vouchers"]
