import os
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
DEFAULT_USER = "sv001"
DEFAULT_PASS = "Lab@12345"


@pytest.fixture
def driver():
    options = Options()
    # Mở trình duyệt ở chế độ thường để dễ quan sát khi test chạy
    options.add_argument("--window-size=1280,900")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    yield browser
    browser.quit()


@pytest.fixture
def logged_in_driver(driver):
    """Tự động đăng nhập bằng tài khoản sv001 trước khi chạy test."""
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='login-username']"))).send_keys(DEFAULT_USER)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-password']").send_keys(DEFAULT_PASS)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-submit']").click()
    wait.until(EC.url_contains("/dashboard"))
    return driver
