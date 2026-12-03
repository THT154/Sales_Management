"""Controller for manager-created promotional voucher campaigns."""
from __future__ import annotations

from .base import BaseController
class PromotionController(BaseController):
    def __init__(self, api) -> None:
        super().__init__(api)

    def list(self) -> list[dict]:
        return self._get("/vouchers/manage")

    def create(self, data: dict) -> dict:
        return self._post("/vouchers", data)

    def close(self, code: str) -> dict:
        return self._post(f"/vouchers/{code}/close")
