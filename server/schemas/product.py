from typing import Optional
from pydantic import BaseModel, Field


class ProductBody(BaseModel):
    sku: str
    name: str
    category_id: Optional[int] = None
    unit: str = "cái"
    cost_price: float = Field(ge=0)
    sell_price: float = Field(ge=0)
    stock_qty: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=5, ge=0)


class CategoryBody(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class ReceiveBody(BaseModel):
    quantity: int = Field(gt=0)
    unit_cost: float = Field(ge=0)
    note: Optional[str] = None
