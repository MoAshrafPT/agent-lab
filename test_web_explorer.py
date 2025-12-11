import builtins
import importlib
import types
from unittest.mock import MagicMock, patch

import pytest

# Patch paths - must patch where the functions are USED, not where they're defined
GET_PAGE_PATH = "tools.toolkit.web_explorer.get_page"
CLOSE_PAGE_PATH = "tools.toolkit.web_explorer.close_page"

# ---------- goto_url ----------
def test_goto_url_success():
    mock_page = MagicMock()
    mock_response = MagicMock()
    mock_response.status = 200
    mock_page.goto.return_value = mock_response
    mock_page.title.return_value = "Test Title"
    mock_page.url = "https://example.com"
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.goto_url("https://example.com")
    assert "Navigated to: Test Title" in result
    assert "URL: https://example.com" in result
    assert "HTTP Status: 200" in result

def test_goto_url_failure():
    mock_page = MagicMock()
    mock_page.goto.side_effect = Exception("boom")
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.goto_url("https://bad.url")
    assert "Failed to navigate to https://bad.url" in result
    assert "boom" in result

# ---------- get_page_content ----------
def test_get_page_content_text():
    mock_page = MagicMock()
    mock_locator = MagicMock()
    mock_locator.inner_text.return_value = "page text"
    mock_page.locator.return_value = mock_locator
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.get_page_content(mode="text")
    assert result == "page text"

def test_get_page_content_html_using_content_method():
    mock_page = MagicMock()
    mock_page.content.return_value = "<html>...</html>"
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.get_page_content(mode="html")
    assert result == "<html>...</html>"

def test_get_page_content_invalid_mode():
    mock_page = MagicMock()
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.get_page_content(mode="unknown")
    assert result == "Invalid mode"

# ---------- click_element ----------
def test_click_element_css_success():
    mock_page = MagicMock()
    mock_element = MagicMock()
    mock_page.locator.return_value = mock_element
    mock_page.url = "https://after.click"
    mock_element.first = mock_element
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.click_element("#btn")
    mock_element.click.assert_called_once()
    assert "Clicked: #btn" in result
    assert "New URL: https://after.click" in result

def test_click_element_text_selector_success():
    mock_page = MagicMock()
    mock_elem = MagicMock()
    mock_page.get_by_text.return_value = mock_elem
    mock_page.url = "https://after.text"
    mock_elem.first = mock_elem
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.click_element("text=Submit")
    mock_elem.click.assert_called_once()
    assert "Clicked: text=Submit" in result
    assert "New URL: https://after.text" in result

def test_click_element_failure():
    mock_page = MagicMock()
    mock_page.locator.side_effect = Exception("no element")
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.click_element("#missing")
    assert "Failed to click '#missing'" in result
    assert "no element" in result

# ---------- fill_input ----------
def test_fill_input_success():
    mock_page = MagicMock()
    mock_elem = MagicMock()
    mock_page.locator.return_value = mock_elem
    mock_elem.first = mock_elem
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.fill_input("#name", "Alice")
    mock_elem.fill.assert_called_once_with("Alice")
    assert "Filled '#name' with value: Alice" == result

def test_fill_input_failure():
    mock_page = MagicMock()
    mock_page.locator.side_effect = Exception("bad locator")
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.fill_input("#bad", "val")
    assert "Failed to fill '#bad'" in result
    assert "bad locator" in result

# ---------- screenshot ----------
def test_screenshot_success():
    mock_page = MagicMock()
    mock_page.screenshot.return_value = b"binarydata"
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.screenshot(full_page=True)
    import base64
    expected = f"data:image/png;base64,{base64.b64encode(b'binarydata').decode('utf-8')}"
    assert result == expected

def test_screenshot_failure():
    mock_page = MagicMock()
    mock_page.screenshot.side_effect = Exception("snap error")
    with patch(GET_PAGE_PATH, return_value=mock_page):
        from tools.toolkit import web_explorer
        result = web_explorer.screenshot()
    assert "Failed to take screenshot" in result
    assert "snap error" in result

# ---------- end_browsing_page ----------
def test_end_browsing_page_success():
    with patch(CLOSE_PAGE_PATH, return_value=None) as mock_close:
        from tools.toolkit import web_explorer
        result = web_explorer.end_browsing_page(session_id="s1")
    mock_close.assert_called_once_with("s1")
    assert "SUCCESS" in result

def test_end_browsing_page_failure():
    with patch(CLOSE_PAGE_PATH, side_effect=Exception("close fail")):
        from tools.toolkit import web_explorer
        result = web_explorer.end_browsing_page(session_id="s2")
    assert "ERROR" in result
    assert "close fail" in result
