"""Create a realistic, repeatable three-month dataset for a neighborhood café.

Run from the project root with ``python -m server.seed_data``. The loader is
additive and transactional: it never clears or rewrites existing business data.
"""
from __future__ import annotations

import random
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from passlib.context import CryptContext
from sqlalchemy import select

from .config import SessionLocal
from .models import AuditLog, Category, Customer, Invoice, InvoiceDetail
from .models import Product, Role, StockTransaction, User


STORE_NAME = "Mộc Nhiên Coffee & Kitchen"
SEED_MARKER = "STORE_DATASET_90D_V1"
PASSWORDS = {
    "quanly.lan": "LanQuanLy@26",
    "thungan.minh": "ThuNgan@26",
    "thungan.ngoc": "ThuNgan@26",
    "phucvu.huy": "PhucVu@26",
    "phucvu.trang": "PhucVu@26",
    "phucvu.phuong": "PhucVu@26",
    "phache.linh": "PhaChe@26",
    "phache.khoa": "PhaChe@26",
    "kho.tuan": "KhoHang@26",
    "nhanvien.an": "NhanVien@26",
}

# sku, product name, category, unit, cost, selling price, low-stock threshold, popularity
CATALOG = [
    ("MN-CF-001", "Cà phê đen đá", "Cà phê", "ly", 8500, 26000, 12, 10),
    ("MN-CF-002", "Cà phê sữa đá", "Cà phê", "ly", 10500, 30000, 12, 12),
    ("MN-CF-003", "Bạc xỉu", "Cà phê", "ly", 12000, 34000, 10, 9),
    ("MN-CF-004", "Cà phê muối", "Cà phê", "ly", 14500, 39000, 10, 8),
    ("MN-CF-005", "Americano", "Cà phê", "ly", 10000, 32000, 10, 7),
    ("MN-CF-006", "Latte nóng", "Cà phê", "ly", 17500, 45000, 8, 6),
    ("MN-CF-007", "Cà phê cốt dừa", "Cà phê", "ly", 19000, 49000, 8, 6),
    ("MN-CF-008", "Cold brew cam sả", "Cà phê", "ly", 18000, 46000, 8, 4),
    ("MN-TE-001", "Trà đào cam sả", "Trà trái cây", "ly", 15000, 38000, 12, 10),
    ("MN-TE-002", "Trà vải hoa hồng", "Trà trái cây", "ly", 16000, 40000, 10, 7),
    ("MN-TE-003", "Trà tắc mật ong", "Trà trái cây", "ly", 9000, 27000, 12, 8),
    ("MN-TE-004", "Trà sen vàng", "Trà trái cây", "ly", 16500, 42000, 8, 5),
    ("MN-TE-005", "Trà chanh dây", "Trà trái cây", "ly", 13000, 35000, 10, 6),
    ("MN-MT-001", "Matcha latte", "Trà sữa & matcha", "ly", 19000, 46000, 8, 8),
    ("MN-MT-002", "Trà sữa ô long", "Trà sữa & matcha", "ly", 17000, 42000, 8, 7),
    ("MN-MT-003", "Trà sữa truyền thống", "Trà sữa & matcha", "ly", 15000, 38000, 10, 7),
    ("MN-JU-001", "Nước cam tươi", "Nước ép & đá xay", "ly", 21000, 48000, 8, 5),
    ("MN-JU-002", "Sinh tố bơ", "Nước ép & đá xay", "ly", 24000, 55000, 6, 4),
    ("MN-JU-003", "Chanh tuyết", "Nước ép & đá xay", "ly", 15000, 39000, 8, 4),
    ("MN-FD-001", "Bánh mì gà xé", "Đồ ăn nhẹ", "ổ", 19000, 39000, 10, 8),
    ("MN-FD-002", "Bánh mì trứng ốp la", "Đồ ăn nhẹ", "ổ", 15000, 32000, 10, 6),
    ("MN-FD-003", "Sandwich gà phô mai", "Đồ ăn nhẹ", "phần", 27000, 52000, 8, 5),
    ("MN-FD-004", "Khoai tây chiên", "Đồ ăn nhẹ", "phần", 18000, 39000, 8, 4),
    ("MN-CK-001", "Croissant bơ", "Bánh ngọt", "cái", 15000, 32000, 8, 6),
    ("MN-CK-002", "Bánh chuối yến mạch", "Bánh ngọt", "miếng", 17000, 35000, 8, 4),
    ("MN-CK-003", "Tiramisu", "Bánh ngọt", "miếng", 24000, 49000, 6, 5),
    ("MN-CK-004", "Cheesecake chanh dây", "Bánh ngọt", "miếng", 26000, 52000, 6, 4),
    ("MN-EX-001", "Nước suối Aquafina", "Đồ uống đóng chai", "chai", 5000, 15000, 18, 3),
    ("MN-EX-002", "Sữa tươi thêm", "Topping", "phần", 5000, 10000, 10, 3),
    ("MN-EX-003", "Trân châu đen", "Topping", "phần", 4000, 9000, 10, 4),
]

STAFF = [
    ("quanly.lan", "Nguyễn Thùy Lan", "MANAGER"),
    ("thungan.minh", "Trần Hoàng Minh", "CASHIER"),
    ("thungan.ngoc", "Lê Bảo Ngọc", "CASHIER"),
    ("phucvu.huy", "Phạm Quang Huy", "SERVICE"),
    ("phucvu.trang", "Nguyễn Khánh Trang", "SERVICE"),
    ("phucvu.phuong", "Võ Minh Phương", "SERVICE"),
    ("phache.linh", "Đặng Ngọc Linh", "BARISTA"),
    ("phache.khoa", "Bùi Đăng Khoa", "BARISTA"),
    ("kho.tuan", "Lê Anh Tuấn", "INVENTORY"),
    ("nhanvien.an", "Phan Hải An", "EMPLOYEE"),
]

FIRST_NAMES = [
    "Minh Anh", "Quốc Bảo", "Thu Hà", "Gia Huy", "Ngọc Mai", "Hoàng Nam",
    "Khánh Linh", "Tuấn Kiệt", "Bảo Trân", "Đức Anh", "Phương Thảo", "Thanh Tùng",
    "Hải Yến", "Nhật Minh", "Thùy Dương", "Quang Vinh", "Diệu Nhi", "Trọng Nghĩa",
    "Kim Ngân", "Anh Khoa", "Hoài An", "Đình Phúc", "Mỹ Linh", "Văn Khải",
]
LAST_NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Võ", "Đặng", "Bùi", "Đỗ", "Ngô"]
ADDRESSES = [
    "Phường Bến Nghé, Quận 1, TP. Hồ Chí Minh",
    "Phường Đa Kao, Quận 1, TP. Hồ Chí Minh",
    "Phường 7, Quận 3, TP. Hồ Chí Minh",
    "Phường 14, Quận 10, TP. Hồ Chí Minh",
    "Phường 2, Quận Bình Thạnh, TP. Hồ Chí Minh",
    "Phường Thảo Điền, TP. Thủ Đức, TP. Hồ Chí Minh",
    "Phường Tân Định, Quận 1, TP. Hồ Chí Minh",
]


def _month_key(day: date) -> tuple[int, int]:
    return day.year, day.month


def _get_or_create_role(db, code: str) -> Role:
    role = db.scalar(select(Role).where(Role.code == code))
    if role is None:
        role = Role(code=code)
        db.add(role)
        db.flush()
    return role


def _get_or_create_user(db, username: str, full_name: str, role: Role, password: str, pwd) -> User:
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(
            username=username,
            password_hash=pwd.hash(password),
            full_name=full_name,
            role_id=role.id,
            active=True,
            must_change_password=True,
        )
        db.add(user)
        db.flush()
    return user


def _catalog_customers(db, rng: random.Random) -> list[Customer]:
    customers = []
    for index in range(72):
        phone = f"0938{index + 120000:06d}"
        customer = db.scalar(select(Customer).where(Customer.phone == phone))
        if customer is None:
            first = FIRST_NAMES[index % len(FIRST_NAMES)]
            last = LAST_NAMES[(index * 7) % len(LAST_NAMES)]
            customer = Customer(
                name=f"{last} {first}", phone=phone,
                address=rng.choice(ADDRESSES),
            )
            db.add(customer)
            db.flush()
        customers.append(customer)
    return customers


def seed() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rng = random.Random(20261202)
    pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
    db = SessionLocal()
    try:
        if db.scalar(select(AuditLog.id).where(AuditLog.action == SEED_MARKER).limit(1)):
            print(f"Dữ liệu cho {STORE_NAME} đã được khởi tạo trước đó; không thay đổi database.")
            return

        role_codes = ("ADMIN", "MANAGER", "EMPLOYEE", "CASHIER", "SERVICE", "BARISTA", "INVENTORY")
        roles = {code: _get_or_create_role(db, code) for code in role_codes}
        admin = db.scalar(select(User).where(User.username == "admin"))
        if admin is None:
            admin = _get_or_create_user(db, "admin", "Chủ cửa hàng", roles["ADMIN"], "ChuCuaHang@26", pwd)

        staff = {
            username: _get_or_create_user(db, username, name, roles[role], PASSWORDS[username], pwd)
            for username, name, role in STAFF
        }
        category_names = sorted({row[2] for row in CATALOG})
        categories = {}
        for name in category_names:
            category = db.scalar(select(Category).where(Category.name == name))
            if category is None:
                category = Category(name=name, active=True)
                db.add(category)
                db.flush()
            categories[name] = category

        products = {}
        for sku, name, category_name, unit, cost, price, threshold, _weight in CATALOG:
            product = db.scalar(select(Product).where(Product.sku == sku))
            if product is None:
                product = Product(
                    sku=sku, name=name, category_id=categories[category_name].id,
                    unit=unit, cost_price=Decimal(cost), sell_price=Decimal(price),
                    stock_qty=0, low_stock_threshold=threshold, active=True,
                )
                db.add(product)
                db.flush()
            elif product.name != name:
                raise RuntimeError(f"Mã hàng {sku} đã tồn tại với tên khác; đã dừng để bảo toàn dữ liệu.")
            products[sku] = product

        customers = _catalog_customers(db, rng)
        db.flush()

        today = date.today()
        start_day = today - timedelta(days=89)
        manager_user = staff["quanly.lan"]
        cashiers = [staff["thungan.minh"], staff["thungan.ngoc"]]
        servers = [staff["phucvu.huy"], staff["phucvu.trang"], staff["phucvu.phuong"]]
        seller_pool = cashiers * 7 + servers * 2 + [manager_user]
        catalog = [row for row in CATALOG]
        weights = [row[7] for row in catalog]
        orders: list[tuple[Invoice, list[tuple[Product, int]], bool]] = []
        sold_by_month: dict[tuple[int, int], dict[str, int]] = {}
        daily_sequence: dict[date, int] = {}
        clock_now = datetime.now().replace(second=0, microsecond=0)

        day = start_day
        while day <= today:
            month_age = (day.year - start_day.year) * 12 + day.month - start_day.month
            tickets = rng.randint(20, 27) + min(month_age, 2) * 2
            if day.weekday() >= 5:
                tickets += rng.randint(3, 7)
            if day == today:
                tickets = min(tickets, 18)

            for _ in range(tickets):
                hour = rng.choices([8, 10, 12, 15, 17, 19, 20], [12, 10, 17, 12, 16, 18, 15], k=1)[0]
                created_at = datetime.combine(day, time(hour, rng.randrange(0, 60)))
                if day == today and created_at > clock_now:
                    created_at = clock_now
                daily_sequence[day] = daily_sequence.get(day, 0) + 1
                invoice_no = f"MN-{day:%y%m%d}-{daily_sequence[day]:03d}"

                num_choices = rng.choices([1, 2, 3, 4], [20, 45, 27, 8], k=1)[0]
                chosen = rng.choices(catalog, weights=weights, k=num_choices)
                quantities: dict[str, int] = {}
                for item in chosen:
                    sku = item[0]
                    quantities[sku] = quantities.get(sku, 0) + (2 if rng.random() < 0.08 else 1)
                lines = [(products[sku], qty) for sku, qty in quantities.items()]
                subtotal = sum(product.sell_price * quantity for product, quantity in lines)
                customer = rng.choice(customers) if rng.random() < 0.38 else None
                discount = Decimal("0")
                if customer and rng.random() < 0.14:
                    discount = Decimal(rng.choice([3000, 5000, 7000]))
                discount = min(discount, subtotal)
                is_void = rng.random() < 0.008
                invoice = Invoice(
                    invoice_no=invoice_no,
                    customer_id=customer.id if customer else None,
                    employee_id=rng.choice(seller_pool).id,
                    status="VOID" if is_void else "PAID",
                    subtotal=subtotal,
                    discount=discount,
                    total=subtotal - discount,
                    created_at=created_at,
                    voided_by=manager_user.id if is_void else None,
                    voided_at=created_at + timedelta(minutes=5) if is_void else None,
                    void_reason="Khách đổi món trước khi nhận đồ" if is_void else None,
                )
                orders.append((invoice, lines, is_void))
                if not is_void:
                    month_sales = sold_by_month.setdefault(_month_key(day), {})
                    for product, quantity in lines:
                        month_sales[product.sku] = month_sales.get(product.sku, 0) + quantity
            day += timedelta(days=1)

        db.add_all([invoice for invoice, _lines, _is_void in orders])
        db.flush()

        detail_rows = []
        transactions = []
        for invoice, lines, is_void in orders:
            for product, quantity in lines:
                line_total = product.sell_price * quantity
                detail_rows.append(InvoiceDetail(
                    invoice_id=invoice.id,
                    product_id=product.id,
                    product_name_snapshot=product.name,
                    quantity=quantity,
                    unit_price=product.sell_price,
                    unit_cost_snapshot=product.cost_price,
                    line_total=line_total,
                ))
                transactions.append(StockTransaction(
                    product_id=product.id, user_id=invoice.employee_id,
                    type="SALE", quantity_delta=-quantity,
                    invoice_id=invoice.id, note=invoice.invoice_no,
                    created_at=invoice.created_at,
                ))
                if is_void:
                    transactions.append(StockTransaction(
                        product_id=product.id, user_id=manager_user.id,
                        type="SALE_VOID", quantity_delta=quantity,
                        invoice_id=invoice.id, note="Hoàn tồn khi hủy hóa đơn",
                        created_at=invoice.voided_at,
                    ))
        db.add_all(detail_rows)

        # Replenishment records balance paid sales month by month, leaving the
        # configured on-hand stock as a believable current snapshot.
        for index, (sku, _name, _category, _unit, cost, _price, threshold, _weight) in enumerate(catalog):
            if index in (7, 10, 23):
                ending_stock = rng.randint(1, max(2, threshold - 1))
            else:
                ending_stock = rng.randint(max(8, threshold), max(22, threshold * 3))
            product = products[sku]
            product.stock_qty = ending_stock
            opening_day = datetime.combine(start_day, time(5, 30))
            transactions.append(StockTransaction(
                product_id=product.id, user_id=manager_user.id,
                type="OPENING", quantity_delta=ending_stock,
                unit_cost=Decimal(cost), note="Số dư đầu kỳ",
                created_at=opening_day,
            ))
            month_cursor = date(start_day.year, start_day.month, 1)
            while month_cursor <= today:
                month_key = _month_key(month_cursor)
                received = sold_by_month.get(month_key, {}).get(sku, 0)
                if received:
                    receive_day = max(start_day, month_cursor)
                    transactions.append(StockTransaction(
                        product_id=product.id, user_id=staff["kho.tuan"].id,
                        type="RECEIVE", quantity_delta=received,
                        unit_cost=Decimal(cost),
                        note=f"Nhập bổ sung tháng {month_cursor.month:02d}/{month_cursor.year}",
                        created_at=datetime.combine(receive_day, time(6, 0)),
                    ))
                next_month = month_cursor.replace(day=28) + timedelta(days=4)
                month_cursor = next_month.replace(day=1)

        db.add_all(transactions)
        db.add(AuditLog(
            user_id=admin.id, action=SEED_MARKER,
            entity_type="store_dataset", entity_id=None,
        ))
        db.commit()

        total_revenue = sum(invoice.total for invoice, _lines, _void in orders if invoice.status == "PAID")
        print(f"Đã nạp dữ liệu cho {STORE_NAME}.")
        print(f"Khoảng thời gian: {start_day:%d/%m/%Y} – {today:%d/%m/%Y}")
        print(f"Sản phẩm: {len(products)} | Khách hàng: {len(customers)} | Hóa đơn: {len(orders):,}")
        print(f"Doanh thu đã thanh toán: {total_revenue:,.0f} ₫")
        print("Tài khoản nhân viên đã khởi tạo: " + ", ".join(PASSWORDS))
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
