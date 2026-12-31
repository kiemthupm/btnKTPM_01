"""Test kiểm tra nhanh: khung Selenium của nhóm có chạy được không."""
import pytest
from pages.login_page import LoginPage

pytestmark = pytest.mark.smoke


def test_trang_dang_nhap_hien_thi(driver, base_url):
    page = LoginPage(driver, base_url).open()
    assert driver.find_element(*page.USERNAME).is_displayed()
    assert driver.find_element(*page.PASSWORD).is_displayed()
    assert driver.find_element(*page.SUBMIT).is_displayed()


def test_lg04_dang_nhap_thanh_cong(driver, base_url):
    """LG04: tài khoản hợp lệ thì chuyển tới /dashboard."""
    page = LoginPage(driver, base_url).open()
    page.login('sv001', 'Lab@12345')
    page.wait.until(lambda d: d.current_url.rstrip('/').endswith('/dashboard'))
    assert not driver.current_url.rstrip('/').endswith('/login')
