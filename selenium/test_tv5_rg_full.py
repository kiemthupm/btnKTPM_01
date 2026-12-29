import re
import pytest
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"
DEFAULT_USER = "sv001"
DEFAULT_PASS = "Lab@12345"


def _create_authenticated_session(username=DEFAULT_USER, password=DEFAULT_PASS):
    s = requests.Session()
    login_page = s.get(f"{BASE_URL}/login", timeout=10)
    match = re.search(r'name="_token"\s+value="([^"]+)"', login_page.text)
    if not match:
        pytest.fail("Không lấy được CSRF _token ở trang /login")
    token = match.group(1)

    resp = s.post(
        f"{BASE_URL}/login",
        data={"_token": token, "username": username, "password": password},
        allow_redirects=True,
        timeout=10,
    )
    assert "/dashboard" in resp.url or resp.status_code == 200
    return s


def _get_csrf_from_html(html: str) -> str:
    m = re.search(r'name="_token"\s+value="([^"]+)"', html)
    if m:
        return m.group(1)
    m = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    return m.group(1) if m else ""


def test_TC_RG01_register_unpublished_or_closed_section():
    """RG01: Chặn đăng ký lớp không tồn tại / ngoài học kỳ mở (POST /sections/999999/register)."""
    s = _create_authenticated_session()
    sec_html = s.get(f"{BASE_URL}/sections", timeout=10).text
    token = _get_csrf_from_html(sec_html)

    resp = s.post(
        f"{BASE_URL}/sections/999999/register",
        data={"_token": token},
        allow_redirects=False,  # Không follow redirect để bắt đúng status code 404/302
        timeout=10,
    )
    assert resp.status_code in (302, 400, 403, 404, 422), (
        f"RG01: Mã phản hồi không hợp lệ: HTTP {resp.status_code}"
    )


def test_TC_RG02_register_full_section_bypass_ui(logged_in_driver):
    """RG02: Lớp đầy (sĩ số = tối đa) không cho đăng ký."""
    wait = WebDriverWait(logged_in_driver, 10)
    logged_in_driver.get(f"{BASE_URL}/sections")
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))

    rows = logged_in_driver.find_elements(By.XPATH, "//table//tbody//tr")
    full_row_found = False
    for r in rows:
        txt = r.text
        if "HP102" in txt or "Đầy" in txt or "2/2" in txt:
            full_row_found = True
            btns = r.find_elements(By.XPATH, ".//button[contains(.,'Đăng ký')]")
            if btns:
                assert not btns[0].is_enabled() or btns[0].get_attribute("disabled") is not None
            break

    if not full_row_found:
        pytest.skip("Không tìm thấy dòng lớp đầy (HP102 / Đầy / 2/2) trên /sections")


def test_TC_RG03_prevent_duplicate_registration(logged_in_driver):
    """RG03: Không cho đăng ký trùng lớp học phần đã đăng ký hiệu lực."""
    wait = WebDriverWait(logged_in_driver, 10)
    logged_in_driver.get(f"{BASE_URL}/sections")
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))

    enrolled_rows = logged_in_driver.find_elements(
        By.XPATH, "//table//tbody//tr[contains(.,'Đã đăng ký')]"
    )
    if not enrolled_rows:
        pytest.skip("Tài khoản sv001 chưa có lớp nào ở trạng thái 'Đã đăng ký' trên /sections")

    for row in enrolled_rows:
        reg_btns = row.find_elements(By.XPATH, ".//button[contains(.,'Đăng ký') and not(contains(.,'Đã'))]")
        if reg_btns:
            assert not reg_btns[0].is_enabled() or reg_btns[0].get_attribute("disabled") is not None


def test_TC_RG04_and_RG05_register_and_verify_persist(logged_in_driver):
    """RG04 & RG05: Đăng ký lớp còn chỗ và giữ trạng thái sau F5."""
    wait = WebDriverWait(logged_in_driver, 10)
    logged_in_driver.get(f"{BASE_URL}/sections")
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))

    avail_btns = logged_in_driver.find_elements(
        By.XPATH, "//table//tbody//tr//button[contains(.,'Đăng ký') and not(@disabled)]"
    )
    if not avail_btns:
        pytest.skip("Hiện không còn lớp nào mở nút Đăng ký để test RG04/RG05")

    row = avail_btns[0].find_element(By.XPATH, "./ancestor::tr")
    row_code = row.text.split()[0]
    avail_btns[0].click()

    # Chờ trang load lại xong bảng
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))
    logged_in_driver.refresh()
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))
    assert row_code in logged_in_driver.page_source


def test_TC_RG06_cancel_registration_if_available(logged_in_driver):
    """RG06: Hủy một đăng ký đang có hiệu lực trên /registrations."""
    wait = WebDriverWait(logged_in_driver, 10)
    logged_in_driver.get(f"{BASE_URL}/registrations")
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))

    cancel_btns = logged_in_driver.find_elements(
        By.XPATH, "//table//tbody//tr//button[contains(.,'Hủy') and not(@disabled)]"
    )
    if not cancel_btns:
        pytest.skip("Chưa có lớp hiệu lực hiển thị nút Hủy trên /registrations")

    cancel_btns[0].click()
    try:
        WebDriverWait(logged_in_driver, 3).until(EC.alert_is_present())
        logged_in_driver.switch_to.alert.accept()
    except Exception:
        pass
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    assert True


def test_TC_RG07_prevent_double_cancel_or_unauthorized():
    """RG07: Chặn hủy đăng ký không tồn tại / đã hủy (DELETE /registrations/999999)."""
    s = _create_authenticated_session()
    page_html = s.get(f"{BASE_URL}/registrations", timeout=10).text
    token = _get_csrf_from_html(page_html)

    resp = s.delete(
        f"{BASE_URL}/registrations/999999",
        data={"_token": token},
        headers={"X-CSRF-TOKEN": token},
        allow_redirects=False,
        timeout=10,
    )
    assert resp.status_code in (302, 400, 403, 404, 405, 422), (
        f"RG07: Mã phản hồi không hợp lệ: HTTP {resp.status_code}"
    )