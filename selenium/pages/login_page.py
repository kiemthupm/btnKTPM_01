"""Page Object của trang Đăng nhập (/login)."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class LoginPage:
    USERNAME = (By.CSS_SELECTOR, '[data-testid=login-username]')
    PASSWORD = (By.CSS_SELECTOR, '[data-testid=login-password]')
    REMEMBER = (By.CSS_SELECTOR, 'input[name=remember]')
    SUBMIT = (By.CSS_SELECTOR, '[data-testid=login-submit]')
    ERROR = (By.CSS_SELECTOR, '[data-testid=login-error]')

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    def open(self):
        self.driver.get(f'{self.base_url}/login')
        self.wait.until(EC.visibility_of_element_located(self.USERNAME))
        return self

    def login(self, username, password, remember=False):
        user_box = self.driver.find_element(*self.USERNAME)
        user_box.clear()
        user_box.send_keys(username)
        pass_box = self.driver.find_element(*self.PASSWORD)
        pass_box.clear()
        pass_box.send_keys(password)
        if remember:
            self.driver.find_element(*self.REMEMBER).click()
        self.driver.find_element(*self.SUBMIT).click()

    def error_text(self):
        """Trả về nội dung thông báo lỗi (chỉ hiện lỗi đầu tiên)."""
        return self.wait.until(EC.visibility_of_element_located(self.ERROR)).text.strip()
