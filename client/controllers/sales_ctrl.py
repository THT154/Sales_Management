"""SalesController — POS: danh mục, giỏ hàng, thanh toán."""
from __future__ import annotations

from ..models.entities import CartModel
from .base import BaseController
from .product_ctrl import ProductController


class SalesController(BaseController):

    def __init__(self, api, product_controller: ProductController) -> None:
        super().__init__(api)
        self._products = product_controller

    # Delegate image loading to the shared ProductController so the cache
    # is shared between the POS page and the Product management page.
    def image(self, product_id: int) -> bytes:
        return self._products.image(product_id)

    def products(self, query: str = "") -> list[dict]:
        return self._get("/products", q=query)

    def customers(self) -> list[dict]:
        return self._get("/customers")

    def customer_by_phone(self, phone: str) -> dict:
        return self._get("/customers/lookup", phone=phone)

    def create_customer(self, data: dict) -> dict:
        return self._post("/customers", data)

    def vouchers(self, customer_id: int | None = None) -> list[dict]:
        return self._get("/vouchers", customer_id=customer_id)

    def validate_voucher(self, code: str, subtotal: float, customer_id: int | None = None) -> dict:
        return self._post("/vouchers/validate", {
            "code": code, "subtotal": subtotal, "customer_id": customer_id,
        })

    def prepare_checkout(self, customer_id: int | None, voucher_code: str | None, cart: CartModel) -> dict:
        return self._post("/sales", {
            "customer_id": customer_id,
            "voucher_code": voucher_code,
            "items": cart.sale_items(),
        })

    def confirm_payment(self, invoice_id: int, reference: str | None = None) -> dict:
        return self._post(f"/sales/{invoice_id}/confirm-payment", {"reference": reference})

    def cancel_pending(self, invoice_id: int) -> dict:
        return self._post(f"/sales/{invoice_id}/cancel-pending")

    def invoice_detail(self, invoice_id: int) -> dict:
        return self._get(f"/invoices/{invoice_id}")
