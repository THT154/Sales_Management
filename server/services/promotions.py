"""Voucher lookup and discount calculation shared by POS endpoints."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.voucher import Voucher


def get_valid_voucher(
    db: Session,
    code: str,
    subtotal: Decimal,
    *,
    customer_id: int | None = None,
    lock: bool = False,
) -> tuple[Voucher, Decimal]:
    normalized = code.strip().upper()
    query = select(Voucher).where(Voucher.code == normalized)
    if lock:
        query = query.with_for_update()
    voucher = db.scalar(query)
    now = datetime.now()
    if not voucher or not voucher.active:
        raise HTTPException(400, "Mã khuyến mãi không hợp lệ hoặc đã ngừng áp dụng.")
    if voucher.customer_id is not None and voucher.customer_id != customer_id:
        raise HTTPException(400, "Mã khuyến mãi này không áp dụng cho khách hàng đã chọn.")
    if voucher.starts_at > now or (voucher.ends_at and voucher.ends_at < now):
        raise HTTPException(400, "Mã khuyến mãi chưa bắt đầu hoặc đã hết hạn.")
    if voucher.usage_limit is not None and voucher.used_count + voucher.reserved_count >= voucher.usage_limit:
        raise HTTPException(400, "Mã khuyến mãi đã hết lượt sử dụng.")
    if subtotal < voucher.min_subtotal:
        raise HTTPException(400, f"Đơn hàng tối thiểu {voucher.min_subtotal:,.0f} ₫ để dùng mã này.")

    if voucher.discount_type == "PERCENT":
        discount = (subtotal * voucher.value / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        if voucher.max_discount is not None:
            discount = min(discount, voucher.max_discount)
    else:
        discount = voucher.value
    discount = min(subtotal, discount).quantize(Decimal("0.01"))
    return voucher, discount
