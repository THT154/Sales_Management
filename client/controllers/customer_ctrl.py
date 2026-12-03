"""CustomerController — danh sách, lịch sử mua hàng, CRUD."""
from __future__ import annotations

from .base import BaseController


class CustomerController(BaseController):

    def list(self, query: str = "") -> list[dict]:
        return self._get("/customers", q=query)

    def lookup_by_phone(self, phone: str) -> dict:
        return self._get("/customers/lookup", phone=phone)

    def history(self, customer_id: int) -> dict:
        return self._get(f"/customers/{customer_id}/history")

    def create(self, data: dict) -> dict:
        return self._post("/customers", data)

    def update(self, customer_id: int, data: dict) -> dict:
        return self._put(f"/customers/{customer_id}", data)
