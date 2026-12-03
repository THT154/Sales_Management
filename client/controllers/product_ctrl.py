"""ProductController — CRUD sản phẩm, upload ảnh, image cache."""
from __future__ import annotations

import mimetypes
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .base import BaseController


class ProductController(BaseController):
    @staticmethod
    def _placeholder_image() -> bytes:
        """Use the bundled no-image asset whenever a product has no upload."""
        path = Path(__file__).resolve().parents[1] / "resources" / "product_placeholder.png"
        try:
            return path.read_bytes()
        except OSError:
            return b""

    def list(self, query: str = "", active_only: bool = True) -> list[dict]:
        return self._get("/products", q=query, active_only=str(active_only).lower())

    def categories(self) -> list[dict]:
        return self._get("/categories")

    def create_category(self, name: str) -> dict:
        return self._post("/categories", {"name": name.strip()})

    def update_category(self, category_id: int, name: str) -> dict:
        return self._put(f"/categories/{category_id}", {"name": name.strip()})

    def list_with_images(self, query: str = "", active_only: bool = True) -> dict:
        """Fetch filtered rows, global stats rows and thumbnails off the UI thread."""
        with ThreadPoolExecutor(max_workers=3) as pool:
            products_future = pool.submit(self.list, query, active_only)
            categories_future = pool.submit(self.categories)
            all_products_future = (
                pool.submit(self.list, "", active_only) if query.strip() else None
            )
            products = products_future.result()
            categories = categories_future.result()
            all_products = all_products_future.result() if all_products_future else products

        image_products = [p for p in products if p.get("image_path")]

        def load_image(product: dict) -> tuple[int, bytes]:
            try:
                return product["id"], self.image(product["id"])
            except Exception:
                return product["id"], b""

        with ThreadPoolExecutor(max_workers=6) as pool:
            images = dict(pool.map(load_image, image_products))
        placeholder = self._placeholder_image()
        for product in products:
            images.setdefault(product["id"], placeholder)
        return {
            "products": products,
            "all_products": all_products,
            "categories": categories,
            "images": images,
        }

    def create(self, data: dict) -> dict:
        return self._post("/products", data)

    def create_with_image(self, data: dict, filepath: str = "") -> dict:
        result = self.create(data)
        if filepath:
            try:
                self.upload_image(result["id"], filepath)
            except Exception as exc:
                result["image_error"] = str(exc)
        return result

    def update(self, product_id: int, data: dict) -> dict:
        return self._put(f"/products/{product_id}", data)

    def update_with_image(self, product_id: int, data: dict, filepath: str = "") -> dict:
        result = self.update(product_id, data)
        if filepath:
            try:
                self.upload_image(product_id, filepath)
            except Exception as exc:
                result["image_error"] = str(exc)
        return result

    def deactivate(self, product_id: int) -> dict:
        return self._delete(f"/products/{product_id}")

    def activate(self, product_id: int) -> dict:
        return self._post(f"/products/{product_id}/activate")

    # ── Image cache ──────────────────────────────────────────────────

    def image(self, product_id: int) -> bytes:
        """Return image bytes; fetches from server on first call, then caches."""
        key = f"img:{product_id}"
        cached = self._cache_get(key)
        if cached is None:
            cached = self._get(f"/products/{product_id}/image")
            self._cache_set(key, cached)
        return cached

    def upload_image(self, product_id: int, filepath: str) -> dict:
        path = Path(filepath)
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        with path.open("rb") as stream:
            result = self.api.call(
                "POST",
                f"/products/{product_id}/image",
                files={"image": (path.name, stream, mime)},
            )
        self._cache_delete(f"img:{product_id}")
        return result
