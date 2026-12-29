from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class PasswordPage:
    """Page Object cho khu vực Đổi mật khẩu trên trang /profile (PW01-PW03)."""

    # --- 1. Vị trí các phần tử (cập nhật lại nếu F12 trên web khác name/id) ---
    CURRENT_PASS_INPUT = (By.CSS_SELECTOR, "input[name='current_password']")
    NEW_PASS_INPUT = (By.CSS_SELECTOR, "input[name='password'], input[name='new_password']")
    CONFIRM_PASS_INPUT = (By.CSS_SELECTOR, "input[name='password_confirmation'], input[name='new_password_confirmation']")
    SUBMIT_BUTTON = (By.XPATH, "//form[.//input[@type='password']]//button[@type='submit']")
    SUCCESS_ALERT = (By.CSS_SELECTOR, ".alert-success")
    ERROR_ALERT = (By.CSS_SELECTOR, ".alert-danger, .invalid-feedback")

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    # --- 2. Các hành động chính ---
    def open(self):
        self.driver.get(f"{self.base_url}/profile")
        self.wait.until(EC.visibility_of_element_located(self.CURRENT_PASS_INPUT))
        return self

    def _type(self, locator, value):
        el = self.driver.find_element(*locator)
        el.clear()
        if value is not None:
            el.send_keys(value)

    def fill_password_form(self, current_pass="", new_pass="", confirm_pass=""):
        self._type(self.CURRENT_PASS_INPUT, current_pass)
        self._type(self.NEW_PASS_INPUT, new_pass)
        self._type(self.CONFIRM_PASS_INPUT, confirm_pass)

    def click_change_password(self):
        btn = self.driver.find_element(*self.SUBMIT_BUTTON)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        self.driver.execute_script("arguments[0].click();", btn)

    def get_input_type(self, locator):
        return self.driver.find_element(*locator).get_attribute("type")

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
        return self.driver.find_element(*locator).get_attribute("validationMessage") or ""