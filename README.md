# SalesHub · Quản lý bán hàng qua LAN

Ứng dụng desktop PyQt5 cho cửa hàng bán lẻ. Client gọi HTTP API; chỉ Application Server kết nối MySQL. Backend thực hiện xác thực/phân quyền, giao dịch bán hàng và cập nhật kho trong transaction. Giao diện dùng tiếng Việt, Segoe UI, sidebar xanh đậm, điểm nhấn xanh dương, biểu đồ Matplotlib nhúng.

## Chức năng hiện có

- Đăng nhập JWT, hash mật khẩu bcrypt, vai trò quản trị, quản lý, thu ngân, phục vụ, pha chế, kho và nhân viên.
- Dashboard doanh thu, số hóa đơn, hàng bán, tồn kho, sản phẩm bán chạy, cảnh báo hàng sắp hết và hóa đơn hôm nay.
- Tìm kiếm/thêm/sửa/ngừng bán sản phẩm; quản lý danh mục; thêm/sửa khách hàng; POS tra cứu hoặc tạo khách theo SĐT, áp dụng voucher, giữ tồn kho trong lúc chờ thanh toán và xác nhận QR thủ công.
- Mỗi sản phẩm có thể lưu ảnh PNG/JPEG/WebP (tối đa 5 MB); sản phẩm chưa có ảnh hiển thị ảnh mặc định. Ảnh được lưu trên máy API trong `uploads/products`, không lưu nhị phân trong MySQL.
- Tra cứu và xem chi tiết hóa đơn, xuất hóa đơn PDF sau thanh toán; không hỗ trợ hoàn tiền hoặc hủy hóa đơn đã thanh toán. Giao dịch QR chờ thanh toán giữ tồn kho cho đến khi nhân viên xử lý; nhân viên có thể xác nhận hoặc hủy giao dịch chờ ở mục Hóa đơn, thao tác hủy sẽ hoàn lại lượng hàng đang giữ.
- Nhân viên kho được nhập hàng và xem lịch sử kho. Báo cáo doanh thu theo ngày, thống kê pandas/NumPy, biểu đồ Matplotlib nhúng và xuất Excel.
- Tài khoản nhân viên được cấp mật khẩu tạm; lần đăng nhập đầu tiên và mỗi lần đặt lại mật khẩu đều bắt buộc đổi mật khẩu.
- Server kiểm tra quyền trên các thao tác quản lý. Client không kết nối MySQL trực tiếp.

## Yêu cầu

Python 3.10–3.12, MySQL 8.x, Windows 10/11. MySQL phải cho phép kết nối từ Application Server. Máy trạm chỉ cần kết nối tới cổng API máy chủ.

## Cài đặt máy chủ và ứng dụng desktop chính

1. Tạo database và user. Từ MySQL Workbench hoặc `mysql -u root -p`, chạy `database/schema.sql`. Sửa mật khẩu `sales_app` trước khi đưa vào sử dụng.
2. Tạo môi trường Python trong thư mục dự án và cài thư viện:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Sao chép `.env.example` thành `.env`, đặt `DATABASE_URL` đúng host/cổng/user/password MySQL (mẫu dùng cổng 2025 cho XAMPP của dự án) và đặt `APP_SECRET` thành chuỗi ngẫu nhiên bí mật. `.env` không nên được chia sẻ.
   Để hiển thị QR cá nhân ở cửa sổ thanh toán, đặt ảnh QR ngân hàng của cửa hàng tại đường dẫn `PAYMENT_QR_IMAGE` (mặc định `client/resources/payment_qr.png`).
4. Cách chạy thông thường trên máy Windows có giao diện desktop: khởi động API nền và ứng dụng PyQt5 cùng lúc:

   ```powershell
   python run_desktop.py
   ```

   Cửa sổ chương trình chính là ứng dụng desktop PyQt5. Nếu thư mục `.venv` tồn tại, launcher tự chuyển sang Python trong môi trường đó. API chạy nền để client desktop truy cập dữ liệu tập trung. Khi khởi động lần đầu, server tự tạo tài khoản quản trị `admin` với mật khẩu tạm `admin`; lần đăng nhập đầu sẽ yêu cầu đổi mật khẩu. Hãy khởi động MySQL trong XAMPP trước và xác nhận cổng khớp với `DATABASE_URL` (mặc định `2025`).

5. Để tạo bộ dữ liệu cửa hàng cà phê đã hoạt động trong 3 tháng gần nhất, khởi động server thành công một lần rồi chạy từ thư mục dự án:

   ```powershell
   python -m server.seed_data
   ```

   Bộ dữ liệu gồm danh mục đồ uống và món ăn, 72 khách hàng, nhân sự theo vai trò, hóa đơn và giao dịch kho có mốc thời gian thực tế. Script bổ sung dữ liệu trong một transaction, không xóa bản ghi đang có và chỉ nạp một lần. Chạy lại sẽ không nhân đôi dữ liệu.

   Tài khoản nhân viên được tạo. Các mật khẩu trong bảng là mật khẩu tạm và ứng dụng bắt buộc đổi ngay lần đăng nhập đầu:

   | Tên đăng nhập | Vai trò | Mật khẩu ban đầu |
   | --- | --- | --- |
   | `quanly.lan` | Quản lý cửa hàng | `LanQuanLy@26` |
   | `thungan.minh` | Thu ngân | `ThuNgan@26` |
   | `thungan.ngoc` | Thu ngân | `ThuNgan@26` |
   | `phucvu.huy` | Phục vụ | `PhucVu@26` |
   | `phucvu.trang` | Phục vụ | `PhucVu@26` |
   | `phucvu.phuong` | Phục vụ | `PhucVu@26` |
   | `phache.linh` | Pha chế | `PhaChe@26` |
   | `phache.khoa` | Pha chế | `PhaChe@26` |
   | `kho.tuan` | Nhân viên kho | `KhoHang@26` |
   | `nhanvien.an` | Nhân viên | `NhanVien@26` |
6. Cho phép TCP cổng 8000 trên firewall của máy chủ trong mạng riêng. Không mở cổng này ra Internet. Để chỉ chạy backend không mở giao diện desktop (ví dụ máy chủ không có màn hình), có thể chạy `python -m uvicorn server.main:app --host 0.0.0.0 --port 8000`.

## Cài đặt máy trạm

Cài Python và dependencies như trên. Đặt `CLIENT_API_URL=http://IP_MAY_CHU:8000` trong `.env`, rồi chạy:

```powershell
python -m client.main
```

Lệnh trên mở ứng dụng desktop trên máy trạm; nó kết nối API đang chạy trên máy chủ. Máy chủ phải giữ `run_desktop.py` hoặc tiến trình API riêng hoạt động.

Trên cùng máy có thể dùng `http://127.0.0.1:8000`. Kiểm tra kết nối bằng cách mở `http://IP_MAY_CHU:8000/health` trên máy trạm.

## Phát triển

- API docs: `http://localhost:8000/docs`.
- Tạo backup MySQL định kỳ; không lưu bản backup trong thư mục public.
- Các mật khẩu khởi tạo trong bảng chỉ dành cho việc trình bày. Hãy đổi chúng trước khi đưa ứng dụng vào vận hành thật.
- Giá và tiền lưu DECIMAL; doanh thu loại hóa đơn VOID. Nhập kho, bán hàng và hủy hóa đơn ghi stock transaction.
- Nếu dùng database cũ, API tự thêm các cột ảnh sản phẩm, voucher, phương thức thanh toán, mật khẩu tạm bắt buộc đổi và số lượt voucher đang được giữ bởi giao dịch chờ.

## Giới hạn cần biết

Đây là bản ứng dụng chạy được cho quy mô cửa hàng nhỏ, chưa có đồng bộ ngoại tuyến, máy in nhiệt chuyên dụng, nhập hàng từ nhà cung cấp, phân trang server-side hay triển khai TLS tự động. Hiện tại nhân viên xác nhận chuyển khoản thủ công; API thanh toán ngân hàng cần bổ sung webhook và xác thực chữ ký của nhà cung cấp. Tài khoản seed mặc định không phù hợp môi trường vận hành cho đến khi được đổi.
