"""Invoice endpoints: list and detail."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models.sales import Customer, Invoice, InvoiceDetail
from ..models.user import User

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("")
def list_invoices(
    q: str = "",
    start: Optional[date] = None,
    end: Optional[date] = None,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    # Single JOIN query — avoids N+1 on User and Customer lookups.
    emp = User.__table__.alias("emp")
    stmt = (
        select(Invoice, emp.c.full_name.label("employee_name"), Customer.name.label("customer_name"))
        .join(emp, Invoice.employee_id == emp.c.id)
        .outerjoin(Customer, Invoice.customer_id == Customer.id)
        .where(Invoice.invoice_no.contains(q))
        .order_by(Invoice.created_at.desc())
        .limit(500)
    )
    date_filters = []
    if start:
        date_filters.append(Invoice.created_at >= datetime.combine(start, datetime.min.time()))
    if end:
        date_filters.append(Invoice.created_at < datetime.combine(end + timedelta(days=1), datetime.min.time()))
    if date_filters:
        # Keep abandoned pending QR transactions visible for staff to resolve,
        # even when their creation date is outside the selected report period.
        stmt = stmt.where(or_(Invoice.status == "PENDING", and_(*date_filters)))
    return [
        {
            "id": i.id, "invoice_no": i.invoice_no,
            "date": i.created_at.isoformat(sep=" ", timespec="minutes"),
            "customer": customer_name or "Khách lẻ",
            "employee": employee_name,
            "total": float(i.total),
            "status": i.status,
        }
        for i, employee_name, customer_name in db.execute(stmt).all()
    ]


@router.get("/{iid}")
def invoice_detail(
    iid: int,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    i = db.get(Invoice, iid)
    if not i:
        raise HTTPException(404, "Không tìm thấy hóa đơn")
    customer = db.get(Customer, i.customer_id) if i.customer_id else None
    employee = db.get(User, i.employee_id)
    return {
        "invoice_no": i.invoice_no,
        "date": i.created_at.isoformat(sep=" ", timespec="minutes"),
        "status": i.status,
        "void_reason": i.void_reason,
        "customer_name": customer.name if customer else None,
        "employee_name": employee.full_name if employee else "",
        "employee_username": employee.username if employee else "",
        "subtotal": float(i.subtotal),
        "discount": float(i.discount),
        "voucher_code": i.voucher_code,
        "payment_method": i.payment_method,
        "payment_reference": i.payment_reference,
        "total": float(i.total),
        "items": [
            {
                "name": d.product_name_snapshot,
                "quantity": d.quantity,
                "unit_price": float(d.unit_price),
                "line_total": float(d.line_total),
            }
            for d in db.scalars(
                select(InvoiceDetail).where(InvoiceDetail.invoice_id == iid)
            ).all()
        ],
    }


