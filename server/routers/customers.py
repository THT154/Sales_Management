"""Customer endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models.sales import Customer, Invoice
from ..models.user import User
from ..schemas.sales import CustomerBody

router = APIRouter(prefix="/customers", tags=["customers"])


def _normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("84"):
        digits = "0" + digits[2:]
    if not 9 <= len(digits) <= 11:
        raise HTTPException(400, "Số điện thoại cần có từ 9 đến 11 chữ số.")
    return digits


@router.get("/lookup")
def lookup_customer_by_phone(
    phone: str,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    digits = _normalize_phone(phone)
    customer = db.scalar(select(Customer).where(Customer.phone == digits)) if digits else None
    if not customer:
        raise HTTPException(404, "Không tìm thấy khách hàng theo số điện thoại này.")
    return {"id": customer.id, "name": customer.name, "phone": customer.phone or ""}


@router.get("")
def list_customers(
    q: str = "",
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    sales = (
        select(
            Invoice.customer_id.label("customer_id"),
            func.count(Invoice.id).label("invoice_count"),
            func.coalesce(func.sum(Invoice.total), 0).label("total_spent"),
            func.max(Invoice.created_at).label("last_purchase"),
        )
        .where(Invoice.status == "PAID", Invoice.customer_id.is_not(None))
        .group_by(Invoice.customer_id)
        .subquery()
    )
    stmt = (
        select(Customer, sales.c.invoice_count, sales.c.total_spent, sales.c.last_purchase)
        .outerjoin(sales, sales.c.customer_id == Customer.id)
        .where(Customer.name.contains(q) | Customer.phone.contains(q))
        .order_by(Customer.name)
    )
    return [
        {
            "id": c.id, "name": c.name,
            "phone": c.phone or "", "address": c.address or "",
            "invoice_count": int(invoice_count or 0),
            "total_spent": float(total_spent or 0),
            "last_purchase": last_purchase.isoformat(sep=" ", timespec="minutes") if last_purchase else "",
        }
        for c, invoice_count, total_spent, last_purchase in db.execute(stmt).all()
    ]


@router.post("")
def add_customer(
    b: CustomerBody,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    payload = b.model_dump()
    payload["phone"] = _normalize_phone(payload.get("phone"))
    c = Customer(**payload)
    db.add(c)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Số điện thoại đã được sử dụng")
    return {"id": c.id}


@router.put("/{cid}")
def update_customer(
    cid: int,
    b: CustomerBody,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    c = db.get(Customer, cid)
    if not c:
        raise HTTPException(404, "Không tìm thấy khách hàng")
    payload = b.model_dump()
    payload["phone"] = _normalize_phone(payload.get("phone"))
    for k, v in payload.items():
        setattr(c, k, v)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Số điện thoại đã được sử dụng")
    return {"ok": True}


@router.get("/{cid}/history")
def customer_history(
    cid: int,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    from decimal import Decimal
    if not db.get(Customer, cid):
        raise HTTPException(404, "Không tìm thấy khách hàng")
    rows = db.scalars(
        select(Invoice)
        .where(Invoice.customer_id == cid, Invoice.status == "PAID")
        .order_by(Invoice.created_at.desc())
    ).all()
    return {
        "total_spent": sum((i.total for i in rows), Decimal("0.00")),
        "invoices": [
            {
                "invoice_no": i.invoice_no,
                "date": i.created_at.isoformat(sep=" ", timespec="minutes"),
                "total": float(i.total),
            }
            for i in rows
        ],
    }
