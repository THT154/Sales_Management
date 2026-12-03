"""ReportController — thống kê doanh thu, xuất Excel."""
from __future__ import annotations

from .base import BaseController


class ReportController(BaseController):

    def load(self, start: str, end: str) -> dict:
        return self._get("/reports", start=start, end=end)

    def export_excel(self, start: str, end: str) -> bytes:
        return self._get("/reports/export", start=start, end=end)
