"""Idempotent payment confirmation shared by staff and gateway callbacks."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.product import Product
from ..models.sales import AuditLog, Invoice, InvoiceDetail, StockTransaction
from ..models.user import User
from ..models.voucher import Voucher
from .promotions import get_valid_voucher


def confirm_pending_invoice(
    db: Session,
    invoice_id: int,
    *,
    confirmed_by: int | None,
    payment_method: str,
    payment_reference: str | None = None,
) -> Invoice:
    """Commit a reserved checkout as paid exactly once.

    New checkouts reserve stock and voucher usage at creation; legacy pending
    invoices without reservation rows are finalized using the previous flow.
    A future bank webhook can call this service after verifying its signature.
    """
    invoice = db.scalar(select(Invoice).where(Invoice.id == invoice_id).with_for_update())
    if not invoice:
        raise HTTPException(404, "Không tìm thấy hóa đơn đang chờ thanh toán.")
    if invoice.status == "PAID":
        return invoice
    if invoice.status != "PENDING":
        raise HTTPException(409, "Hóa đơn không còn ở trạng thái chờ thanh toán.")

    details = db.scalars(
        select(InvoiceDetail).where(InvoiceDetail.invoice_id == invoice.id).order_by(InvoiceDetail.product_id)
    ).all()
    pending_transactions = db.scalars(
        select(StockTransaction)
        .where(StockTransaction.invoice_id == invoice.id,
               StockTransaction.type == "PENDING_SALE")
        .order_by(StockTransaction.product_id)
        .with_for_update()
    ).all()
    pending_by_product = {row.product_id: row for row in pending_transactions}
    is_reserved_checkout = bool(pending_transactions)

    products: dict[int, Product] = {}
    for detail in details:
        product = db.scalar(select(Product).where(Product.id == detail.product_id).with_for_update())
        if not product:
            raise HTTPException(409, f"Sản phẩm {detail.product_name_snapshot} hiện không còn bán.")
        if not is_reserved_checkout and not product.active:
            raise HTTPException(409, f"Sản phẩm {detail.product_name_snapshot} hiện không còn bán.")
        if not is_reserved_checkout and product.stock_qty < detail.quantity:
            raise HTTPException(409, f"Không đủ tồn kho: {product.name} (còn {product.stock_qty}).")
        if is_reserved_checkout and detail.product_id not in pending_by_product:
            raise HTTPException(409, f"Thiếu bản ghi giữ hàng cho {product.name}; cần kiểm tra hóa đơn.")
        products[product.id] = product

    voucher = None
    if invoice.voucher_code:
        if is_reserved_checkout:
            voucher = db.scalar(
                select(Voucher).where(Voucher.code == invoice.voucher_code).with_for_update()
            )
            if not voucher or voucher.reserved_count <= 0:
                raise HTTPException(409, "Không tìm thấy lượt voucher đã giữ cho hóa đơn này.")
        else:
            voucher, _discount = get_valid_voucher(
                db, invoice.voucher_code, invoice.subtotal,
                customer_id=invoice.customer_id, lock=True,
            )

    for detail in details:
        product = products[detail.product_id]
        if is_reserved_checkout:
            pending_by_product[product.id].type = "SALE"
            pending_by_product[product.id].user_id = confirmed_by or invoice.employee_id
            pending_by_product[product.id].note = invoice.invoice_no
        else:
            product.stock_qty -= detail.quantity
            db.add(StockTransaction(
                product_id=product.id,
                user_id=confirmed_by or invoice.employee_id,
                type="SALE",
                quantity_delta=-detail.quantity,
                invoice_id=invoice.id,
                note=invoice.invoice_no,
            ))

    if voucher:
        if is_reserved_checkout:
            voucher.reserved_count -= 1
        voucher.used_count += 1
    invoice.status = "PAID"
    invoice.payment_method = payment_method[:24]
    invoice.payment_reference = payment_reference[:100] if payment_reference else None
    if confirmed_by:
        db.add(AuditLog(
            user_id=confirmed_by, action="CONFIRM_PAYMENT",
            entity_type="invoice", entity_id=invoice.id,
        ))
    db.commit()
    db.refresh(invoice)
    return invoice


def cancel_pending_invoice(db: Session, invoice_id: int, *, cancelled_by: int) -> Invoice:
    """Cancel a pending checkout and release its stock and voucher reservations."""
    invoice = db.scalar(select(Invoice).where(Invoice.id == invoice_id).with_for_update())
    if not invoice:
        raise HTTPException(404, "Không tìm thấy hóa đơn.")
    if invoice.status != "PENDING":
        raise HTTPException(409, "Chỉ có thể hủy giao dịch đang chờ thanh toán.")

    pending_transactions = db.scalars(
        select(StockTransaction)
        .where(StockTransaction.invoice_id == invoice.id,
               StockTransaction.type == "PENDING_SALE")
        .order_by(StockTransaction.product_id)
        .with_for_update()
    ).all()
    for pending in pending_transactions:
        product = db.scalar(
            select(Product).where(Product.id == pending.product_id).with_for_update()
        )
        if not product:
            raise HTTPException(409, "Không tìm thấy sản phẩm đã giữ trong giao dịch.")
        restored_quantity = -pending.quantity_delta
        product.stock_qty += restored_quantity
        db.add(StockTransaction(
            product_id=product.id,
            user_id=cancelled_by,
            type="CANCEL_PENDING",
            quantity_delta=restored_quantity,
            unit_cost=product.cost_price,
            invoice_id=invoice.id,
            note=f"Hoàn giữ hàng · {invoice.invoice_no}",
        ))

    if invoice.voucher_code and pending_transactions:
        voucher = db.scalar(
            select(Voucher).where(Voucher.code == invoice.voucher_code).with_for_update()
        )
        if voucher and voucher.reserved_count > 0:
            voucher.reserved_count -= 1

    invoice.status = "CANCELLED"
    db.add(AuditLog(
        user_id=cancelled_by, action="CANCEL_PENDING_PAYMENT",
        entity_type="invoice", entity_id=invoice.id,
    ))
    db.commit()
    db.refresh(invoice)
    return invoice
