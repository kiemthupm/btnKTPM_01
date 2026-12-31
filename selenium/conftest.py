"""Cấu hình dùng chung cho mọi test Selenium của nhóm.

Cách chạy (trong thư mục selenium, đã kích hoạt .venv, web đang chạy):
    pytest
Biến môi trường (không bắt buộc):
    BASE_URL  địa chỉ web, mặc định http://127.0.0.1:8000
    HEADLESS  đặt là 1 để chạy ẩn trình duyệt
"""
import os
import re
from datetime import datetime
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

BASE_URL = os.getenv('BASE_URL', 'http://127.0.0.1:8000')
ARTIFACTS = Path(__file__).parent / 'artifacts'

# Tài khoản mẫu có sẵn trong DatabaseSeeder
DEFAULT_USER = 'sv001'
DEFAULT_PASSWORD = 'Lab@12345'


@pytest.fixture
def base_url():
    return BASE_URL


@pytest.fixture
def driver():
    """Mở một trình duyệt Chrome mới cho mỗi test và đóng lại khi xong."""
    options = Options()
    if os.getenv('HEADLESS') == '1':
        options.add_argument('--headless=new')
    options.add_argument('--window-size=1280,900')
    options.add_argument('--disable-search-engine-choice-screen')
    # Tắt cửa sổ gợi ý lưu / đổi mật khẩu của Chrome, tránh che nút khi test
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('prefs', {
        'credentials_enable_service': False,
        'profile.password_manager_enabled': False,
        'profile.password_manager_leak_detection': False,
    })
    drv = webdriver.Chrome(options=options)
    yield drv
    drv.quit()


@pytest.fixture
def login(driver, base_url):
    """Đăng nhập nhanh. Dùng: login() hoặc login('sv002', 'Lab@12345')."""
    def _login(username=DEFAULT_USER, password=DEFAULT_PASSWORD):
        from pages.login_page import LoginPage
        page = LoginPage(driver, base_url).open()
        page.login(username, password)
        page.wait.until(lambda d: d.current_url.rstrip('/').endswith('/dashboard'))
    return _login


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Test nào FAIL thì tự chụp màn hình vào thư mục artifacts."""
    outcome = yield
    report = outcome.get_result()
    if report.when == 'call' and report.failed:
        drv = item.funcargs.get('driver')
        if drv:
            ARTIFACTS.mkdir(exist_ok=True)
            name = re.sub(r'[^\w\-]+', '_', item.name)
            path = ARTIFACTS / f'{name}_{datetime.now():%H%M%S}.png'
            drv.save_screenshot(str(path))
