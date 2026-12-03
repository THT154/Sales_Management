"""DashboardController — tải dữ liệu tổng quan."""
from __future__ import annotations

from .base import BaseController


class DashboardController(BaseController):

    def load(self) -> dict:
        return self._get("/dashboard")
