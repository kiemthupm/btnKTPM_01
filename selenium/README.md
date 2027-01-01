# Selenium của nhóm

`conftest.py` (fixture `driver`, `logged_in_driver`) do các bạn trong nhóm viết, cả nhóm dùng chung.
Không đổi tên các fixture đó. Mỗi người thêm file test và Page Object của phần mình.

## Cài đặt (một lần)
```
cd C:\bai_nhom\selenium
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Chạy test
1. Cửa sổ 1: `cd C:\bai_nhom` rồi `php artisan serve` (giữ mở).
2. Cửa sổ 2: `cd C:\bai_nhom\selenium`
   - Kiểm tra nhanh môi trường: `.\.venv\Scripts\python.exe -m pytest -m smoke`
   - Chạy một file: `.\.venv\Scripts\python.exe -m pytest test_profile.py`
   - Chạy một test: `.\.venv\Scripts\python.exe -m pytest -k lg04`
   - Web chạy cổng khác: `$env:BASE_URL='http://127.0.0.1:8001'`

## Quy ước
- Mỗi trang một file trong `pages/` (Page Object), ví dụ `pages/login_page.py`.
- Tên test bắt đầu bằng mã yêu cầu: `test_lg04_dang_nhap_thanh_cong`.
- Không dùng `time.sleep`, dùng `WebDriverWait`.
- Mỗi test tự độc lập, không phụ thuộc test khác.
- Báo cáo html (`--html=...`) lưu vào thư mục `artifacts/` (Git bỏ qua), không commit lên repo.
- Đặt lại dữ liệu: `php artisan migrate:fresh --seed` (chỉ ảnh hưởng database trên máy bạn).
- Kết quả mong đợi lấy từ SRS, không sửa cho khớp web.
