"""InventoryController — tồn kho, nhập hàng, lịch sử kho."""
from __future__ import annotations

from .base import BaseController
from .product_ctrl import ProductController


class InventoryController(BaseController):

    def __init__(self, api, product_controller: ProductController) -> None:
        super().__init__(api)
        self._products = product_controller

    def image(self, product_id: int) -> bytes:
        return self._products.image(product_id)

    def products(self) -> list[dict]:
        return self._get("/products", active_only="false")

    def catalog(self) -> dict:
        """Return the current product inventory for the stock table."""
        return {"products": self.products()}

    def history(self) -> list[dict]:
        return self._get("/inventory/history")

    def receive(self, product_id: int, quantity: int, unit_cost: float, note: str) -> dict:
        if product_id <= 0:
            raise ValueError("Sản phẩm không hợp lệ.")
        if int(quantity) <= 0:
            raise ValueError("Số lượng nhập phải lớn hơn 0.")
        if float(unit_cost) < 0:
            raise ValueError("Giá vốn không được âm.")
        clean_note = (note or "").strip()[:240]
        return self._post(
            f"/inventory/{product_id}/receive",
            {"quantity": int(quantity), "unit_cost": float(unit_cost), "note": clean_note},
        )
