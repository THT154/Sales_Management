"""Client-side domain models; independent of widgets and HTTP transport."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SessionUser:
    id: int
    username: str
    full_name: str
    role: str
    must_change_password: bool = False

    @classmethod
    def from_payload(cls, data: dict) -> "SessionUser":
        return cls(id=int(data["id"]), username=data["username"],
                   full_name=data["full_name"], role=data["role"],
                   must_change_password=bool(data.get("must_change_password", False)))


@dataclass
class CartLine:
    product: dict
    quantity: int

    @property
    def line_total(self) -> float:
        return float(self.product["sell_price"]) * self.quantity


class CartModel:
    """POS cart state and calculations, separate from its table widget."""
    def __init__(self): self._lines: dict[int, CartLine] = {}

    def add(self, product: dict, quantity: int) -> None:
        product_id=int(product["id"])
        old=self._lines.get(product_id)
        self._lines[product_id]=CartLine(product, quantity + (old.quantity if old else 0))

    def remove(self, product_id: int) -> None: self._lines.pop(int(product_id), None)
    def quantity(self, product_id: int) -> int: return self._lines.get(int(product_id), CartLine({},0)).quantity
    def set_quantity(self, product_id: int, quantity: int) -> None:
        product_id=int(product_id)
        if quantity <= 0: self.remove(product_id)
        elif product_id in self._lines: self._lines[product_id].quantity=quantity
    def clear(self) -> None: self._lines.clear()
    def __bool__(self) -> bool: return bool(self._lines)
    def __iter__(self): return iter(self._lines.items())
    @property
    def subtotal(self) -> float: return sum(line.line_total for line in self._lines.values())
    def rows(self) -> list[dict]:
        return [{"product_id":pid,"name":line.product["name"],"quantity":line.quantity,
                 "sell_price":line.product["sell_price"],"total":line.line_total}
                for pid,line in self._lines.items()]
    def sale_items(self) -> list[dict]:
        return [{"product_id":pid,"quantity":line.quantity} for pid,line in self._lines.items()]
