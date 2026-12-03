"""Inventory endpoints: receive stock, stock history."""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import inventory_operator
from ..models.product import Product
from ..models.sales import StockTransaction
from ..models.user import User
from ..schemas.product import ReceiveBody

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.post("/{pid}/receive")
def receive_stock(
    pid: int,
    b: ReceiveBody,
    db: Session = Depends(get_db),
    u: User = Depends(inventory_operator),
):
    p = db.scalar(select(Product).where(Product.id == pid).with_for_update())
    if not p:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    p.stock_qty += b.quantity
    p.cost_price = Decimal(str(b.unit_cost))
    db.add(StockTransaction(
        product_id=pid, user_id=u.id,
        type="RECEIVE", quantity_delta=b.quantity,
        unit_cost=b.unit_cost, note=b.note,
    ))
    db.commit()
    return {"stock_qty": p.stock_qty}


@router.get("/history")
def stock_history(db: Session = Depends(get_db), u: User = Depends(inventory_operator)):
    rows = db.execute(
        select(StockTransaction, Product.sku, Product.name)
        .join(Product)
        .order_by(StockTransaction.created_at.desc())
        .limit(500)
    ).all()
    return [
        {
            "date": t.created_at.isoformat(sep=" ", timespec="minutes"),
            "sku": sku,
            "product": name,
            "type": t.type,
            "change": t.quantity_delta,
            "note": t.note or "",
        }
        for t, sku, name in rows
    ]
