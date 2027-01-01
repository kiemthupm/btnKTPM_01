"""Test kiểm tra nhanh: môi trường Selenium của nhóm có chạy được không.

Dùng fixture `driver` trong selenium/conftest.py. Chạy riêng: pytest -m smoke
"""
import pytest
from pages.login_page import LoginPage

pytestmark = pytest.mark.smoke


def test_trang_dang_nhap_hien_thi(driver):
    page = LoginPage(driver).open()
    assert driver.find_element(*page.USERNAME).is_displayed()
    assert driver.find_element(*page.PASSWORD).is_displayed()
    assert driver.find_element(*page.SUBMIT).is_displayed()


def test_lg04_dang_nhap_thanh_cong(driver):
    """LG04: tài khoản hợp lệ thì chuyển tới /dashboard."""
    page = LoginPage(driver).open()
    page.login('sv001', 'Lab@12345')
    page.wait.until(lambda d: d.current_url.rstrip('/').endswith('/dashboard'))
    assert not driver.current_url.rstrip('/').endswith('/login')
