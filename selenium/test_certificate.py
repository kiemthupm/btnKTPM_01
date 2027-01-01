import concurrent.futures
from datetime import datetime
import pytest
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from pages.certificate_page import CertificatePage, BASE_URL


# =========================================================================
# NHÓM 1: TRẠNG THÁI BAN ĐẦU, TRƯỜNG CHỈ ĐỌC & NÚT NHẬP LẠI
# =========================================================================

def test_TC_CERT_001_default_form_state(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    assert Select(logged_in_driver.find_element(*page.CERT_TYPE)).first_selected_option.get_attribute("value") == ""
    assert Select(logged_in_driver.find_element(*page.PURPOSE)).first_selected_option.get_attribute("value") == ""
    assert not logged_in_driver.find_element(*page.DELIVERY_OFFICE).is_selected()
    assert not logged_in_driver.find_element(*page.DELIVERY_EMAIL).is_selected()
    assert not logged_in_driver.find_element(*page.CONFIRM_CHECKBOX).is_selected()
    assert logged_in_driver.find_element(*page.STUDENT_CODE).get_attribute("value") == "SV001"
    assert logged_in_driver.find_element(*page.STUDENT_NAME).get_attribute("value") == "Nguyễn Minh An"


def test_TC_CERT_002_readonly_student_fields(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    assert logged_in_driver.find_element(*page.STUDENT_CODE).get_attribute("readonly") is not None
    assert logged_in_driver.find_element(*page.STUDENT_NAME).get_attribute("readonly") is not None


def test_TC_CERT_003_reset_button_restores_form_without_creating_record(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    initial_count = len(page.get_rows())
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="2", delivery="office", confirm=True)
    page.reset()
    assert Select(logged_in_driver.find_element(*page.CERT_TYPE)).first_selected_option.get_attribute("value") == ""
    assert Select(logged_in_driver.find_element(*page.PURPOSE)).first_selected_option.get_attribute("value") == ""
    assert not logged_in_driver.find_element(*page.CONFIRM_CHECKBOX).is_selected()
    assert len(page.get_rows()) == initial_count


# =========================================================================
# NHÓM 2: VALIDATE 7 TRƯỜNG FORM, GIÁ TRỊ BIÊN & BẢNG QUYẾT ĐỊNH
# =========================================================================

def test_TC_CERT_004_missing_certificate_type(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    before = len(page.get_rows())
    page.fill_form(cert_type="", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
    page.submit()
    code, msg = page.get_field_error("certificate_type")
    assert code == "CERT_TYPE_REQUIRED"
    assert msg
    assert len(page.get_rows()) == before


def test_TC_CERT_005_invalid_certificate_type_tampered(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    before = len(page.get_rows())
    logged_in_driver.execute_script(
        "var s=document.querySelector('[data-testid=\"certificate-type\"]');"
        "var o=document.createElement('option');o.value='invalid_type';o.text='Invalid';s.appendChild(o);s.value='invalid_type';"
    )
    page.fill_form(cert_type=None, purpose="personal_file", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_field_error("certificate_type")
    assert code == "CERT_TYPE_INVALID"
    assert len(page.get_rows()) == before


@pytest.mark.parametrize("cert_type", ["enrollment", "transcript", "tuition"])
def test_TC_CERT_006_to_008_valid_certificate_types(logged_in_driver, cert_type):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(cert_type=cert_type, purpose="personal_file", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except()


def test_TC_CERT_009_missing_purpose(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(cert_type="enrollment", purpose="", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_field_error("purpose")
    assert code == "CERT_PURPOSE_REQUIRED"


def test_TC_CERT_010_invalid_purpose_tampered(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    logged_in_driver.execute_script(
        "var s=document.querySelector('[data-testid=\"purpose\"]');"
        "var o=document.createElement('option');o.value='invalid_purpose';o.text='Invalid';s.appendChild(o);s.value='invalid_purpose';"
    )
    page.fill_form(cert_type="enrollment", purpose=None, quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_field_error("purpose")
    assert code == "CERT_PURPOSE_INVALID"


@pytest.mark.parametrize("purpose", ["student_loan", "personal_file", "employment"])
def test_TC_CERT_011_to_013_valid_fixed_purposes(logged_in_driver, purpose):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(cert_type="enrollment", purpose=purpose, quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except()


@pytest.mark.parametrize(
    "other_text,expected_code",
    [
        ("", "CERT_OTHER_PURPOSE_REQUIRED"),
        ("            ", "CERT_OTHER_PURPOSE_REQUIRED"),
        ("123456789", "CERT_OTHER_PURPOSE_LENGTH"),
        ("  12345678  ", "CERT_OTHER_PURPOSE_LENGTH"),
        ("a" * 501, "CERT_OTHER_PURPOSE_LENGTH"),
    ],
)
def test_TC_CERT_014_015_016_018_021_invalid_other_purpose(logged_in_driver, other_text, expected_code):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(
        cert_type="enrollment",
        purpose="other",
        other_purpose=other_text,
        quantity="1",
        email="sv001@stl.test",
        delivery="office",
        confirm=True,
    )
    page.submit()
    code, _ = page.get_field_error("other_purpose")
    assert code == expected_code


@pytest.mark.parametrize(
    "other_text",
    [
        "1234567890",      # TC_CERT_017: đúng 10 ký tự
        "Xin học bổ",      # TC_CERT_019: đúng 10 ký tự UTF-8 có dấu
        "a" * 500,         # TC_CERT_020: đúng 500 ký tự
    ],
)
def test_TC_CERT_017_019_020_valid_other_purpose_boundaries(logged_in_driver, other_text):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(
            cert_type="enrollment",
            purpose="other",
            other_purpose=other_text,
            quantity="1",
            email="sv001@stl.test",
            delivery="office",
            confirm=True,
        )
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except()


def test_TC_CERT_022_switch_from_other_to_fixed_purpose_discards_other_text(logged_in_driver):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.select_certificate_type("tuition")
        page.select_purpose("other")
        page.set_other_purpose("Nộp hồ sơ học bổng nước ngoài")
        page.select_purpose("personal_file")
        page.set_quantity("1")
        page.set_email("sv001@stl.test")
        page.select_delivery("office")
        page.set_confirm(True)
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
        newest = page.get_rows()[0]
        assert "học bổng" not in newest["purpose_text"].lower()
    finally:
        page.cancel_all_pending_except()


@pytest.mark.parametrize(
    "qty,expected_code",
    [
        ("", "CERT_QUANTITY_REQUIRED"),
        ("0", "CERT_QUANTITY_INVALID"),
        ("6", "CERT_QUANTITY_INVALID"),
        ("-1", "CERT_QUANTITY_INVALID"),
        ("1.5", "CERT_QUANTITY_INVALID"),
    ],
)
def test_TC_CERT_023_024_027_028_invalid_quantity(logged_in_driver, qty, expected_code):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity=qty, email="sv001@stl.test", delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_field_error("quantity")
    assert code == expected_code


@pytest.mark.parametrize("qty", ["1", "5"])
def test_TC_CERT_025_026_valid_quantity_boundaries(logged_in_driver, qty):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(cert_type="enrollment", purpose="personal_file", quantity=qty, email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
        assert page.get_rows()[0]["quantity"] == qty
    finally:
        page.cancel_all_pending_except()


@pytest.mark.parametrize(
    "email,expected_code",
    [
        ("", "CERT_EMAIL_REQUIRED"),
        ("sv001stl.test", "CERT_EMAIL_INVALID"),
        ("sv001@", "CERT_EMAIL_INVALID"),
        ("sv 001@stl.test", "CERT_EMAIL_INVALID"),
    ],
)
def test_TC_CERT_029_030_invalid_email(logged_in_driver, email, expected_code):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email=email, delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_field_error("contact_email")
    assert code == expected_code


def test_TC_CERT_031_missing_delivery_method(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery=None, confirm=True)
    page.submit()
    code, _ = page.get_field_error("delivery_method")
    assert code == "CERT_DELIVERY_REQUIRED"


def test_TC_CERT_032_invalid_delivery_method_tampered(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    logged_in_driver.execute_script(
        "var r=document.querySelector('[data-testid=\"delivery-office\"]');r.value='post_mail';r.checked=true;"
    )
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery=None, confirm=True)
    page.submit()
    code, _ = page.get_field_error("delivery_method")
    assert code == "CERT_DELIVERY_INVALID"


@pytest.mark.parametrize("delivery", ["office", "email"])
def test_TC_CERT_033_valid_delivery_methods(logged_in_driver, delivery):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery=delivery, confirm=True)
        page.submit()
        code, _ = page.get_success_info()
        assert code == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except()


def test_TC_CERT_034_missing_confirm_checkbox(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery="office", confirm=False)
    page.submit()
    code, _ = page.get_field_error("confirm_information")
    assert code == "CERT_CONFIRM_REQUIRED"


def test_TC_CERT_035_036_server_validation_and_preserve_valid_inputs(logged_in_driver):
    page = CertificatePage(logged_in_driver).open()
    page.set_quantity("3")
    page.set_email("sv001@stl.test")
    page.submit()
    assert page.get_field_error("certificate_type")[0] == "CERT_TYPE_REQUIRED"
    assert page.get_field_error("purpose")[0] == "CERT_PURPOSE_REQUIRED"
    assert page.get_field_error("delivery_method")[0] == "CERT_DELIVERY_REQUIRED"
    assert page.get_field_error("confirm_information")[0] == "CERT_CONFIRM_REQUIRED"
    assert logged_in_driver.find_element(*page.QUANTITY).get_attribute("value") == "3"
    assert logged_in_driver.find_element(*page.CONTACT_EMAIL).get_attribute("value") == "sv001@stl.test"


# =========================================================================
# NHÓM 3: QUYỀN TRUY CẬP & PHIÊN ĐĂNG NHẬP (CE01)
# =========================================================================

def test_TC_CERT_037_guest_redirected_to_login(driver):
    driver.get(f"{BASE_URL}/certificates")
    WebDriverWait(driver, 10).until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


def test_TC_CERT_038_tampered_student_id_ignored_by_server(logged_in_driver):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        logged_in_driver.execute_script(
            "var f=document.querySelector('[data-testid=\"certificate-request-form\"]');"
            "var i=document.createElement('input');i.type='hidden';i.name='student_id';i.value='2';f.appendChild(i);"
        )
        page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        assert page.get_success_info()[0] == "CERT_REQUEST_CREATED"
        assert any(r["status"] == "pending" for r in page.get_rows())
    finally:
        page.cancel_all_pending_except()


# =========================================================================
# NHÓM 5: CHỐNG TRÙNG PENDING & GỬI ĐỒNG THỜI (CE04)
# =========================================================================

def test_TC_CERT_041_duplicate_pending_same_type_rejected(driver):
    page = CertificatePage(driver)
    page.login_as("sv002")
    page.open()
    before = len(page.get_rows())
    page.fill_form(cert_type="transcript", purpose="employment", quantity="1", email="sv002@stl.test", delivery="office", confirm=True)
    page.submit()
    code, _ = page.get_error_info()
    assert code == "CERT_REQUEST_DUPLICATE"
    assert len(page.get_rows()) == before


def test_TC_CERT_042_different_type_allowed_when_pending_exists(driver):
    page = CertificatePage(driver)
    page.login_as("sv002")
    page.cancel_all_pending_except(keep_codes=("CERT-TEST-002",))
    try:
        page.open()
        page.fill_form(cert_type="enrollment", purpose="personal_file", quantity="1", email="sv002@stl.test", delivery="office", confirm=True)
        page.submit()
        assert page.get_success_info()[0] == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except(keep_codes=("CERT-TEST-002",))


def test_TC_CERT_043_concurrent_duplicate_requests_create_only_one(logged_in_driver):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        token = page.get_csrf_token()
        cookies = page.get_cookies_dict()
        payload = {
            "_token": token,
            "certificate_type": "enrollment",
            "purpose": "personal_file",
            "quantity": "1",
            "contact_email": "sv001@stl.test",
            "delivery_method": "office",
            "confirm_information": "1",
        }

        def send_post():
            return requests.post(f"{BASE_URL}/certificates", data=payload, cookies=cookies, allow_redirects=True, timeout=15)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            f1 = ex.submit(send_post)
            f2 = ex.submit(send_post)
            f1.result()
            f2.result()

        page.open()
        pending_enrollment = [r for r in page.get_rows() if r["status"] == "pending"]
        assert len(pending_enrollment) == 1
    finally:
        page.cancel_all_pending_except()


# =========================================================================
# NHÓM 6: LỊCH SỬ, 4 NHÃN TRẠNG THÁI, SẮP XẾP & CÁCH LY (CE05, GN03)
# =========================================================================

def test_TC_CERT_044_045_history_columns_and_status_labels(driver):
    page = CertificatePage(driver)
    expected = [
        ("sv001", "CERT-TEST-001", "Đã hoàn thành"),
        ("sv002", "CERT-TEST-002", "Chờ xử lý"),
        ("sv003", "CERT-TEST-003", "Bị từ chối"),
        ("sv004", "CERT-TEST-004", "Đã hủy"),
    ]
    for user, req_code, label in expected:
        page.login_as(user)
        page.open()
        rows = page.get_rows()
        match = [r for r in rows if r["code"] == req_code]
        assert len(match) == 1
        assert match[0]["status_text"] == label


def test_TC_CERT_046_history_ordering_on_sv005(driver):
    page = CertificatePage(driver)
    page.login_as("sv005")
    page.open()
    rows = page.get_rows()
    assert len(rows) >= 2
    parsed = [(datetime.strptime(r["created_at"], "%d/%m/%Y %H:%M"), r["id"]) for r in rows]
    for i in range(len(parsed) - 1):
        curr_dt, curr_id = parsed[i]
        next_dt, next_id = parsed[i + 1]
        assert (curr_dt > next_dt) or (curr_dt == next_dt and curr_id > next_id)


def test_TC_CERT_047_history_isolation_between_students(driver):
    page = CertificatePage(driver)
    page.login_as("sv001")
    page.open()
    codes_sv1 = {r["code"] for r in page.get_rows()}
    assert "CERT-TEST-001" in codes_sv1
    assert "CERT-TEST-002" not in codes_sv1

    page.login_as("sv002")
    page.open()
    codes_sv2 = {r["code"] for r in page.get_rows()}
    assert "CERT-TEST-002" in codes_sv2
    assert "CERT-TEST-001" not in codes_sv2


# =========================================================================
# NHÓM 7: VÒNG ĐỜI & HỦY YÊU CẦU (CE06, CE07)
# =========================================================================

def test_TC_CERT_048_cancel_modal_dismiss_keeps_pending(driver):
    page = CertificatePage(driver)
    page.login_as("sv002")
    page.open()
    page.cancel_request_by_code("CERT-TEST-002", confirm=False)
    row = [r for r in page.get_rows() if r["code"] == "CERT-TEST-002"][0]
    assert row["status"] == "pending"


def test_TC_CERT_049_050_cancel_own_pending_and_resubmit_same_type(logged_in_driver):
    page = CertificatePage(logged_in_driver)
    page.cancel_all_pending_except()
    try:
        page.open()
        page.fill_form(cert_type="tuition", purpose="student_loan", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        assert page.get_success_info()[0] == "CERT_REQUEST_CREATED"
        created_code = page.get_rows()[0]["code"]

        page.cancel_request_by_code(created_code, confirm=True)
        assert page.get_success_info()[0] == "CERT_REQUEST_CANCELLED"
        cancelled_row = [r for r in page.get_rows() if r["code"] == created_code][0]
        assert cancelled_row["status"] == "cancelled"
        assert cancelled_row["status_text"] == "Đã hủy"

        # Đăng ký lại cùng loại tuition sau khi hủy
        page.fill_form(cert_type="tuition", purpose="student_loan", quantity="1", email="sv001@stl.test", delivery="office", confirm=True)
        page.submit()
        assert page.get_success_info()[0] == "CERT_REQUEST_CREATED"
    finally:
        page.cancel_all_pending_except()


def test_TC_CERT_051_052_cancel_non_pending_rejected(driver):
    page = CertificatePage(driver)
    for user, req_code in [("sv001", "CERT-TEST-001"), ("sv003", "CERT-TEST-003"), ("sv004", "CERT-TEST-004")]:
        page.login_as(user)
        page.open()
        row = [r for r in page.get_rows() if r["code"] == req_code][0]
        req_id = row["id"]
        token = page.get_csrf_token()
        cookies = page.get_cookies_dict()
        resp = requests.post(
            f"{BASE_URL}/certificates/{req_id}",
            data={"_token": token, "_method": "DELETE"},
            cookies=cookies,
            allow_redirects=True,
            timeout=10,
        )
        assert "CERT_CANCEL_NOT_ALLOWED" in resp.text


def test_TC_CERT_053_cancel_other_student_request_returns_404(driver):
    page = CertificatePage(driver)
    # Lấy ID đơn CERT-TEST-002 của sv002
    page.login_as("sv002")
    page.open()
    sv2_req_id = [r for r in page.get_rows() if r["code"] == "CERT-TEST-002"][0]["id"]

    # Đăng nhập sv001 và thử gửi DELETE vào đơn của sv002
    page.login_as("sv001")
    page.open()
    token = page.get_csrf_token()
    cookies = page.get_cookies_dict()
    resp = requests.post(
        f"{BASE_URL}/certificates/{sv2_req_id}",
        data={"_token": token, "_method": "DELETE"},
        cookies=cookies,
        allow_redirects=False,
        timeout=10,
    )
    assert resp.status_code == 404
