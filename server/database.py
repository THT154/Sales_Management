"""SQLAlchemy declarative base and FastAPI session dependency."""
from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase, Session

from .config import SessionLocal


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


def get_db():
    """FastAPI dependency — yields a DB session and closes it on exit."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
