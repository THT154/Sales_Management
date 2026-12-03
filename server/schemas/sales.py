from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CustomerBody(BaseModel):
    name: str
    phone: Optional[str] = None
    address: Optional[str] = None


class ItemBody(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class SaleBody(BaseModel):
    customer_id: Optional[int] = None
    voucher_code: Optional[str] = Field(default=None, max_length=40)
    items: list[ItemBody]


class VoucherCheckBody(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    subtotal: float = Field(gt=0)
    customer_id: Optional[int] = None


class VoucherBody(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=120)
    discount_type: str
    value: float = Field(gt=0)
    min_subtotal: float = Field(default=0, ge=0)
    max_discount: Optional[float] = Field(default=None, gt=0)
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    usage_limit: Optional[int] = Field(default=None, gt=0)
    customer_id: Optional[int] = None


class PaymentConfirmBody(BaseModel):
    reference: Optional[str] = Field(default=None, max_length=100)


class UserBody(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    full_name: str = Field(min_length=2, max_length=120)
    role: str = Field(min_length=2, max_length=24)
    phone: Optional[str] = Field(default=None, max_length=24)
    email: Optional[str] = Field(default=None, max_length=160)


class UserUpdateBody(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    role: str
    phone: Optional[str] = Field(default=None, max_length=24)
    email: Optional[str] = Field(default=None, max_length=160)


