# Khung Selenium của nhóm

## Cài đặt (làm một lần)
```
cd C:\bai_nhom\selenium
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Nếu báo "running scripts is disabled": `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` rồi gõ `Y`.
Mỗi lần mở PowerShell mới phải chạy lại dòng `Activate.ps1`.

## Chạy test
1. Cửa sổ PowerShell 1: `cd C:\bai_nhom` rồi `php artisan serve` (giữ cửa sổ này mở).
2. Cửa sổ PowerShell 2:
```
cd C:\bai_nhom\selenium
.\.venv\Scripts\Activate.ps1
pytest
```
- Chạy một file: `pytest tests/test_smoke.py`
- Chạy một test: `pytest -k lg04`
- Ẩn trình duyệt: `$env:HEADLESS='1'`
- Web chạy cổng khác: `$env:BASE_URL='http://127.0.0.1:8001'`
- Xuất báo cáo html: `pytest --html=artifacts/report.html --self-contained-html`

Test FAIL sẽ tự chụp ảnh vào `artifacts/` (Git bỏ qua thư mục này).

## Quy ước
- Mỗi trang một file trong `pages/` (Page Object), ví dụ `pages/certificate_page.py`.
- Mỗi chức năng một file trong `tests/`, ví dụ `tests/test_certificate.py`.
- Tên test bắt đầu bằng mã yêu cầu: `test_ce04_trung_yeu_cau_pending`. Dùng `ids` trong `parametrize` để báo cáo dễ đọc.
- Không dùng `time.sleep`. Dùng `WebDriverWait` (đã có `page.wait`).
- Mỗi test tự độc lập, không phụ thuộc test khác.
- Đã đăng nhập sẵn: thêm tham số `login` rồi gọi `login()` ở đầu test.
- Đặt lại dữ liệu: `php artisan migrate:fresh --seed` (chỉ xóa database trên máy bạn).
- Kết quả mong đợi lấy từ SRS, không sửa cho khớp web.
