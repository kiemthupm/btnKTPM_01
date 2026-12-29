from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class SectionsPage:
    """Page Object cho trang /sections và trang Môn học đăng ký (CS01-CS03, RG01-RG07)."""

    # --- 1. Locator trên trang /sections ---
    SEMESTER_HEADINGS = (By.CSS_SELECTOR, "h1, h2, .page-title")
    SEARCH_INPUT = (By.CSS_SELECTOR, "input[type='search'], input[name='q'], input[name='search'], input[name='keyword']")
    SEARCH_BUTTON = (By.XPATH, "//form[.//input]//button[@type='submit' and (contains(.,'Tìm') or contains(.,'Search') or contains(.,'Lọc'))]")
    CLEAR_FILTER_BUTTON = (By.XPATH, "//a[contains(.,'Xóa lọc') or contains(.,'Clear') or contains(.,'Đặt lại')] | //button[contains(.,'Xóa lọc') or contains(.,'Clear')]")
    SECTION_ROWS = (By.CSS_SELECTOR, "table tbody tr")
    FULL_BADGES = (By.XPATH, "//*[contains(text(),'Đã đầy') or contains(text(),'Hết chỗ') or contains(text(),'Full')]")
    REGISTER_BUTTONS = (By.XPATH, "//table//tbody//tr//button[contains(.,'Đăng ký')]")
    SUCCESS_ALERT = (By.CSS_SELECTOR, ".alert-success")
    ERROR_ALERT = (By.CSS_SELECTOR, ".alert-danger")

    # --- 2. Locator trên trang Môn học đăng ký ---
    ENROLLED_CANCEL_BUTTONS = (By.XPATH, "//table//tbody//tr//button[contains(.,'Hủy')]")

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    def open_sections(self):
        self.driver.get(f"{self.base_url}/sections")
        self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        return self

    def open_enrolled(self, path="/registrations"):
        """Mở trang Môn học đăng ký (chỉnh lại path nếu route của nhóm là /enrollments)."""
        self.driver.get(f"{self.base_url}{path}")
        self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        return self

    def search(self, keyword):
        inp = self.wait.until(EC.visibility_of_element_located(self.SEARCH_INPUT))
        inp.clear()
        if keyword is not None:
            inp.send_keys(keyword)
        buttons = self.driver.find_elements(*self.SEARCH_BUTTON)
        if buttons:
            buttons[0].click()
        else:
            inp.submit()

    def clear_filter(self):
        try:
            btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable(self.CLEAR_FILTER_BUTTON)
            )
            btn.click()
            return True
        except Exception:
            return False

    def get_rows_text(self):
        return [r.text.strip() for r in self.driver.find_elements(*self.SECTION_ROWS)]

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