# SalesHub — Hướng dẫn Review Code

> Tài liệu này dành cho lập trình viên mới tham gia dự án.  
> Đọc từ trên xuống theo thứ tự: **kiến trúc → server → client → quy ước**.

---

## 1. Tổng quan hệ thống

SalesHub là ứng dụng quản lý bán hàng cho cửa hàng bán lẻ, chạy trên mạng LAN nội bộ.

```
┌─────────────────────┐   HTTP/JSON (Bearer JWT)   ┌──────────────────────┐   SQLAlchemy   ┌──────────────┐
│  PyQt5 Desktop App  │  ─────────────────────────▶ │  FastAPI + uvicorn   │ ─────────────▶ │  MySQL 8.x   │
│  (Windows 10/11)    │  ◀─────────────────────────  │  server/main.py      │ ◀─────────────  │  InnoDB      │
└─────────────────────┘                             └──────────────────────┘                └──────────────┘
   máy trạm / máy chủ                                      máy chủ                              máy chủ
```

**Hai chế độ chạy:**
- `python run_desktop.py` — máy chủ: khởi động uvicorn (nền) + PyQt5 UI cùng process
- `python -m client.main` — máy trạm: chỉ UI, trỏ `CLIENT_API_URL` vào máy chủ

---

## 2. Cấu trúc thư mục

```
Sales_Management/
├── run_desktop.py              # Entry point duy nhất cho máy chủ
├── requirements.txt
├── .env / .env.example
│
├── server/                     # Backend FastAPI
│   ├── main.py                 # Khởi tạo app + include_router + startup hook
│   ├── config.py               # SECRET, engine, SessionLocal
│   ├── database.py             # Base (DeclarativeBase), get_db() dependency
│   ├── dependencies.py         # current_user(), manager() — JWT auth
│   ├── models/                 # SQLAlchemy ORM models (tách theo domain)
│   │   ├── user.py             # Role, User
│   │   ├── product.py          # Category, Product
│   │   └── sales.py            # Customer, Invoice, InvoiceDetail,
│   │                           #   StockTransaction, AuditLog
│   ├── schemas/                # Pydantic request bodies (tách theo domain)
│   │   ├── auth.py             # LoginBody, PasswordBody
│   │   ├── product.py          # ProductBody, ReceiveBody
│   │   └── sales.py            # CustomerBody, SaleBody, VoidBody, UserBody
│   └── routers/                # Một file = một domain endpoint
│       ├── auth.py             # POST /auth/login, GET /auth/me, ...
│       ├── products.py         # GET/POST/PUT/DELETE /products, /categories
│       ├── customers.py        # GET/POST/PUT /customers, GET /{id}/history
│       ├── sales.py            # POST /sales
│       ├── invoices.py         # GET/POST /invoices, export.csv, /{id}/void
│       ├── inventory.py        # POST /inventory/{id}/receive, GET /history
│       ├── dashboard.py        # GET /dashboard
│       ├── reports.py          # GET /reports, GET /reports/export
│       └── users.py            # GET/POST /users
│
├── client/                     # Frontend PyQt5
│   ├── main.py                 # Composition root — wires Api + Controllers + Views
│   ├── qt_setup.py             # Phải import ĐẦU TIÊN — pin Qt plugin path (Windows)
│   ├── api.py                  # HTTP client: Bearer token, timeout, error handling
│   ├── models/
│   │   └── entities.py         # SessionUser, CartLine, CartModel (không phụ thuộc PyQt5)
│   ├── styles/                 # Design system
│   │   ├── colors.py           # Colors — toàn bộ palette dưới dạng class constants
│   │   ├── icons.py            # AppIcons — qtawesome FA6 icon factory
│   │   └── theme.py            # build_stylesheet() — QSS string từ Colors tokens
│   ├── controllers/            # MVC Controller layer
│   │   ├── base.py             # BaseController — _get/_post/_put/_delete + cache
│   │   ├── auth_ctrl.py
│   │   ├── dashboard_ctrl.py
│   │   ├── product_ctrl.py     # + image cache (_cache_get/set/delete)
│   │   ├── customer_ctrl.py
│   │   ├── sales_ctrl.py
│   │   ├── invoice_ctrl.py
│   │   ├── inventory_ctrl.py
│   │   ├── report_ctrl.py
│   │   ├── user_ctrl.py
│   │   └── __init__.py         # AppControllers — composition root (duy nhất public API)
│   ├── resources/              # SVG assets tĩnh
│   │   ├── saleshub_login_left.svg
│   │   ├── product_placeholder.svg
│   │   └── check.svg
│   └── views/                  # MVC View layer
│       ├── launch.py           # launch() — apply theme + login dialog + MainWindow
│       ├── login_dialog.py     # LoginDialog(QDialog)
│       ├── main_window.py      # MainWindow(QMainWindow) + sidebar navigation
│       ├── worker.py           # ApiWorker(QThread) — async HTTP call helper
│       ├── components/         # Reusable base widgets
│       │   ├── base_page.py    # BasePage — run_async, table helpers
│       │   ├── crud_page.py    # CrudPage(BasePage) — abstract list page
│       │   ├── base_dialog.py  # BaseFormDialog(QDialog) — form + validate
│       │   ├── stat_card.py    # StatCard — KPI badge widget
│       │   └── chart_widget.py # ChartWidget — Matplotlib canvas wrapper
│       └── pages/              # Feature pages (kế thừa BasePage hoặc CrudPage)
│           ├── dashboard_page.py
│           ├── product_page.py
│           ├── customer_page.py
│           ├── sales_page.py   # + ProductCard widget
│           ├── invoice_page.py
│           ├── inventory_page.py
│           ├── report_page.py
│           └── user_page.py
│
├── database/
│   ├── schema.sql              # DDL — tạo DB, user, 8 bảng InnoDB
│   └── seed.sql                # Dữ liệu demo (idempotent, chạy được nhiều lần)
│
├── uploads/products/           # Ảnh sản phẩm do user upload (UUID filename)
└── docs/
    └── CODE_REVIEW.md          # File này
```

---

## 3. Quy tắc phụ thuộc (Dependency Rules)

```
View  ──→  Controller  ──→  Api  ──→  Server
 │              │
 │         (không có widget)
 │
(không gọi API trực tiếp)
```

| Lớp | Được phép | Không được phép |
|---|---|---|
| **View** (`views/`) | Gọi controller methods, render dữ liệu | Import `Api`, gọi HTTP trực tiếp |
| **Controller** (`controllers/`) | Gọi `BaseController._get/post/put/delete` | Import bất kỳ widget PyQt5 nào |
| **Model** (`models/entities.py`) | Pure Python dataclass | Import PyQt5, Api, controllers |
| **Api** (`api.py`) | HTTP transport, Bearer token | Business logic, widget |

---

## 4. Luồng khởi động

```
run_desktop.py
  ├── khởi động uvicorn Server (daemon thread)
  ├── poll GET /health mỗi 0.4s (timeout 45s)
  │       5s đầu: im lặng; sau 5s in dấu "." cho đến khi sẵn sàng
  └── [healthy] → client.main.main()
                      ├── import qt_setup  ← BẮT BUỘC ĐẦU TIÊN
                      ├── QApplication(sys.argv)
                      ├── Api()
                      ├── AppControllers(api, settings)
                      └── launch(app, controllers)
                              ├── app.setStyleSheet(build_stylesheet())
                              ├── LoginDialog.exec_()
                              └── MainWindow(controllers, user).show()
```

> **Quan trọng:** `client/qt_setup.py` phải là import đầu tiên trong `client/main.py`.  
> Nó pin đường dẫn Qt platform plugin trước khi `QApplication` được tạo.  
> Bỏ qua → crash "Could not find the Qt platform plugin windows".

---

## 5. Hướng dẫn thêm tính năng mới

### 5.1 Thêm một endpoint mới phía server

1. Thêm ORM model vào `server/models/` nếu cần bảng mới.
2. Thêm Pydantic schema vào `server/schemas/` tương ứng.
3. Tạo hoặc mở file router phù hợp trong `server/routers/`.
4. Đăng ký router trong `server/main.py` bằng `app.include_router(...)`.
5. Thêm migration thủ công vào `startup()` trong `server/main.py` nếu thay đổi schema.

### 5.2 Thêm một trang UI mới

1. Tạo file `client/views/pages/ten_page.py`.
2. Kế thừa `BasePage` (nếu trang đặc thù) hoặc `CrudPage` (nếu là trang danh sách có search/add).
3. Implement `get_headers()`, `on_search()`, `open_create_dialog()` nếu kế thừa `CrudPage`.
4. Thêm controller tương ứng vào `client/controllers/`, export qua `AppControllers.__init__`.
5. Thêm trang vào `specs` trong `MainWindow.__init__` tại `client/views/main_window.py`.

### 5.3 Thêm controller mới

```python
# client/controllers/my_ctrl.py
from .base import BaseController

class MyController(BaseController):
    def list(self, query: str = "") -> list[dict]:
        return self._get("/my-endpoint", q=query)

    def create(self, data: dict) -> dict:
        return self._post("/my-endpoint", data)
```

Sau đó đăng ký vào `AppControllers.__init__`:
```python
self.my_feature = MyController(api)
```

### 5.4 Template CrudPage

```python
from client.views.components.crud_page import CrudPage

class MyPage(CrudPage):
    def __init__(self, controller, is_manager=False):
        super().__init__(controller, is_manager=is_manager,
                         search_placeholder="Tìm...", add_label="Thêm mới")
        self.heading("Tiêu đề trang", "Mô tả phụ")

    def get_headers(self) -> list[str]:
        return ["Cột 1", "Cột 2", "Cột 3"]

    def on_search(self, query: str) -> None:
        self.run_async(self.controller.list, self._on_data, None, query)

    def _on_data(self, rows: list[dict]) -> None:
        self.fill(self.t, rows, ["field1", "field2", "field3"])

    def open_create_dialog(self) -> None:
        # hiện dialog, gọi self.controller.create(), rồi self.refresh()
        pass
```

### 5.5 Template BaseFormDialog

```python
from PyQt5.QtWidgets import QLineEdit
from client.views.components.base_dialog import BaseFormDialog

class MyDialog(BaseFormDialog):
    def __init__(self, parent, data=None):
        super().__init__(parent, title="Thêm / Sửa")
        self.name = self.add_field("Tên", QLineEdit((data or {}).get("name", "")))
        self._finish()          # thêm nút Lưu / Hủy

    def validate(self) -> str | None:
        if not self.name.text().strip():
            return "Tên không được để trống"
        return None

    def get_data(self) -> dict:
        return {"name": self.name.text().strip()}
```

---

## 6. Async pattern — không bao giờ gọi API trực tiếp trên main thread

```python
# ❌ SAI — UI sẽ đóng băng đến khi HTTP trả về (tối đa 12s)
def refresh(self):
    data = self.controller.load()   # blocks main thread
    self._on_data(data)

# ✅ ĐÚNG — chạy trên QThread, kết quả về qua signal
def refresh(self):
    self.run_async(self.controller.load, self._on_data)

def _on_data(self, data: dict) -> None:
    # chạy trên main thread — an toàn để cập nhật widget
    self.label.setText(str(data["value"]))
```

`run_async` ở `BasePage`:
- Tự động gọi `set_loading(True)` → disable trang
- Khi worker xong: emit `result` → gọi `on_result`; hoặc emit `error` → hiện QMessageBox
- Khi finish: gọi `set_loading(False)` → enable lại trang

---

## 7. Design System

### 7.1 Màu sắc — `client/styles/colors.py`

| Token | Hex | Dùng cho |
|---|---|---|
| `NAVY` | `#103366` | Sidebar background |
| `PRIMARY` | `#237AE5` | Button, link, focus |
| `PRIMARY_LIGHT` | `#3C94F3` | Hover, chart |
| `BACKGROUND` | `#F7FAFD` | Page background |
| `WHITE` | `#FFFFFF` | Card, input |
| `TEXT_PRIMARY` | `#212B4D` | Body text |
| `TEXT_SECONDARY` | `#5E6C8A` | Label, caption |
| `TEXT_MUTED` | `#7C8AA4` | Placeholder, hint |
| `BORDER` | `#E0E7F1` | Card/input border |
| `SUCCESS` | `#4BB069` | Confirm, in-stock |
| `WARNING` | `#F69D37` | Low-stock, alert |
| `DANGER` | `#E5484D` | Error, void, delete |

**Quy tắc:** Luôn dùng `Colors.XXX` thay vì hard-code hex. Nếu cần thêm màu, thêm vào `Colors` trước.

### 7.2 Icon — `client/styles/icons.py`

Dùng **qtawesome Font Awesome 6 Solid** (`fa6s.*`).

```python
# Action icon (toolbar, button)
AppIcons.named("search")                    # QIcon, màu TEXT_SECONDARY
AppIcons.named("plus", color=Colors.WHITE)  # QIcon, màu trắng

# KPI badge icon
AppIcons.metric("revenue")   # QIcon màu SUCCESS, dùng trong StatCard

# Login form
AppIcons.user()     # username field
AppIcons.lock()     # password field
AppIcons.eye()      # show password
AppIcons.eye_off()  # hide password

# App logo (SVG custom — duy nhất không dùng FA6)
AppIcons.app_logo(size=42)
```

Tra cứu tên icon: https://fontawesome.com/icons?s=solid

### 7.3 Typography

Base font: **Segoe UI 13px** (set bởi `launch.py`).

| Scale | px | Dùng cho |
|---|---|---|
| xs | 11px | Version label, receipt fine print |
| sm | 12px | Caption, tag, table header |
| **base** | **13px** | **Body, input, table cell** |
| md | 14px | Nav button, section title |
| lg | 18–20px | Metric value (small card) |
| xl | 22px | Dashboard KPI value |
| xxl | 26px | Login title |

### 7.4 Button variants

```python
btn = QPushButton("Label")
btn.setProperty("variant", "secondary")  # trắng, border nhạt
btn.setProperty("variant", "success")    # xanh lá — thanh toán, nhập hàng
btn.setProperty("variant", "danger")     # đỏ — hủy, xóa, ngừng kinh doanh
# default (không set property) = PRIMARY xanh dương
```

### 7.5 StatCard

```python
card = StatCard(
    caption="Doanh thu tháng",
    icon_name="revenue",          # key trong AppIcons._METRIC
    tile_color="#DDF8E7",
    object_name="dashboardMetric",
    value_object_name="dashboardMetricValue",
)
layout.addWidget(card, stretch=1)
card.set_value(money(1_500_000))  # cập nhật giá trị động
```

### 7.6 ChartWidget

```python
chart = ChartWidget("Doanh thu 7 ngày", figsize=(5.4, 2.45), min_canvas_height=205)
layout.addWidget(chart, stretch=3)

# Vẽ
ax = chart.fresh_axes()          # xóa figure, trả về axes mới
chart.style_axes(ax)             # áp style chuẩn SalesHub
ax.plot(dates, values, color=Colors.CHART_BLUE)
chart.canvas.draw_idle()
```

---

## 8. Database

### 8.1 ERD tóm tắt

```
roles ──── users
           │  │
           │  └── invoices ──── invoice_details ──── products ──── categories
           │          │
           │          └── stock_transactions
           └── audit_logs
customers ──── invoices
```

### 8.2 Constraints quan trọng

| Constraint | Rule | Ý nghĩa |
|---|---|---|
| `ck_products_stock` | `stock_qty >= 0` | Không âm tồn kho |
| `ck_invoice_amounts` | `discount <= subtotal` | Giảm giá không vượt tiền hàng |
| `ck_detail_positive` | `quantity > 0` | Số lượng dương |

### 8.3 Snapshot pattern

`invoice_details` lưu `product_name_snapshot` và `unit_cost_snapshot` tại thời điểm bán.  
→ Sản phẩm đổi tên/giá sau này không làm sai lịch sử hóa đơn.

### 8.4 Stock transaction types

| Type | Khi nào | `quantity_delta` |
|---|---|---|
| `OPENING` | Tạo sản phẩm mới có tồn đầu | dương |
| `RECEIVE` | Nhập hàng | dương |
| `SALE` | Thanh toán POS | âm |
| `SALE_VOID` | Hủy hóa đơn | dương (hoàn kho) |

---

## 9. Phân quyền

### 9.1 Roles

| Role | Quyền |
|---|---|
| `EMPLOYEE` | Bán hàng, xem sản phẩm/khách/hóa đơn |
| `MANAGER` | Tất cả + CRUD sản phẩm, nhập kho, hủy hóa đơn, báo cáo, tạo tài khoản |
| `ADMIN` | Tất cả + tạo tài khoản MANAGER (không tạo được ADMIN khác) |

### 9.2 Server-side check (bắt buộc)

```python
# Mọi route cần quyền manager:
@router.post("/products")
def add_product(b: ProductBody, u: User = Depends(manager)):
    ...

# Mọi route chỉ cần đăng nhập:
@router.get("/products")
def list_products(u: User = Depends(current_user)):
    ...
```

### 9.3 Client-side ẩn/hiện (UX only, không phải security)

```python
# MainWindow — ẩn trang theo role
("Báo cáo", ReportPage(...), is_manager, "chart"),    # is_manager = ADMIN hoặc MANAGER
("Tài khoản", UserPage(...), user.role == "ADMIN", "user"),

# ProductPage — ẩn nút CRUD theo role
if is_manager:
    add_btn = QPushButton("Thêm sản phẩm")
```

---

## 10. Các thuật toán nghiệp vụ trọng yếu

### 10.1 Chống deadlock khi bán hàng

```python
# server/routers/sales.py — sell()
# Lock theo ID tăng dần → không bao giờ circular wait giữa 2 transaction
for product_id, quantity in sorted(quantities.items()):   # ← sorted
    p = db.scalar(select(Product).where(...).with_for_update())
```

### 10.2 N+1 query đã được fix

```python
# server/routers/invoices.py — list_invoices()
# Dùng JOIN thay vì loop db.get(User) + db.get(Customer)
emp = User.__table__.alias("emp")
stmt = (
    select(Invoice, emp.c.full_name, Customer.name)
    .join(emp, Invoice.employee_id == emp.c.id)
    .outerjoin(Customer, Invoice.customer_id == Customer.id)
    ...
)
# 1 query thay vì 1 + 2N queries
```

### 10.3 Image validation

```python
# server/routers/products.py — upload_product_image()
# Kiểm tra magic bytes, không tin Content-Type
_ALLOWED_IMAGES = {
    "image/png":  (".png",  lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/jpeg": (".jpg",  lambda b: b.startswith(b"\xff\xd8\xff")),
    "image/webp": (".webp", lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
}
```

---

## 11. Checklist review một Pull Request

Trước khi approve, kiểm tra:

- [ ] **MVC separation**: View không import `Api` trực tiếp; Controller không import widget PyQt5.
- [ ] **Async**: mọi lời gọi controller trong View đều qua `run_async()`, không gọi trực tiếp.
- [ ] **Colors**: dùng `Colors.XXX` thay vì chuỗi hex cứng.
- [ ] **Icons**: dùng `AppIcons.named("fa6-name")` hoặc `AppIcons.metric(...)`, không tự vẽ SVG.
- [ ] **Server auth**: endpoint nhạy cảm có `Depends(manager)` hoặc `Depends(current_user)`.
- [ ] **Transaction**: mọi thao tác ghi DB có `try/except HTTPException: db.rollback(); raise`.
- [ ] **Deadlock**: vòng lặp lock nhiều row thực hiện theo `sorted(ids)`.
- [ ] **Không hard-code** `datetime.utcnow()` → dùng `datetime.now(timezone.utc)`.
- [ ] **Compile check**: `python -m py_compile <file>` không lỗi.

---

## 12. Lệnh thường dùng khi phát triển

```powershell
# Activate venv (Windows PowerShell)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1

# Chạy ứng dụng (máy chủ — server + UI)
python run_desktop.py

# Chạy chỉ UI (máy trạm)
python -m client.main

# Chạy chỉ API server (không có UI — headless server)
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000

# Swagger UI để test API
http://localhost:8000/docs

# Syntax check một file
python -m py_compile client/views/pages/product_page.py

# Cài thêm package
pip install <package>
pip freeze > requirements.txt    # cập nhật requirements

# Nạp dữ liệu demo (sau khi chạy lần đầu để tạo bảng)
# Chạy database/seed.sql trong phpMyAdmin / MySQL Workbench
```

---

## 13. Biến môi trường (`.env`)

Sao chép `.env.example` thành `.env` và điền giá trị:

| Biến | Bắt buộc đổi | Mô tả |
|---|---|---|
| `APP_SECRET` | ✅ | JWT signing key — chuỗi ngẫu nhiên dài ≥ 32 ký tự |
| `DATABASE_URL` | ✅ | `mysql+pymysql://user:pass@host:port/dbname?charset=utf8mb4` |
| `SERVER_HOST` | Không | Bind address (mặc định `0.0.0.0`) |
| `SERVER_PORT` | Không | Port uvicorn (mặc định `8000`) |
| `CLIENT_API_URL` | Máy trạm | URL của server từ máy trạm (mặc định `http://127.0.0.1:8000`) |

> **Cảnh báo:** Server in warning khi `APP_SECRET` chưa được đổi.  
> `APP_SECRET` và `DATABASE_URL` không được commit vào git (đã có trong `.gitignore`).

---

## 14. Tài khoản mặc định (development only)

| Username | Password | Role |
|---|---|---|
| `admin` | `admin` | ADMIN |

> Password được **reset về `admin` mỗi lần server khởi động** trong môi trường dev.  
> Trước khi deploy production: xóa block `else:` trong `startup()` tại `server/main.py`.

---

*Cập nhật tài liệu này mỗi khi thêm module mới hoặc thay đổi kiến trúc.*
