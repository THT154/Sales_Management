"""AuthController — đăng nhập, ghi nhớ username, đổi mật khẩu."""
from __future__ import annotations

from ..models.entities import SessionUser
from .base import BaseController


class AuthController(BaseController):

    def __init__(self, api, settings) -> None:
        super().__init__(api)
        self.settings = settings

    @property
    def remembered_username(self) -> str:
        return self.settings.value("login/username", "", type=str)

    def login(self, username: str, password: str, remember: bool) -> SessionUser:
        user = SessionUser.from_payload(self.api.login(username.strip(), password))
        if remember:
            self.settings.setValue("login/username", username.strip())
        else:
            self.settings.remove("login/username")
        return user

    def change_password(self, old_password: str, new_password: str):
        return self._post(
            "/auth/change-password",
            {"old_password": old_password, "new_password": new_password},
        )
