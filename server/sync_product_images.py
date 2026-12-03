"""Attach prepared catalog photos in ``image/`` to products by SKU.

Run from the project root with ``python -m server.sync_product_images``.
The operation is repeatable: it writes normalized JPEGs to uploads/products
and updates only products whose source file is a valid image.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps
from sqlalchemy import select

from .config import SessionLocal
from .models.product import Product


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_ROOT / "image"
UPLOAD_DIR = PROJECT_ROOT / "uploads" / "products"
MAX_IMAGE_SIZE = (1200, 1200)


def _source_for_sku(sku: str) -> Path | None:
    for suffix in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = SOURCE_DIR / f"{sku}{suffix}"
        if candidate.is_file():
            return candidate
    return None


def _write_jpeg(source: Path, destination: Path) -> None:
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original)
        if image.mode in ("RGBA", "LA") or "transparency" in image.info:
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, "white")
            background.paste(rgba, mask=rgba.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")
        image.thumbnail(MAX_IMAGE_SIZE, Image.Resampling.LANCZOS)
        image.save(destination, format="JPEG", quality=88, optimize=True, progressive=True)


def sync_product_images() -> tuple[int, list[str]]:
    """Normalize and attach valid images; return updated count and skipped SKUs."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    updated = 0
    skipped: list[str] = []

    with SessionLocal() as db:
        products = db.scalars(select(Product).order_by(Product.sku)).all()
        for product in products:
            source = _source_for_sku(product.sku)
            if source is None:
                skipped.append(f"{product.sku}: không có tệp nguồn")
                continue

            destination = UPLOAD_DIR / f"{product.sku}.jpg"
            try:
                _write_jpeg(source, destination)
            except (OSError, ValueError) as exc:
                skipped.append(f"{product.sku}: tệp không phải ảnh hợp lệ ({source.name})")
                continue

            product.image_path = destination.name
            updated += 1

        db.commit()
    return updated, skipped


if __name__ == "__main__":
    count, skipped_skus = sync_product_images()
    print(f"Đã gắn ảnh cho {count} sản phẩm.")
    if skipped_skus:
        print("Bỏ qua:")
        for item in skipped_skus:
            print(f"- {item}")
