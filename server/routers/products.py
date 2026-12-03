"""Product and category endpoints."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, manager
from ..models.product import Category, Product
from ..models.sales import StockTransaction
from ..models.user import User
from ..schemas.product import CategoryBody, ProductBody, ReceiveBody

router = APIRouter(tags=["products"])

# Absolute path to the uploads directory (relative to this file: server/routers/ → project root)
_UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "products"
_PLACEHOLDER = Path(__file__).resolve().parents[2] / "client" / "resources" / "product_placeholder.png"

# Allowed image MIME types mapped to (extension, magic-bytes validator)
_ALLOWED_IMAGES: dict[str, tuple[str, any]] = {
    "image/png":  (".png",  lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/jpeg": (".jpg",  lambda b: b.startswith(b"\xff\xd8\xff")),
    "image/webp": (".webp", lambda b: len(b) > 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
}


# ── Categories ────────────────────────────────────────────────────────────────

@router.get("/categories")
def list_categories(db: Session = Depends(get_db), u: User = Depends(current_user)):
    return [
        {"id": c.id, "name": c.name}
        for c in db.scalars(select(Category).where(Category.active.is_(True))).all()
    ]


@router.post("/categories")
def add_category(body: CategoryBody, db: Session = Depends(get_db), u: User = Depends(manager)):
    name = body.name.strip()
    if len(name) < 2:
        raise HTTPException(400, "Tên danh mục phải có ít nhất 2 ký tự.")
    c = Category(name=name)
    db.add(c)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Danh mục đã tồn tại")
    return {"id": c.id, "name": c.name}


@router.put("/categories/{category_id}")
def update_category(
    category_id: int,
    body: CategoryBody,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    category = db.get(Category, category_id)
    if not category or not category.active:
        raise HTTPException(404, "Không tìm thấy danh mục.")
    category.name = body.name.strip()
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Tên danh mục đã tồn tại.")
    return {"id": category.id, "name": category.name}


# ── Products ──────────────────────────────────────────────────────────────────

@router.get("/products")
def list_products(
    q: str = "",
    active_only: bool = True,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    stmt = select(Product).where(Product.name.contains(q) | Product.sku.contains(q))
    if active_only:
        stmt = stmt.where(Product.active.is_(True))
    return [
        {
            "id": p.id, "sku": p.sku, "name": p.name,
            "category_id": p.category_id, "unit": p.unit,
            "cost_price": float(p.cost_price), "sell_price": float(p.sell_price),
            "stock_qty": p.stock_qty, "low_stock_threshold": p.low_stock_threshold,
            "active": p.active, "image_path": p.image_path,
        }
        for p in db.scalars(stmt.order_by(Product.name)).all()
    ]


@router.post("/products")
def add_product(
    b: ProductBody,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    if db.scalar(select(Product).where(Product.sku == b.sku)):
        raise HTTPException(409, "Mã sản phẩm đã tồn tại")
    p = Product(**b.model_dump())
    db.add(p)
    db.flush()
    if p.stock_qty:
        db.add(StockTransaction(
            product_id=p.id, user_id=u.id,
            type="OPENING", quantity_delta=p.stock_qty, unit_cost=p.cost_price,
        ))
    db.commit()
    return {"id": p.id}


@router.put("/products/{pid}")
def update_product(
    pid: int,
    b: ProductBody,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    if b.sku != p.sku and db.scalar(select(Product).where(Product.sku == b.sku)):
        raise HTTPException(409, "Mã sản phẩm đã tồn tại")
    old_stock = p.stock_qty
    for k, v in b.model_dump().items():
        if k != "stock_qty":
            setattr(p, k, v)
    if b.stock_qty != old_stock:
        raise HTTPException(400, "Tồn kho chỉ được thay đổi qua chức năng nhập kho")
    db.commit()
    return {"ok": True}


@router.delete("/products/{pid}")
def disable_product(
    pid: int,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    p.active = False
    db.commit()
    return {"ok": True}


@router.post("/products/{pid}/activate")
def activate_product(
    pid: int,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    p.active = True
    db.commit()
    return {"ok": True}


# ── Product images ────────────────────────────────────────────────────────────

@router.get("/products/{pid}/image")
def get_product_image(
    pid: int,
    db: Session = Depends(get_db),
    u: User = Depends(current_user),
):
    product = db.get(Product, pid)
    if not product:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    image_file = (_UPLOAD_ROOT / product.image_path) if product.image_path else None
    if image_file and image_file.is_file():
        return FileResponse(image_file, headers={"Cache-Control": "private, max-age=300"})
    return FileResponse(
        _PLACEHOLDER,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.post("/products/{pid}/image")
async def upload_product_image(
    pid: int,
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    product = db.get(Product, pid)
    if not product:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    spec = _ALLOWED_IMAGES.get(image.content_type or "")
    if not spec:
        raise HTTPException(415, "Chỉ nhận ảnh PNG, JPEG hoặc WebP")
    data = await image.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Ảnh không được vượt quá 5 MB")
    if not spec[1](data):
        raise HTTPException(415, "Nội dung tệp không khớp định dạng ảnh")
    _UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{spec[0]}"
    (_UPLOAD_ROOT / filename).write_bytes(data)
    product.image_path = filename
    db.commit()
    return {"image_path": filename}
