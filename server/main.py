"""FastAPI application entry point.

Responsibilities
----------------
- Create the ``FastAPI`` app instance.
- Register all feature routers via ``app.include_router()``.
- Run the ``startup`` hook that creates tables, applies migrations, and seeds
  the initial admin user.

All business logic, ORM models, and Pydantic schemas live in their own
sub-modules (``models/``, ``schemas/``, ``routers/``).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import FastAPI
from passlib.context import CryptContext
from sqlalchemy import inspect, select, text

from .config import SessionLocal, engine
from .database import Base

# Import all models so Base.metadata is populated before create_all().
from .models import AuditLog, Category, Customer, Invoice, InvoiceDetail, Voucher  # noqa: F401
from .models import Product, Role, StockTransaction, User  # noqa: F401

from .routers import (
    auth as auth_router,
    customers as customers_router,
    dashboard as dashboard_router,
    inventory as inventory_router,
    invoices as invoices_router,
    products as products_router,
    reports as reports_router,
    sales as sales_router,
    users as users_router,
    vouchers as vouchers_router,
)

# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(title="Sales Management API", version="1.0")

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth_router.router)
app.include_router(products_router.router)
app.include_router(customers_router.router)
app.include_router(sales_router.router)
app.include_router(invoices_router.router)
app.include_router(inventory_router.router)
app.include_router(dashboard_router.router)
app.include_router(reports_router.router)
app.include_router(users_router.router)
app.include_router(vouchers_router.router)

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Startup: create tables, migrate, seed
# ---------------------------------------------------------------------------

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


@app.on_event("startup")
def startup() -> None:
    # Create missing tables (idempotent).
    Base.metadata.create_all(engine)

    # Manual migration: add image_path if upgrading from an older installation.
    if "image_path" not in {
        col["name"] for col in inspect(engine).get_columns("products")
    }:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE products ADD COLUMN image_path VARCHAR(255) NULL"))

    invoice_columns = {col["name"] for col in inspect(engine).get_columns("invoices")}
    voucher_columns = {col["name"] for col in inspect(engine).get_columns("vouchers")}
    user_columns = {col["name"] for col in inspect(engine).get_columns("users")}
    with engine.begin() as conn:
        for name, definition in (
            ("voucher_code", "VARCHAR(40) NULL"),
            ("payment_method", "VARCHAR(24) NULL"),
            ("payment_reference", "VARCHAR(100) NULL"),
        ):
            if name not in invoice_columns:
                conn.execute(text(f"ALTER TABLE invoices ADD COLUMN {name} {definition}"))
        if "customer_id" not in voucher_columns:
            conn.execute(text("ALTER TABLE vouchers ADD COLUMN customer_id INTEGER NULL"))
        if "reserved_count" not in voucher_columns:
            conn.execute(text(
                "ALTER TABLE vouchers ADD COLUMN reserved_count INTEGER NOT NULL DEFAULT 0"
            ))
        if "phone" not in user_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR(24) NULL"))
        if "email" not in user_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(160) NULL"))
        if "must_change_password" not in user_columns:
            conn.execute(text(
                "ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT TRUE"
            ))

    with SessionLocal() as db:
        # Ensure all roles exist.
        for code in ("ADMIN", "MANAGER", "EMPLOYEE", "CASHIER", "SERVICE", "BARISTA", "INVENTORY"):
            if not db.scalar(select(Role).where(Role.code == code)):
                db.add(Role(code=code))
        db.commit()

        # Starter campaigns for the POS voucher picker. Managers can also add
        # new vouchers through the API without overwriting these records.
        if not db.scalar(select(Voucher.id).where(Voucher.code == "MOCNHIEN10")):
            db.add(Voucher(
                code="MOCNHIEN10", name="Khách quen giảm 10%",
                discount_type="PERCENT", value=Decimal("10"),
                min_subtotal=Decimal("100000"), max_discount=Decimal("15000"),
                starts_at=datetime.now() - timedelta(days=1),
                ends_at=datetime.now() + timedelta(days=365), usage_limit=3000,
            ))
        if not db.scalar(select(Voucher.id).where(Voucher.code == "BANTHANH10K")):
            db.add(Voucher(
                code="BANTHANH10K", name="Ưu đãi hóa đơn từ 70.000 ₫",
                discount_type="FIXED", value=Decimal("10000"),
                min_subtotal=Decimal("70000"), max_discount=None,
                starts_at=datetime.now() - timedelta(days=1),
                ends_at=datetime.now() + timedelta(days=365), usage_limit=2000,
            ))
        db.commit()

        # Seed the default admin account on first run.
        if not db.scalar(select(User).limit(1)):
            role = db.scalar(select(Role).where(Role.code == "ADMIN"))
            db.add(User(
                username="admin",
                password_hash=_pwd.hash("admin"),
                full_name="Quản trị viên",
                role_id=role.id,
                must_change_password=True,
            ))
            db.commit()
