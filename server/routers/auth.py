"""Authentication endpoints: login, me, change-password."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from passlib.context import CryptContext
from jose import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import SECRET, ALGORITHM
from ..database import get_db
from ..dependencies import current_user, password_change_user
from ..models.user import User
from ..schemas.auth import LoginBody, PasswordBody

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _user_dict(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name,
            "role": u.role.code, "must_change_password": u.must_change_password}


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.username == body.username))
    if not u or not u.active or not pwd_ctx.verify(body.password, u.password_hash):
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")
    token = jwt.encode(
        {"sub": str(u.id), "exp": datetime.now(timezone.utc) + timedelta(hours=10)},
        SECRET,
        algorithm=ALGORITHM,
    )
    return {"access_token": token, "user": _user_dict(u)}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return _user_dict(u)


@router.post("/change-password")
def change_password(
    b: PasswordBody,
    db: Session = Depends(get_db),
    u: User = Depends(password_change_user),
):
    if not pwd_ctx.verify(b.old_password, u.password_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng")
    u.password_hash = pwd_ctx.hash(b.new_password)
    u.must_change_password = False
    db.commit()
    return {"ok": True}
