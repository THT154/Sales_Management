"""UserController — liệt kê và tạo tài khoản nhân viên / quản lý."""
from __future__ import annotations

from .base import BaseController


class UserController(BaseController):

    def list(self) -> list[dict]:
        return self._get("/users")

    def create(self, data: dict) -> dict:
        return self._post("/users", data)

    def update(self, user_id: int, data: dict) -> dict:
        return self._put(f"/users/{user_id}", data)

    def reset_password(self, user_id: int) -> dict:
        return self._post(f"/users/{user_id}/reset-password", {})
