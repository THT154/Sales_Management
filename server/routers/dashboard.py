"""Dashboard summary endpoint."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models.product import Product
from ..models.sales import Invoice, InvoiceDetail
from ..models.user import User

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), u: User = Depends(current_user)):
    today = date.today()
    first_of_month = today.replace(day=1)
    trend_start = today - timedelta(days=6)

    today_total = db.scalar(
        select(func.coalesce(func.sum(Invoice.total), 0))
        .where(Invoice.status == "PAID", Invoice.created_at >= datetime.combine(today, datetime.min.time()))
    ) or 0
    month_total = db.scalar(
        select(func.coalesce(func.sum(Invoice.total), 0))
        .where(Invoice.status == "PAID", Invoice.created_at >= datetime.combine(first_of_month, datetime.min.time()))
    ) or 0
    count = db.scalar(
        select(func.count()).select_from(Invoice).where(Invoice.status == "PAID")
    ) or 0
    sold = db.scalar(
        select(func.coalesce(func.sum(InvoiceDetail.quantity), 0))
        .join(Invoice)
        .where(Invoice.status == "PAID")
    ) or 0
    stock = db.scalar(
        select(func.coalesce(func.sum(Product.stock_qty), 0)).where(Product.active.is_(True))
    ) or 0

    low_stock = db.scalars(
        select(Product)
        .where(Product.active.is_(True), Product.stock_qty <= Product.low_stock_threshold)
        .order_by(Product.stock_qty)
    ).all()
    today_invoices = db.scalars(
        select(Invoice).where(
            Invoice.created_at >= datetime.combine(today, datetime.min.time()),
            Invoice.created_at < datetime.combine(today + timedelta(days=1), datetime.min.time()),
        ).order_by(Invoice.created_at.desc()).limit(8)
    ).all()
    top = db.execute(
        select(InvoiceDetail.product_name_snapshot, func.sum(InvoiceDetail.quantity).label("qty"))
        .join(Invoice)
        .where(Invoice.status == "PAID")
        .group_by(InvoiceDetail.product_name_snapshot)
        .order_by(func.sum(InvoiceDetail.quantity).desc())
        .limit(5)
    ).all()

    trend_rows = db.execute(
        select(func.date(Invoice.created_at), func.coalesce(func.sum(Invoice.total), 0))
        .where(
            Invoice.status == "PAID",
            Invoice.created_at >= datetime.combine(trend_start, datetime.min.time()),
            Invoice.created_at < datetime.combine(today + timedelta(days=1), datetime.min.time()),
        )
        .group_by(func.date(Invoice.created_at))
        .order_by(func.date(Invoice.created_at))
    ).all()
    trend = {str(d): float(v) for d, v in trend_rows}

    return {
        "today_revenue": float(today_total),
        "month_revenue": float(month_total),
        "invoices": count,
        "units_sold": int(sold),
        "stock_units": int(stock),
        "low_stock": [{"sku": p.sku, "name": p.name, "stock_qty": p.stock_qty} for p in low_stock],
        "today_invoices": [
            {"invoice_no": i.invoice_no, "total": float(i.total),
             "date": i.created_at.isoformat(sep=" ", timespec="minutes"),
             "status": i.status}
            for i in today_invoices
        ],
        "top": [{"name": n, "quantity": int(q)} for n, q in top],
        "revenue_trend": [
            {
                "date": (trend_start + timedelta(days=offset)).isoformat(),
                "revenue": trend.get((trend_start + timedelta(days=offset)).isoformat(), 0),
            }
            for offset in range(7)
        ],
    }
