"""User management endpoints."""
from __future__ import annotations

import re
import secrets
import string

from fastapi import APIRouter, Depends, HTTPException
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import manager
from ..models.user import Role, User
from ..schemas.sales import UserBody, UserUpdateBody

router = APIRouter(prefix="/users", tags=["users"])
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
STAFF_ROLE_CODES = ("MANAGER", "EMPLOYEE", "CASHIER", "SERVICE", "BARISTA", "INVENTORY")
_TEMP_PASSWORD_ALPHABET = string.ascii_letters + string.digits + "!@#$%"


def _temporary_password(length: int = 14) -> str:
    return "".join(secrets.choice(_TEMP_PASSWORD_ALPHABET) for _ in range(length))


@router.get("")
def list_users(db: Session = Depends(get_db), u: User = Depends(manager)):
    users = db.scalars(select(User)).all()
    return [
        {"id": x.id, "username": x.username, "full_name": x.full_name,
         "phone": x.phone or "", "email": x.email or "",
         "role": x.role.code, "active": x.active}
        for x in users if x.role.code != "ADMIN"
    ]


@router.post("")
def add_user(b: UserBody, db: Session = Depends(get_db), u: User = Depends(manager)):
    if b.role not in STAFF_ROLE_CODES:
        raise HTTPException(400, "Vai trò không hợp lệ")
    if u.role.code != "ADMIN" and b.role == "MANAGER":
        raise HTTPException(403, "Chỉ quản trị viên mới được tạo tài khoản quản lý.")
    if b.email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", b.email.strip()):
        raise HTTPException(400, "Địa chỉ email không hợp lệ.")
    role = db.scalar(select(Role).where(Role.code == b.role))
    if not role:
        raise HTTPException(400, "Vai trò chưa được cấu hình.")
    new_user = User(
        username=b.username,
        password_hash="",
        full_name=b.full_name.strip(),
        phone=b.phone.strip() if b.phone else None,
        email=b.email.strip().lower() if b.email else None,
        role_id=role.id,
        must_change_password=True,
    )
    temporary_password = _temporary_password()
    new_user.password_hash = _pwd.hash(temporary_password)
    db.add(new_user)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Tên đăng nhập đã tồn tại")
    return {"id": new_user.id, "temporary_password": temporary_password}


@router.put("/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdateBody,
    db: Session = Depends(get_db),
    actor: User = Depends(manager),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if actor.role.code != "ADMIN" and target.role.code in ("ADMIN", "MANAGER"):
        raise HTTPException(403, "Quản lý cửa hàng không thể sửa tài khoản quản lý hoặc quản trị viên.")
    if target.id == actor.id and body.role != target.role.code:
        raise HTTPException(400, "Không thể tự thay đổi chức vụ của tài khoản đang đăng nhập.")
    if body.role not in STAFF_ROLE_CODES:
        raise HTTPException(400, "Vai trò không hợp lệ.")
    if actor.role.code != "ADMIN" and body.role == "MANAGER":
        raise HTTPException(403, "Chỉ quản trị viên mới được gán chức vụ quản lý.")
    if body.email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", body.email.strip()):
        raise HTTPException(400, "Địa chỉ email không hợp lệ.")
    role = db.scalar(select(Role).where(Role.code == body.role))
    if not role:
        raise HTTPException(400, "Vai trò chưa được cấu hình.")
    target.full_name = body.full_name.strip()
    target.phone = body.phone.strip() if body.phone else None
    target.email = body.email.strip().lower() if body.email else None
    target.role_id = role.id
    db.commit()
    return {"ok": True}


@router.post("/{user_id}/reset-password")
def reset_user_password(
    user_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(manager),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if target.id == actor.id:
        raise HTTPException(400, "Dùng chức năng Đổi mật khẩu cho tài khoản của bạn.")
    if actor.role.code != "ADMIN" and target.role.code in ("ADMIN", "MANAGER"):
        raise HTTPException(403, "Quản lý cửa hàng chỉ được đặt lại mật khẩu nhân viên.")
    temporary_password = _temporary_password()
    target.password_hash = _pwd.hash(temporary_password)
    target.must_change_password = True
    db.commit()
    return {"ok": True, "temporary_password": temporary_password}
