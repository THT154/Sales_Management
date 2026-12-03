"""Voucher validation and management endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, manager
from ..models.user import User
from ..models.voucher import Voucher
from ..models.sales import Customer
from ..schemas.sales import VoucherBody, VoucherCheckBody
from ..services.promotions import get_valid_voucher

router = APIRouter(prefix="/vouchers", tags=["vouchers"])


@router.post("/validate")
def validate_voucher(body: VoucherCheckBody, db: Session = Depends(get_db), _u: User = Depends(current_user)):
    voucher, discount = get_valid_voucher(
        db, body.code, Decimal(str(body.subtotal)), customer_id=body.customer_id
    )
    return {
        "code": voucher.code,
        "name": voucher.name,
        "discount": float(discount),
        "total": float(Decimal(str(body.subtotal)) - discount),
    }


@router.get("")
def list_vouchers(
    customer_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _u: User = Depends(current_user),
):
    now = datetime.now()
    vouchers = db.scalars(
        select(Voucher).where(
            Voucher.active.is_(True), Voucher.starts_at <= now,
            (Voucher.ends_at.is_(None) | (Voucher.ends_at >= now)),
            (Voucher.customer_id.is_(None) | (Voucher.customer_id == customer_id)),
        ).order_by(Voucher.code)
    ).all()
    return [{"code": v.code, "name": v.name, "discount_type": v.discount_type,
             "value": float(v.value), "min_subtotal": float(v.min_subtotal),
             "max_discount": float(v.max_discount) if v.max_discount is not None else None,
             "ends_at": v.ends_at.isoformat(sep=" ", timespec="minutes") if v.ends_at else None,
             "customer_id": v.customer_id}
            for v in vouchers if v.usage_limit is None or v.used_count + v.reserved_count < v.usage_limit]


@router.get("/manage")
def manage_vouchers(db: Session = Depends(get_db), _u: User = Depends(manager)):
    rows = db.execute(
        select(Voucher, Customer.name)
        .outerjoin(Customer, Customer.id == Voucher.customer_id)
        .order_by(Voucher.starts_at.desc(), Voucher.code)
    ).all()
    return [
        {
            "id": v.id, "code": v.code, "name": v.name,
            "discount_type": v.discount_type, "value": float(v.value),
            "min_subtotal": float(v.min_subtotal),
            "max_discount": float(v.max_discount) if v.max_discount is not None else None,
            "starts_at": v.starts_at.isoformat(sep=" ", timespec="minutes"),
            "ends_at": v.ends_at.isoformat(sep=" ", timespec="minutes") if v.ends_at else None,
            "usage_limit": v.usage_limit, "used_count": v.used_count,
            "reserved_count": v.reserved_count,
            "active": v.active, "customer_id": v.customer_id,
            "customer_name": rows_name or "Tất cả khách hàng",
        }
        for v, rows_name in rows
    ]


@router.post("")
def create_voucher(body: VoucherBody, db: Session = Depends(get_db), _u: User = Depends(manager)):
    code = body.code.strip().upper()
    if not code or not body.name.strip():
        raise HTTPException(400, "Vui lòng nhập mã và tên chương trình khuyến mãi.")
    discount_type = body.discount_type.strip().upper()
    if discount_type not in ("PERCENT", "FIXED"):
        raise HTTPException(400, "Loại khuyến mãi chỉ nhận PERCENT hoặc FIXED.")
    if discount_type == "PERCENT" and body.value > 100:
        raise HTTPException(400, "Mức giảm theo phần trăm không thể vượt quá 100%.")
    if db.scalar(select(Voucher.id).where(Voucher.code == code)):
        raise HTTPException(409, "Mã khuyến mãi đã tồn tại.")
    if body.customer_id is not None and not db.get(Customer, body.customer_id):
        raise HTTPException(404, "Không tìm thấy khách hàng áp dụng mã.")
    starts_at = body.starts_at or datetime.now()
    ends_at = body.ends_at
    if starts_at.tzinfo is not None:
        starts_at = starts_at.astimezone(timezone.utc).replace(tzinfo=None)
    if ends_at and ends_at.tzinfo is not None:
        ends_at = ends_at.astimezone(timezone.utc).replace(tzinfo=None)
    if ends_at and ends_at <= starts_at:
        raise HTTPException(400, "Thời điểm kết thúc phải sau thời điểm bắt đầu.")
    voucher = Voucher(
        code=code, name=body.name.strip(), discount_type=discount_type,
        value=Decimal(str(body.value)), min_subtotal=Decimal(str(body.min_subtotal)),
        max_discount=Decimal(str(body.max_discount)) if body.max_discount is not None else None,
        starts_at=starts_at, ends_at=ends_at,
        usage_limit=body.usage_limit, used_count=0, active=True,
        customer_id=body.customer_id,
    )
    db.add(voucher)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Không thể tạo mã khuyến mãi.")
    return {"code": voucher.code}


@router.post("/{code}/close")
def close_voucher(code: str, db: Session = Depends(get_db), _u: User = Depends(manager)):
    voucher = db.scalar(select(Voucher).where(Voucher.code == code.strip().upper()))
    if not voucher:
        raise HTTPException(404, "Không tìm thấy mã khuyến mãi.")
    if voucher.active:
        voucher.active = False
        db.commit()
    return {"code": voucher.code, "active": voucher.active}
