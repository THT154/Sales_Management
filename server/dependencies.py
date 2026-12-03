"""FastAPI dependency functions for authentication and authorization."""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import SECRET, ALGORITHM
from .database import get_db
from .models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def _token_user(token: str, db: Session) -> User:
    try:
        uid = int(jwt.decode(token, SECRET, algorithms=[ALGORITHM])["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ")
    user = db.get(User, uid)
    if not user or not user.active:
        raise HTTPException(401, "Tài khoản đã bị khóa")
    return user


def current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Decode the Bearer JWT and return the active User, or raise 401."""
    user = _token_user(token, db)
    if user.must_change_password:
        raise HTTPException(403, "Bạn cần đổi mật khẩu tạm trước khi tiếp tục.")
    return user


def password_change_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate while allowing the forced password update endpoint."""
    return _token_user(token, db)


def manager(u: User = Depends(current_user)) -> User:
    """Require ADMIN or MANAGER role, or raise 403."""
    if u.role.code not in ("ADMIN", "MANAGER"):
        raise HTTPException(403, "Bạn không có quyền thực hiện thao tác này")
    return u


def inventory_operator(u: User = Depends(current_user)) -> User:
    """Allow managers and inventory staff to receive stock and view history."""
    if u.role.code not in ("ADMIN", "MANAGER", "INVENTORY"):
        raise HTTPException(403, "Chỉ quản lý hoặc nhân viên kho được thao tác chức năng kho.")
    return u
