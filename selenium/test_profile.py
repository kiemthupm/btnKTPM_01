import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pages.profile_page import ProfilePage

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
DEFAULT_PASS = "Lab@12345"

# Dữ liệu gốc của sv001 để khôi phục sau mỗi test có lưu thành công
ORIGINAL_SV001 = {
    "preferred_method": "email",
    "email": "sv001@stl.test",
    "phone": "0991234567",
    "address": "Thành phố Hồ Chí Minh",
    "emergency_name": "",
    "emergency_phone": "",
}


def make_email_of_length(total_length):
    """Tạo email hợp lệ (local <= 64, mỗi nhãn miền <= 63) đúng độ dài total_length."""
    local = "a" * 60
    suffix = ".stl.test"
    rem = total_length - len(local) - 1 - len(suffix)
    l1 = 60
    l2 = 60
    l3 = rem - l1 - 1 - l2 - 1
    assert 1 <= l3 <= 63, f"Invalid label length l3={l3} for total_length={total_length}"
    email = f"{local}@{'b' * l1}.{'c' * l2}.{'d' * l3}{suffix}"
    assert len(email) == total_length
    return email


def disable_html5_validation(driver):
    """Tắt kiểm tra HTML5 phía trình duyệt để kiểm thử thực chất validation phía server."""
    driver.execute_script(
        "const f = document.querySelector('form.form-grid');"
        "if (f) { f.setAttribute('novalidate', 'novalidate'); }"
    )


def remove_maxlength(driver, css_selector):
    driver.execute_script(
        "const el = document.querySelector(arguments[0]);"
        "if (el) { el.removeAttribute('maxlength'); }",
        css_selector,
    )


def restore_sv001(page):
    page.open()
    disable_html5_validation(page.driver)
    page.fill_profile(**ORIGINAL_SV001)
    page.click_save()


def login_with(driver, username, password=DEFAULT_PASS):
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='login-username']"))).send_keys(username)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-password']").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-submit']").click()


# ===================== PF01: Quyền truy cập & không lộ hồ sơ SV khác =====================

def test_tc_prof_001_guest_redirected_to_login(driver):
    driver.get(f"{BASE_URL}/profile")
    assert "/login" in driver.current_url


def test_tc_prof_002_no_leak_via_student_code_param(logged_in_driver):
    logged_in_driver.get(f"{BASE_URL}/profile?student_code=SV002")
    body = logged_in_driver.find_element(By.CSS_SELECTOR, ".readonly-grid").text
    assert "SV001" in body
    assert "SV002" not in body


def test_tc_prof_003_no_leak_via_id_param(logged_in_driver):
    logged_in_driver.get(f"{BASE_URL}/profile?id=2")
    body = logged_in_driver.find_element(By.CSS_SELECTOR, ".readonly-grid").text
    assert "SV001" in body
    assert "SV002" not in body


# ===================== PF02: Hiển thị đầy đủ & 6 trường chỉ đọc =====================

def test_tc_prof_004_display_all_fields(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    readonly_text = page.driver.find_element(*page.READONLY_GRID).text
    for expected in ["SV001", "Nguyễn Minh An", "15/05/2005", "Công nghệ thông tin", "K2023", "0 đ"]:
        assert expected in readonly_text
    assert page.get_value(page.EMAIL_INPUT) != ""


def test_tc_prof_005_readonly_fields_not_editable(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    editable_controls = page.driver.find_elements(
        By.CSS_SELECTOR, ".readonly-grid input, .readonly-grid textarea, .readonly-grid select"
    )
    assert len(editable_controls) == 0


def test_tc_prof_006_tampered_readonly_fields_ignored(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    page.driver.execute_script(
        "const f = document.querySelector('form.form-grid');"
        "for (const [k, v] of [['student_code','FAKE999'],['full_name','Tên Giả'],['credit_balance','99999999']]) {"
        "  const inp = document.createElement('input');"
        "  inp.type = 'hidden'; inp.name = k; inp.value = v; f.appendChild(inp);"
        "}"
    )
    page.click_save()
    page.open()
    readonly_text = page.driver.find_element(*page.READONLY_GRID).text
    assert "SV001" in readonly_text
    assert "Nguyễn Minh An" in readonly_text
    assert "0 đ" in readonly_text
    assert "FAKE999" not in readonly_text
    assert "Tên Giả" not in readonly_text


# ===================== PF03: Cập nhật hợp lệ & nhất quán đăng nhập =====================

def test_tc_prof_007_update_valid_full_profile_and_reload(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(
            preferred_method="phone",
            email="sv001@stl.test",
            phone="0912345678",
            address="123 Đường ABC, TP.HCM",
            emergency_name="Nguyễn Văn B",
            emergency_phone="0987654321",
        )
        page.click_save()
        assert page.get_success_message() != ""
        page.open()
        assert page.get_value(page.PREFERRED_METHOD) == "phone"
        assert page.get_value(page.PHONE_INPUT) == "0912345678"
        assert page.get_value(page.ADDRESS_INPUT) == "123 Đường ABC, TP.HCM"
        assert page.get_value(page.EMERGENCY_NAME_INPUT) == "Nguyễn Văn B"
        assert page.get_value(page.EMERGENCY_PHONE_INPUT) == "0987654321"
    finally:
        restore_sv001(page)


def test_tc_prof_008_email_consistent_with_login(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    new_email = "sv001.new@stl.test"
    try:
        page.fill_profile(email=new_email)
        page.click_save()
        assert page.get_success_message() != ""
        # Đăng xuất rồi đăng nhập lại bằng email mới
        logged_in_driver.find_element(By.CSS_SELECTOR, "button.logout").click()
        WebDriverWait(logged_in_driver, 10).until(EC.url_contains("/login"))
        login_with(logged_in_driver, new_email)
        WebDriverWait(logged_in_driver, 10).until(EC.url_contains("/dashboard"))
        assert "/dashboard" in logged_in_driver.current_url
    finally:
        # Đảm bảo luôn đăng nhập lại và trả email gốc về sv001@stl.test
        if "/login" in logged_in_driver.current_url:
            login_with(logged_in_driver, "sv001")
            WebDriverWait(logged_in_driver, 10).until(EC.url_contains("/dashboard"))
        restore_sv001(page)


# ===================== PF04: Email liên hệ =====================

def test_tc_prof_009_email_blank_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(email="")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_010_email_missing_at_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(email="sv001stl.test")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_011_email_missing_domain_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(email="sv001@")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_012_email_with_space_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(email="sv 001@stl.test")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_013_email_253_chars_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(email=make_email_of_length(253))
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_014_email_254_chars_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(email=make_email_of_length(254))
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_015_email_255_chars_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    remove_maxlength(page.driver, "#contact-email")
    page.fill_profile(email=make_email_of_length(255))
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_016_duplicate_email_lowercase_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    page.fill_profile(email="sv002@stl.test")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_017_duplicate_email_uppercase_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    page.fill_profile(email="SV002@STL.TEST")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_018_keep_own_email_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    page.fill_profile(email="sv001@stl.test")
    page.click_save()
    assert page.get_success_message() != ""


# ===================== PF05: Số điện thoại liên hệ =====================

def test_tc_prof_019_phone_blank_when_email_preferred_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(preferred_method="email", phone="")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_020_phone_10_digits_valid(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(phone="0901234567")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_021_phone_9_digits_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(phone="090123456")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_022_phone_11_digits_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    remove_maxlength(page.driver, "#contact-phone")
    page.fill_profile(phone="09012345678")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_023_phone_not_starting_with_0_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(phone="1901234567")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_024_phone_with_letters_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(phone="09012345ab")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_025_phone_with_spaces_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    remove_maxlength(page.driver, "#contact-phone")
    page.fill_profile(phone="0901 234 567")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_026_phone_plus84_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    remove_maxlength(page.driver, "#contact-phone")
    page.fill_profile(phone="+84901234567")
    page.click_save()
    assert page.get_error_message() != ""


# ===================== PF06: Phương thức liên hệ ưu tiên =====================

def test_tc_prof_027_prefer_phone_valid(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(preferred_method="phone", phone="0901234567", email="sv001@stl.test")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_028_prefer_phone_blank_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(preferred_method="phone", phone="", email="sv001@stl.test")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_029_prefer_phone_invalid_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(preferred_method="phone", phone="090123", email="sv001@stl.test")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_030_prefer_email_phone_blank_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(preferred_method="email", phone="", email="sv001@stl.test")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_031_prefer_email_blank_email_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(preferred_method="email", phone="0901234567", email="")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_032_prefer_invalid_value_sms_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.driver.execute_script(
        "const s = document.querySelector('#preferred-contact-method');"
        "const opt = document.createElement('option'); opt.value = 'sms'; opt.text = 'SMS';"
        "s.appendChild(opt); s.value = 'sms';"
    )
    page.click_save()
    assert page.get_error_message() != ""


# ===================== PF07: Liên hệ khẩn cấp =====================

def test_tc_prof_033_emergency_both_blank_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    page.fill_profile(emergency_name="", emergency_phone="")
    page.click_save()
    assert page.get_success_message() != ""


def test_tc_prof_034_emergency_both_valid_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(emergency_name="Nguyen Van A", emergency_phone="0912345678")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_035_emergency_only_name_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(emergency_name="Nguyen Van A", emergency_phone="")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_036_emergency_only_phone_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(emergency_name="", emergency_phone="0912345678")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_037_emergency_name_100_chars_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(emergency_name="A" * 100, emergency_phone="0912345678")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_038_emergency_name_101_chars_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    remove_maxlength(page.driver, "input[name='emergency_contact_name']")
    page.fill_profile(emergency_name="A" * 101, emergency_phone="0912345678")
    page.click_save()
    assert page.get_error_message() != ""


def test_tc_prof_039_emergency_phone_invalid_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(emergency_name="Nguyen Van A", emergency_phone="1234567890")
    page.click_save()
    assert page.get_error_message() != ""


# ===================== PF08: Địa chỉ =====================

def test_tc_prof_040_address_blank_allowed(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(address="")
        page.click_save()
        assert page.get_success_message() != ""
    finally:
        restore_sv001(page)


def test_tc_prof_041_address_255_allowed_and_256_rejected(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    try:
        page.fill_profile(address="A" * 255)
        page.click_save()
        assert page.get_success_message() != ""

        page.open()
        disable_html5_validation(page.driver)
        remove_maxlength(page.driver, "textarea[name='address']")
        page.fill_profile(address="A" * 256)
        page.click_save()
        assert page.get_error_message() != ""
    finally:
        restore_sv001(page)


# ===================== PF09: Tính nguyên tử =====================

def test_tc_prof_042_atomic_update_rejected_when_one_field_invalid(logged_in_driver):
    page = ProfilePage(logged_in_driver, BASE_URL).open()
    disable_html5_validation(page.driver)
    page.fill_profile(
        email="khong-hop-le",
        phone="0988777666",
        address="Địa chỉ mới thử nghiệm",
    )
    page.click_save()
    assert page.get_error_message() != ""
    assert page.get_success_message() == ""
    page.open()
    assert page.get_value(page.PHONE_INPUT) == ORIGINAL_SV001["phone"]
    assert page.get_value(page.ADDRESS_INPUT) == ORIGINAL_SV001["address"]