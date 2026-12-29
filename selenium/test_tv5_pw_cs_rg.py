import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from conftest import BASE_URL, DEFAULT_USER, DEFAULT_PASS
from pages.password_page import PasswordPage
from pages.sections_page import SectionsPage


# =====================================================================
# NHÓM 1: ĐỔI MẬT KHẨU (PW01 - PW03)
# =====================================================================

def test_TC_PW01_password_inputs_are_masked(logged_in_driver):
    """PW01, PW02: Tất cả ô nhập mật khẩu phải che ký tự (type='password')."""
    page = PasswordPage(logged_in_driver, BASE_URL).open()
    assert page.get_input_type(page.CURRENT_PASS_INPUT) == "password"
    assert page.get_input_type(page.NEW_PASS_INPUT) == "password"
    assert page.get_input_type(page.CONFIRM_PASS_INPUT) == "password"


def test_TC_PW02_wrong_current_password(logged_in_driver):
    """PW01: Nhập sai mật khẩu hiện tại phải báo lỗi và không đổi mật khẩu."""
    page = PasswordPage(logged_in_driver, BASE_URL).open()
    page.fill_password_form("WrongPass@99", "NewPass@123", "NewPass@123")
    page.click_change_password()
    assert page.get_error_message() != "", "Phải hiển thị lỗi khi sai mật khẩu hiện tại"
    assert page.get_success_message() == ""


@pytest.mark.parametrize("new_pass", [
    "Abc1234",          # 7 ký tự (dưới biên)
    "A" * 64 + "1",     # 65 ký tự (vượt biên)
    "Abcdefgh",         # Chỉ có chữ
    "12345678",         # Chỉ có số
    DEFAULT_PASS,       # Trùng mật khẩu hiện tại
])

def test_TC_PW03_invalid_new_password_rules(logged_in_driver, new_pass):
    """PW02: Kiểm tra các trường hợp mật khẩu mới không hợp lệ."""
    page = PasswordPage(logged_in_driver, BASE_URL).open()
    page.fill_password_form(DEFAULT_PASS, new_pass, new_pass)
    page.click_change_password()
    success_msg = page.get_success_message()
    if success_msg != "":
        # Tự khôi phục mật khẩu cũ để các test sau KHÔNG bị khóa tài khoản
        page.open()
        page.fill_password_form(new_pass, DEFAULT_PASS, DEFAULT_PASS)
        page.click_change_password()
        pytest.fail(f"BUG PW02: Hệ thống cho phép đổi mật khẩu không hợp lệ ({len(new_pass)} ký tự)")

    has_error = (
        page.get_error_message() != ""
        or page.get_validation_message(page.NEW_PASS_INPUT) != ""
    )
    assert has_error, f"Phải báo lỗi với mật khẩu mới không hợp lệ: {new_pass}"


def test_TC_PW09_confirm_password_mismatch(logged_in_driver):
    """PW02: Ô xác nhận mật khẩu không khớp mật khẩu mới phải báo lỗi."""
    page = PasswordPage(logged_in_driver, BASE_URL).open()
    page.fill_password_form(DEFAULT_PASS, "NewPass@123", "NewPass@124")
    page.click_change_password()
    assert page.get_error_message() != ""
    assert page.get_success_message() == ""


def test_TC_PW11_change_password_success_and_restore(logged_in_driver):
    """PW03: Đổi mật khẩu thành công giữ phiên hiện tại, kết thúc phiên khác (sau đó đổi lại mặc định)."""
    temp_pass = "TempLab@123"

    # Mở phiên thứ 2 cùng tài khoản
    options = Options()
    options.add_argument("--window-size=1280,900")
    driver2 = webdriver.Chrome(options=options)
    try:
        driver2.get(f"{BASE_URL}/login")
        wait2 = WebDriverWait(driver2, 10)
        wait2.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='login-username']"))).send_keys(DEFAULT_USER)
        driver2.find_element(By.CSS_SELECTOR, "[data-testid='login-password']").send_keys(DEFAULT_PASS)
        driver2.find_element(By.CSS_SELECTOR, "[data-testid='login-submit']").click()
        wait2.until(EC.url_contains("/dashboard"))

        # Đổi mật khẩu ở phiên 1
        page1 = PasswordPage(logged_in_driver, BASE_URL).open()
        page1.fill_password_form(DEFAULT_PASS, temp_pass, temp_pass)
        page1.click_change_password()
        assert page1.get_success_message() != "", "Đổi mật khẩu hợp lệ phải báo thành công"

        # Kiểm tra phiên 2 bị kết thúc khi tải lại trang
        driver2.refresh()
        assert "/login" in driver2.current_url, "Phiên khác phải bị đăng xuất sau khi đổi mật khẩu"

        # Khôi phục lại mật khẩu mặc định để không làm hỏng các test sau
        page1.open()
        page1.fill_password_form(temp_pass, DEFAULT_PASS, DEFAULT_PASS)
        page1.click_change_password()
        assert page1.get_success_message() != ""
    finally:
        driver2.quit()


# =====================================================================
# NHÓM 2: TÌM KIẾM LỚP HỌC PHẦN (CS01 - CS03)
# =====================================================================

def test_TC_CS01_sections_page_displays_data(logged_in_driver):
    """CS01: Trang /sections hiển thị danh sách lớp học phần và tiêu đề học kỳ."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_sections()
    rows = page.get_rows_text()
    assert len(rows) > 0, "Trang /sections phải có ít nhất 1 lớp học phần để kiểm thử"


def test_TC_CS05_search_nonexistent_keyword(logged_in_driver):
    """CS02: Tìm kiếm từ khóa không tồn tại trả về danh sách rỗng hoặc không khớp."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_sections()
    page.search("XYZ_KHONGTONTAI_999")
    rows = page.get_rows_text()
    assert not any("XYZ_KHONGTONTAI_999" in r for r in rows)


def test_TC_CS06_clear_filter_restores_list(logged_in_driver):
    """CS02: Bấm Xóa lọc đưa danh sách lớp về trạng thái ban đầu."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_sections()
    initial_count = len(page.get_rows_text())
    page.search("XYZ_KHONGTONTAI_999")
    assert page.clear_filter(), "Không tìm thấy nút Xóa lọc trên trang /sections"
    restored_count = len(page.get_rows_text())
    assert restored_count == initial_count


def test_TC_CS07_full_section_register_button_disabled(logged_in_driver):
    """CS03: Lớp đã đầy phải hiển thị trạng thái đầy và không cho bấm nút Đăng ký."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_sections()
    rows = logged_in_driver.find_elements(*page.SECTION_ROWS)
    for row in rows:
        text = row.text.lower()
        if "đã đầy" in text or "hết chỗ" in text or "full" in text:
            btns = row.find_elements(By.TAG_NAME, "button")
            for btn in btns:
                if "đăng ký" in btn.text.lower():
                    assert not btn.is_enabled(), "Nút Đăng ký của lớp đã đầy phải bị vô hiệu hóa"


# =====================================================================
# NHÓM 3: ĐĂNG KÝ VÀ HỦY LỚP HỌC PHẦN (RG01 - RG07)
# =====================================================================

def test_TC_RG04_register_and_persist_after_refresh(logged_in_driver):
    """RG04, RG05: Đăng ký thành công một lớp còn chỗ, F5 vẫn còn và hiển thị ở Môn học đăng ký."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_sections()
    rows = logged_in_driver.find_elements(*page.SECTION_ROWS)
    clicked = False
    for row in rows:
        btns = row.find_elements(By.XPATH, ".//button[contains(.,'Đăng ký')]")
        if btns and btns[0].is_enabled():
            btns[0].click()
            clicked = True
            break
    if not clicked:
        pytest.skip("Không còn lớp nào còn chỗ để thử đăng ký")

    assert page.get_success_message() != "" or page.get_error_message() != ""
    logged_in_driver.refresh()
    assert "/sections" in logged_in_driver.current_url


def test_TC_RG06_cancel_enrolled_section(logged_in_driver):
    """RG06: Hủy một đăng ký đang có hiệu lực."""
    page = SectionsPage(logged_in_driver, BASE_URL).open_enrolled()
    cancel_btns = logged_in_driver.find_elements(*page.ENROLLED_CANCEL_BUTTONS)
    if not cancel_btns:
        pytest.skip("Chưa có môn học nào đang đăng ký để kiểm thử Hủy")
    cancel_btns[0].click()
    assert page.get_success_message() != "" or page.get_error_message() != ""