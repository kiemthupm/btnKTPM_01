import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")


class CertificatePage:
    URL = f"{BASE_URL}/certificates"

    # Form locators
    FORM = (By.CSS_SELECTOR, "[data-testid='certificate-request-form']")
    STUDENT_CODE = (By.CSS_SELECTOR, "[data-testid='student-code']")
    STUDENT_NAME = (By.CSS_SELECTOR, "[data-testid='student-name']")
    CERT_TYPE = (By.CSS_SELECTOR, "[data-testid='certificate-type']")
    PURPOSE = (By.CSS_SELECTOR, "[data-testid='purpose']")
    OTHER_PURPOSE = (By.CSS_SELECTOR, "[data-testid='other-purpose']")
    QUANTITY = (By.CSS_SELECTOR, "[data-testid='quantity']")
    CONTACT_EMAIL = (By.CSS_SELECTOR, "[data-testid='contact-email']")
    DELIVERY_OFFICE = (By.CSS_SELECTOR, "[data-testid='delivery-office']")
    DELIVERY_EMAIL = (By.CSS_SELECTOR, "[data-testid='delivery-email']")
    CONFIRM_CHECKBOX = (By.CSS_SELECTOR, "[data-testid='confirm-information']")
    SUBMIT_BTN = (By.CSS_SELECTOR, "[data-testid='submit-request']")
    RESET_BTN = (By.CSS_SELECTOR, "[data-testid='reset-form']")

    # Feedback & Error locators
    SUCCESS_MSG = (By.CSS_SELECTOR, "[data-testid='success-message']")
    ERROR_MSG = (By.CSS_SELECTOR, "[data-testid='error-message']")
    FIELD_ERRORS = {
        "certificate_type": (By.CSS_SELECTOR, "[data-testid='certificate-type-error']"),
        "purpose": (By.CSS_SELECTOR, "[data-testid='purpose-error']"),
        "other_purpose": (By.CSS_SELECTOR, "[data-testid='other-purpose-error']"),
        "quantity": (By.CSS_SELECTOR, "[data-testid='quantity-error']"),
        "contact_email": (By.CSS_SELECTOR, "[data-testid='contact-email-error']"),
        "delivery_method": (By.CSS_SELECTOR, "[data-testid='delivery-method-error']"),
        "confirm_information": (By.CSS_SELECTOR, "[data-testid='confirm-information-error']"),
    }

    # History & Cancel modal locators
    HISTORY_TABLE = (By.CSS_SELECTOR, "[data-testid='request-history-table']")
    HISTORY_ROWS = (By.CSS_SELECTOR, "[data-testid='request-row']")
    CANCEL_MODAL = (By.CSS_SELECTOR, "[data-testid='cancel-confirmation-modal']")
    DISMISS_CANCEL_BTN = (By.CSS_SELECTOR, "[data-testid='dismiss-cancel-button']")
    CONFIRM_CANCEL_BTN = (By.CSS_SELECTOR, "[data-testid='confirm-cancel-button']")

    def __init__(self, driver, timeout=10):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def _safe_click(self, element):
        """Cuộn phần tử vào giữa màn hình trước khi click để tránh ElementClickInterceptedException."""
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

    def login_as(self, username, password="Lab@12345"):
        self.driver.delete_all_cookies()
        self.driver.get(f"{BASE_URL}/login")
        self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='login-username']"))).send_keys(username)
        self.driver.find_element(By.CSS_SELECTOR, "[data-testid='login-password']").send_keys(password)
        self._safe_click(self.driver.find_element(By.CSS_SELECTOR, "[data-testid='login-submit']"))
        self.wait.until(EC.url_contains("/dashboard"))

    def open(self):
        self.driver.get(self.URL)
        self.wait.until(EC.visibility_of_element_located(self.FORM))
        return self

    def select_certificate_type(self, value):
        el = self.wait.until(EC.visibility_of_element_located(self.CERT_TYPE))
        Select(el).select_by_value(value)

    def select_purpose(self, value):
        el = self.wait.until(EC.visibility_of_element_located(self.PURPOSE))
        Select(el).select_by_value(value)

    def set_other_purpose(self, text):
        el = self.wait.until(EC.visibility_of_element_located(self.OTHER_PURPOSE))
        el.clear()
        if text is not None:
            el.send_keys(text)

    def set_quantity(self, value):
        el = self.wait.until(EC.visibility_of_element_located(self.QUANTITY))
        el.clear()
        if value is not None and value != "":
            el.send_keys(str(value))

    def set_email(self, value):
        el = self.wait.until(EC.visibility_of_element_located(self.CONTACT_EMAIL))
        el.clear()
        if value is not None and value != "":
            el.send_keys(value)

    def select_delivery(self, method):
        if method == "office":
            self._safe_click(self.driver.find_element(*self.DELIVERY_OFFICE))
        elif method == "email":
            self._safe_click(self.driver.find_element(*self.DELIVERY_EMAIL))

    def set_confirm(self, checked=True):
        cb = self.driver.find_element(*self.CONFIRM_CHECKBOX)
        if cb.is_selected() != checked:
            self._safe_click(cb)

    def fill_form(
        self,
        cert_type="enrollment",
        purpose="personal_file",
        other_purpose=None,
        quantity="1",
        email="sv001@stl.test",
        delivery="office",
        confirm=True,
    ):
        if cert_type is not None:
            self.select_certificate_type(cert_type)
        if purpose is not None:
            self.select_purpose(purpose)
        if purpose == "other" and other_purpose is not None:
            self.set_other_purpose(other_purpose)
        if quantity is not None:
            self.set_quantity(quantity)
        if email is not None:
            self.set_email(email)
        if delivery is not None:
            self.select_delivery(delivery)
        self.set_confirm(confirm)

    def submit(self):
        self._safe_click(self.driver.find_element(*self.SUBMIT_BTN))

    def reset(self):
        self._safe_click(self.driver.find_element(*self.RESET_BTN))

    def get_success_info(self):
        els = self.driver.find_elements(*self.SUCCESS_MSG)
        if not els:
            return None, None
        return els[0].get_attribute("data-code"), els[0].text.strip()

    def get_error_info(self):
        els = self.driver.find_elements(*self.ERROR_MSG)
        if not els:
            return None, None
        return els[0].get_attribute("data-code"), els[0].text.strip()

    def get_field_error(self, field_name):
        locator = self.FIELD_ERRORS[field_name]
        els = self.driver.find_elements(*locator)
        if not els:
            return None, None
        return els[0].get_attribute("data-code"), els[0].text.strip()

    def get_rows(self):
        rows = []
        for tr in self.driver.find_elements(*self.HISTORY_ROWS):
            rows.append({
                "id": int(tr.get_attribute("data-request-id")),
                "code": tr.get_attribute("data-request-code"),
                "status": tr.get_attribute("data-status"),
                "status_text": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-status']").text.strip(),
                "type_text": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-certificate-type']").text.strip(),
                "purpose_text": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-purpose']").text.strip(),
                "quantity": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-quantity']").text.strip(),
                "email": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-contact-email']").text.strip(),
                "delivery_text": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-delivery-method']").text.strip(),
                "created_at": tr.find_element(By.CSS_SELECTOR, "[data-testid='request-created-at']").text.strip(),
                "element": tr,
            })
        return rows

    def cancel_request_by_code(self, request_code, confirm=True):
        row_sel = f"[data-testid='request-row'][data-request-code='{request_code}']"
        row = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, row_sel)))
        btn = row.find_element(By.CSS_SELECTOR, "[data-testid='cancel-request-button']")
        self._safe_click(btn)
        self.wait.until(EC.visibility_of_element_located(self.CANCEL_MODAL))
        if confirm:
            self._safe_click(self.driver.find_element(*self.CONFIRM_CANCEL_BTN))
            self.wait.until(EC.visibility_of_element_located(self.SUCCESS_MSG))
        else:
            self._safe_click(self.driver.find_element(*self.DISMISS_CANCEL_BTN))

    def cancel_all_pending_except(self, keep_codes=()):
        """Helper dọn dữ liệu để test lặp lại độc lập."""
        while True:
            self.open()
            pending = [r for r in self.get_rows() if r["status"] == "pending" and r["code"] not in keep_codes]
            if not pending:
                break
            self.cancel_request_by_code(pending[0]["code"], confirm=True)

    def get_csrf_token(self):
        return self.driver.find_element(By.CSS_SELECTOR, "input[name='_token']").get_attribute("value")

    def get_cookies_dict(self):
        return {c["name"]: c["value"] for c in self.driver.get_cookies()}
