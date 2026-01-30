"""
Unit tests for Web Adapter.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from guicli.adapters.web import WebAdapter
from guicli.exceptions import WebError, ElementNotFoundError, ValidationError


@pytest.fixture
def mock_playwright():
    """Mock Playwright module."""
    with patch('guicli.adapters.web.sync_playwright') as mock_sync:
        # Create mock hierarchy
        mock_playwright_instance = MagicMock()
        mock_browser = MagicMock()
        mock_context = MagicMock()
        mock_page = MagicMock()
        
        # Setup the chain
        mock_sync.return_value.start.return_value = mock_playwright_instance
        mock_playwright_instance.chromium.launch.return_value = mock_browser
        mock_playwright_instance.firefox.launch.return_value = mock_browser
        mock_playwright_instance.webkit.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page
        
        yield {
            'sync': mock_sync,
            'playwright': mock_playwright_instance,
            'browser': mock_browser,
            'context': mock_context,
            'page': mock_page
        }


class TestWebAdapterInit:
    """Tests for WebAdapter initialization."""
    
    def test_init_default_browser(self):
        """Test initialization with default browser."""
        adapter = WebAdapter()
        assert adapter.browser_type == "chromium"
        assert adapter.headless == False
    
    def test_init_custom_browser(self):
        """Test initialization with custom browser."""
        adapter = WebAdapter(browser="firefox", headless=True)
        assert adapter.browser_type == "firefox"
        assert adapter.headless == True
    
    def test_init_lazy_browser_creation(self):
        """Test that browser is not created until first use."""
        adapter = WebAdapter()
        assert adapter._browser is None
        assert adapter._page is None


class TestWebAdapterContextManager:
    """Tests for context manager protocol."""
    
    def test_context_manager_initializes_browser(self, mock_playwright):
        """Test that entering context initializes browser."""
        with WebAdapter() as adapter:
            assert adapter._browser is not None
            assert adapter._page is not None
    
    def test_context_manager_closes_browser(self, mock_playwright):
        """Test that exiting context closes browser."""
        mocks = mock_playwright
        
        with WebAdapter() as adapter:
            pass
        
        # Verify cleanup was called
        mocks['page'].close.assert_called_once()
        mocks['context'].close.assert_called_once()
        mocks['browser'].close.assert_called_once()
        mocks['playwright'].stop.assert_called_once()


class TestWebAdapterNavigate:
    """Tests for navigate method."""
    
    def test_navigate_valid_url(self, mock_playwright):
        """Test navigating to valid URL."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        mock_playwright['page'].goto.assert_called_once_with(
            "https://example.com",
            timeout=30000
        )
    
    def test_navigate_with_custom_timeout(self, mock_playwright):
        """Test navigating with custom timeout."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com", timeout=60)
        
        mock_playwright['page'].goto.assert_called_once_with(
            "https://example.com",
            timeout=60000
        )
    
    def test_navigate_http_url(self, mock_playwright):
        """Test navigating to HTTP URL."""
        adapter = WebAdapter()
        adapter.navigate("http://example.com")
        
        mock_playwright['page'].goto.assert_called_once()
    
    def test_navigate_empty_url(self):
        """Test navigating to empty URL."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="URL must be a non-empty string"):
            adapter.navigate("")
    
    def test_navigate_invalid_protocol(self):
        """Test navigating to URL with invalid protocol."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Invalid URL protocol"):
            adapter.navigate("ftp://example.com")
    
    def test_navigate_timeout_error(self, mock_playwright):
        """Test handling of navigation timeout."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        mock_playwright['page'].goto.side_effect = PlaywrightTimeoutError("Timeout")
        
        adapter = WebAdapter()
        with pytest.raises(WebError, match="timed out after 30s"):
            adapter.navigate("https://example.com")


class TestWebAdapterClick:
    """Tests for click method."""
    
    def test_click_valid_selector(self, mock_playwright):
        """Test clicking element with valid selector."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.click("#button")
        
        mock_playwright['page'].click.assert_called_once_with(
            "#button",
            timeout=10000
        )
    
    def test_click_with_custom_timeout(self, mock_playwright):
        """Test clicking with custom timeout."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.click("#button", timeout=5)
        
        mock_playwright['page'].click.assert_called_once_with(
            "#button",
            timeout=5000
        )
    
    def test_click_empty_selector(self):
        """Test clicking with empty selector."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Selector must be non-empty"):
            adapter.click("")
    
    def test_click_element_not_found(self, mock_playwright):
        """Test clicking element that doesn't exist."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        mock_playwright['page'].click.side_effect = PlaywrightTimeoutError("Timeout")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        with pytest.raises(ElementNotFoundError) as exc_info:
            adapter.click("#nonexistent", timeout=5)
        
        assert exc_info.value.selector == "#nonexistent"
        assert exc_info.value.timeout == 5


class TestWebAdapterTypeText:
    """Tests for type_text method."""
    
    def test_type_text_valid(self, mock_playwright):
        """Test typing text into element."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.type_text("#input", "Hello World")
        
        mock_playwright['page'].fill.assert_called_once_with("#input", "")
        mock_playwright['page'].type.assert_called_once_with(
            "#input",
            "Hello World",
            delay=100
        )
    
    def test_type_text_with_custom_delay(self, mock_playwright):
        """Test typing with custom delay."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.type_text("#input", "Test", delay=0.05)
        
        mock_playwright['page'].type.assert_called_once_with(
            "#input",
            "Test",
            delay=50
        )
    
    def test_type_text_empty_selector(self):
        """Test typing with empty selector."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Selector must be non-empty"):
            adapter.type_text("", "text")
    
    def test_type_text_non_string(self):
        """Test typing non-string value."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Text must be a string"):
            adapter.type_text("#input", 123)
    
    def test_type_text_too_long(self):
        """Test typing text that's too long."""
        adapter = WebAdapter()
        long_text = "a" * 10001
        
        with pytest.raises(ValidationError, match="Text too long"):
            adapter.type_text("#input", long_text)
    
    def test_type_text_element_not_found(self, mock_playwright):
        """Test typing into element that doesn't exist."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        mock_playwright['page'].fill.side_effect = PlaywrightTimeoutError("Timeout")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        with pytest.raises(ElementNotFoundError):
            adapter.type_text("#nonexistent", "text")


class TestWebAdapterSelect:
    """Tests for select method."""
    
    def test_select_valid(self, mock_playwright):
        """Test selecting option in dropdown."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.select("#dropdown", "option1")
        
        mock_playwright['page'].select_option.assert_called_once_with(
            "#dropdown",
            "option1"
        )
    
    def test_select_empty_selector(self):
        """Test selecting with empty selector."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Selector must be non-empty"):
            adapter.select("", "value")
    
    def test_select_non_string_value(self):
        """Test selecting with non-string value."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Value must be a string"):
            adapter.select("#dropdown", 123)
    
    def test_select_element_not_found(self, mock_playwright):
        """Test selecting in element that doesn't exist."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        mock_playwright['page'].select_option.side_effect = PlaywrightTimeoutError("Timeout")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        with pytest.raises(ElementNotFoundError):
            adapter.select("#nonexistent", "value")


class TestWebAdapterWaitForSelector:
    """Tests for wait_for_selector method."""
    
    def test_wait_for_selector_valid(self, mock_playwright):
        """Test waiting for element to appear."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.wait_for_selector("#element")
        
        mock_playwright['page'].wait_for_selector.assert_called_once_with(
            "#element",
            timeout=10000
        )
    
    def test_wait_for_selector_with_custom_timeout(self, mock_playwright):
        """Test waiting with custom timeout."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.wait_for_selector("#element", timeout=5)
        
        mock_playwright['page'].wait_for_selector.assert_called_once_with(
            "#element",
            timeout=5000
        )
    
    def test_wait_for_selector_empty(self):
        """Test waiting with empty selector."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Selector must be non-empty"):
            adapter.wait_for_selector("")
    
    def test_wait_for_selector_timeout(self, mock_playwright):
        """Test waiting for element that doesn't appear."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        mock_playwright['page'].wait_for_selector.side_effect = PlaywrightTimeoutError("Timeout")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        with pytest.raises(ElementNotFoundError):
            adapter.wait_for_selector("#nonexistent", timeout=5)


class TestWebAdapterScreenshot:
    """Tests for screenshot method."""
    
    def test_screenshot_valid_path(self, mock_playwright):
        """Test taking screenshot with valid path."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        result = adapter.screenshot("/tmp/test.png")
        
        assert result == "/tmp/test.png"
        mock_playwright['page'].screenshot.assert_called_once_with(
            path="/tmp/test.png",
            full_page=False
        )
    
    def test_screenshot_full_page(self, mock_playwright):
        """Test taking full page screenshot."""
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.screenshot("/tmp/test.png", full_page=True)
        
        mock_playwright['page'].screenshot.assert_called_once_with(
            path="/tmp/test.png",
            full_page=True
        )
    
    def test_screenshot_empty_path(self):
        """Test screenshot with empty path."""
        adapter = WebAdapter()
        with pytest.raises(ValidationError, match="Screenshot path must be non-empty"):
            adapter.screenshot("")
    
    def test_screenshot_error(self, mock_playwright):
        """Test handling of screenshot errors."""
        mock_playwright['page'].screenshot.side_effect = Exception("Screenshot error")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        with pytest.raises(WebError, match="Failed to take screenshot"):
            adapter.screenshot("/tmp/test.png")


class TestWebAdapterClose:
    """Tests for close method."""
    
    def test_close_cleans_up_resources(self, mock_playwright):
        """Test that close cleans up all resources."""
        mocks = mock_playwright
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        adapter.close()
        
        # Verify cleanup was called
        mocks['page'].close.assert_called_once()
        mocks['context'].close.assert_called_once()
        mocks['browser'].close.assert_called_once()
        mocks['playwright'].stop.assert_called_once()
    
    def test_close_handles_errors_gracefully(self, mock_playwright):
        """Test that close handles errors gracefully."""
        mock_playwright['page'].close.side_effect = Exception("Close error")
        
        adapter = WebAdapter()
        adapter.navigate("https://example.com")
        
        # Should not raise exception
        adapter.close()


class TestWebAdapterBrowserTypes:
    """Tests for different browser types."""
    
    def test_chromium_browser(self, mock_playwright):
        """Test initializing with Chromium browser."""
        adapter = WebAdapter(browser="chromium")
        adapter.navigate("https://example.com")
        
        mock_playwright['playwright'].chromium.launch.assert_called_once_with(headless=False)
    
    def test_firefox_browser(self, mock_playwright):
        """Test initializing with Firefox browser."""
        adapter = WebAdapter(browser="firefox")
        adapter.navigate("https://example.com")
        
        mock_playwright['playwright'].firefox.launch.assert_called_once_with(headless=False)
    
    def test_webkit_browser(self, mock_playwright):
        """Test initializing with WebKit browser."""
        adapter = WebAdapter(browser="webkit")
        adapter.navigate("https://example.com")
        
        mock_playwright['playwright'].webkit.launch.assert_called_once_with(headless=False)
    
    def test_invalid_browser_type(self, mock_playwright):
        """Test initializing with invalid browser type."""
        adapter = WebAdapter(browser="invalid")
        
        with pytest.raises(WebError, match="Failed to initialize browser"):
            adapter.navigate("https://example.com")
    
    def test_headless_mode(self, mock_playwright):
        """Test initializing in headless mode."""
        adapter = WebAdapter(browser="chromium", headless=True)
        adapter.navigate("https://example.com")
        
        mock_playwright['playwright'].chromium.launch.assert_called_once_with(headless=True)
