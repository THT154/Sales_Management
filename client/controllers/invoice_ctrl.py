"""InvoiceController — tra cứu và lấy dữ liệu in hóa đơn."""
from __future__ import annotations

from .base import BaseController


class InvoiceController(BaseController):

    def list(self, query: str, start: str, end: str) -> list[dict]:
        return self._get("/invoices", q=query, start=start, end=end)

    def detail(self, invoice_id: int) -> dict:
        return self._get(f"/invoices/{invoice_id}")

    def cancel_pending(self, invoice_id: int) -> dict:
        return self._post(f"/sales/{invoice_id}/cancel-pending", {})

    def confirm_pending(self, invoice_id: int) -> dict:
        return self._post(f"/sales/{invoice_id}/confirm-payment", {"reference": None})

