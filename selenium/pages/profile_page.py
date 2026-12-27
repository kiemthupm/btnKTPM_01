from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class ProfilePage:
    """Lưu vị trí các ô nhập và thao tác chính trên trang /profile."""

    # --- 1. Vị trí các phần tử (selector lấy từ F12 trên trang /profile) ---
    READONLY_GRID = (By.CSS_SELECTOR, ".readonly-grid")
    PREFERRED_METHOD = (By.CSS_SELECTOR, "#preferred-contact-method")
    EMAIL_INPUT = (By.CSS_SELECTOR, "#contact-email")
    PHONE_INPUT = (By.CSS_SELECTOR, "#contact-phone")
    ADDRESS_INPUT = (By.CSS_SELECTOR, "textarea[name='address']")
    EMERGENCY_NAME_INPUT = (By.CSS_SELECTOR, "input[name='emergency_contact_name']")
    EMERGENCY_PHONE_INPUT = (By.CSS_SELECTOR, "input[name='emergency_contact_phone']")
    SAVE_BUTTON = (By.CSS_SELECTOR, "form.form-grid button[type='submit']")
    SUCCESS_ALERT = (By.CSS_SELECTOR, ".alert-success")
    ERROR_ALERT = (By.CSS_SELECTOR, ".alert-danger")

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    # --- 2. Các hành động chính trên trang ---
    def open(self):
        self.driver.get(f"{self.base_url}/profile")
        self.wait.until(EC.visibility_of_element_located(self.EMAIL_INPUT))
        return self

    def select_preferred_method(self, value):
        """value là 'email' hoặc 'phone'."""
        dropdown = Select(self.driver.find_element(*self.PREFERRED_METHOD))
        dropdown.select_by_value(value)

    def _type(self, locator, value):
        """Xóa nội dung cũ (nếu có) rồi gõ giá trị mới."""
        element = self.driver.find_element(*locator)
        element.clear()
        if value is not None:
            element.send_keys(value)

    def fill_profile(self, email=None, phone=None, address=None,
                     emergency_name=None, emergency_phone=None,
                     preferred_method=None):
        """Điền các trường muốn thay đổi; bỏ qua trường để None."""
        if preferred_method is not None:
            self.select_preferred_method(preferred_method)
        if email is not None:
            self._type(self.EMAIL_INPUT, email)
        if phone is not None:
            self._type(self.PHONE_INPUT, phone)
        if address is not None:
            self._type(self.ADDRESS_INPUT, address)
        if emergency_name is not None:
            self._type(self.EMERGENCY_NAME_INPUT, emergency_name)
        if emergency_phone is not None:
            self._type(self.EMERGENCY_PHONE_INPUT, emergency_phone)

    def click_save(self):
        btn = self.driver.find_element(*self.SAVE_BUTTON)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        self.driver.execute_script("arguments[0].click();", btn)

    def get_value(self, locator):
        return self.driver.find_element(*locator).get_attribute("value")

    def get_alert_text(self, locator):
        try:
            el = WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(locator)
            )
            return el.text.strip()
        except Exception:
            return ""

    def get_success_message(self):
        return self.get_alert_text(self.SUCCESS_ALERT)

    def get_error_message(self):
        return self.get_alert_text(self.ERROR_ALERT)

    def get_validation_message(self, locator):
        """Đọc tooltip báo lỗi HTML5 của trình duyệt (nếu có)."""
        return self.driver.find_element(*locator).get_attribute("validationMessage") or ""

