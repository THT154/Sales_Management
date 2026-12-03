"""POS checkout preparation and staff payment confirmation."""
from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models.product import Product
from ..models.sales import Customer, Invoice, InvoiceDetail, StockTransaction
from ..models.user import User
from ..schemas.sales import PaymentConfirmBody, SaleBody
from ..services.payments import cancel_pending_invoice, confirm_pending_invoice
from ..services.promotions import get_valid_voucher

router = APIRouter(tags=["sales"])


@router.post("/sales")
def prepare_sale(
    body: SaleBody,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Create a pending order and reserve stock/voucher usage immediately."""
    if not body.items:
        raise HTTPException(400, "Giỏ hàng đang trống.")
    if body.customer_id and not db.get(Customer, body.customer_id):
        raise HTTPException(404, "Không tìm thấy khách hàng.")
    try:
        quantities: dict[int, int] = {}
        for item in body.items:
            quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity

        subtotal = Decimal("0.00")
        details: list[tuple[Product, int]] = []
        for product_id, quantity in sorted(quantities.items()):
            product = db.scalar(select(Product).where(Product.id == product_id).with_for_update())
            if not product or not product.active:
                raise HTTPException(404, "Sản phẩm không tồn tại hoặc đã ngừng bán.")
            if product.stock_qty < quantity:
                raise HTTPException(409, f"Không đủ tồn kho: {product.name} (còn {product.stock_qty}).")
            subtotal += product.sell_price * quantity
            details.append((product, quantity))

        voucher_code = body.voucher_code.strip().upper() if body.voucher_code else None
        discount = Decimal("0.00")
        voucher = None
        if voucher_code:
            voucher, discount = get_valid_voucher(
                db, voucher_code, subtotal, customer_id=body.customer_id, lock=True
            )
        inv = Invoice(
            invoice_no=f"PENDING-{uuid.uuid4().hex}",
            customer_id=body.customer_id,
            employee_id=user.id,
            status="PENDING",
            subtotal=subtotal,
            discount=discount,
            total=subtotal - discount,
            voucher_code=voucher_code,
            payment_method="PERSONAL_QR",
        )
        db.add(inv)
        db.flush()
        inv.invoice_no = f"HD{inv.created_at:%Y%m%d}-{inv.id:06d}"

        for product, quantity in details:
            product.stock_qty -= quantity
            db.add(StockTransaction(
                product_id=product.id, user_id=user.id,
                type="PENDING_SALE", quantity_delta=-quantity,
                unit_cost=product.cost_price, invoice_id=inv.id,
                note=f"Giữ hàng chờ thanh toán · {inv.invoice_no}",
            ))
            db.add(InvoiceDetail(
                invoice_id=inv.id, product_id=product.id,
                product_name_snapshot=product.name, quantity=quantity,
                unit_price=product.sell_price, unit_cost_snapshot=product.cost_price,
                line_total=product.sell_price * quantity,
            ))
        if voucher:
            voucher.reserved_count += 1
        db.commit()
        return {
            "id": inv.id,
            "invoice_no": inv.invoice_no,
            "subtotal": float(inv.subtotal),
            "discount": float(inv.discount),
            "voucher_code": inv.voucher_code,
            "total": float(inv.total),
            "status": inv.status,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(500, "Không thể tạo giao dịch thanh toán.")


@router.post("/sales/{invoice_id}/confirm-payment")
def confirm_sale_payment(
    invoice_id: int,
    body: PaymentConfirmBody | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Manual confirmation now; future verified bank webhooks call the same service."""
    invoice_owner = db.get(Invoice, invoice_id)
    if not invoice_owner:
        raise HTTPException(404, "Không tìm thấy hóa đơn.")
    if invoice_owner.employee_id != user.id and user.role.code not in ("ADMIN", "MANAGER"):
        raise HTTPException(403, "Bạn không thể xác nhận thanh toán của nhân viên khác.")
    try:
        invoice = confirm_pending_invoice(
            db, invoice_id,
            confirmed_by=user.id,
            payment_method="PERSONAL_QR_MANUAL",
            payment_reference=body.reference if body else None,
        )
        return {
            "id": invoice.id, "invoice_no": invoice.invoice_no,
            "total": float(invoice.total), "status": invoice.status,
        }
    except HTTPException:
        db.rollback()
        raise


@router.post("/sales/{invoice_id}/cancel-pending")
def cancel_pending_sale(invoice_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    invoice = db.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(404, "Không tìm thấy hóa đơn.")
    if invoice.status != "PENDING":
        raise HTTPException(409, "Chỉ có thể hủy giao dịch đang chờ thanh toán.")
    if invoice.employee_id != user.id and user.role.code not in ("ADMIN", "MANAGER"):
        raise HTTPException(403, "Bạn không thể hủy giao dịch của nhân viên khác.")
    cancelled = cancel_pending_invoice(db, invoice_id, cancelled_by=user.id)
    return {"ok": True, "status": cancelled.status}
