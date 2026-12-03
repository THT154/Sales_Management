"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
import warnings

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

_DEFAULT_SECRET = "development-only-change-this-secret"
_DEFAULT_DB_URL = (
    "mysql+pymysql://sales_app:change-me@127.0.0.1:2025"
    "/sales_management?charset=utf8mb4"
)

SECRET: str = os.getenv("APP_SECRET", _DEFAULT_SECRET)
ALGORITHM: str = "HS256"
DATABASE_URL: str = os.getenv("DATABASE_URL", _DEFAULT_DB_URL)

if SECRET == _DEFAULT_SECRET:
    warnings.warn(
        "⚠️  APP_SECRET chưa được thay đổi! "
        "Hãy đặt giá trị riêng trong .env trước khi triển khai.",
        stacklevel=2,
    )

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
