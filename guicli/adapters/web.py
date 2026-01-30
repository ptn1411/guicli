"""
Web automation adapter using Playwright.
"""

from typing import Optional, Literal
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page, TimeoutError as PlaywrightTimeoutError
from guicli.exceptions import WebError, ElementNotFoundError, ValidationError
from guicli.utils.retry import retry_operation


class WebAdapter:
    """
    Web automation adapter using Playwright.
    
    Supports Chrome, Firefox, and Edge browsers with various selector types
    including CSS, XPath, text, and data-testid.
    """
    
    def __init__(
        self,
        browser: Literal["chromium", "firefox", "webkit"] = "chromium",
        headless: bool = False
    ):
        """
        Initialize WebAdapter with specified browser.
        
        Args:
            browser: Browser type - "chromium", "firefox", or "webkit"
            headless: Whether to run browser in headless mode
            
        Raises:
            WebError: If browser initialization fails
        """
        self.browser_type = browser
        self.headless = headless
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        
    def __enter__(self):
        """Context manager entry - initialize browser."""
        self._initialize_browser()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup browser."""
        self.close()
        return False
        
    def _initialize_browser(self):
        """Initialize Playwright browser instance."""
        if self._browser is not None:
            return
            
        try:
            self._playwright = sync_playwright().start()
            
            # Select browser based on type
            if self.browser_type == "chromium":
                self._browser = self._playwright.chromium.launch(headless=self.headless)
            elif self.browser_type == "firefox":
                self._browser = self._playwright.firefox.launch(headless=self.headless)
            elif self.browser_type == "webkit":
                self._browser = self._playwright.webkit.launch(headless=self.headless)
            else:
                raise ValidationError(
                    f"Invalid browser type: {self.browser_type}. "
                    f"Must be one of: chromium, firefox, webkit"
                )
                
            # Create context and page
            self._context = self._browser.new_context()
            self._page = self._context.new_page()
            
        except Exception as e:
            raise WebError(f"Failed to initialize browser '{self.browser_type}': {e}")
            
    def navigate(self, url: str, timeout: int = 30, retries: int = 2) -> None:
        """
        Navigate to specified URL with retry logic.
        
        Args:
            url: URL to navigate to
            timeout: Navigation timeout in seconds
            retries: Number of retry attempts on failure (default 2)
            
        Raises:
            ValidationError: If URL is invalid
            WebError: If navigation fails after all retries
        """
        # Validate URL
        if not url or not isinstance(url, str):
            raise ValidationError("URL must be a non-empty string")
            
        # Whitelist protocols
        if not (url.startswith("http://") or url.startswith("https://")):
            raise ValidationError(
                f"Invalid URL protocol. Only http:// and https:// are allowed: {url}"
            )
            
        self._initialize_browser()
        
        def _navigate_once():
            try:
                self._page.goto(url, timeout=timeout * 1000)  # Convert to milliseconds
            except PlaywrightTimeoutError:
                raise WebError(f"Navigation to '{url}' timed out after {timeout}s")
            except Exception as e:
                raise WebError(f"Failed to navigate to '{url}': {e}")
        
        # Apply retry logic with exponential backoff (default 2 retries, 2s initial delay)
        retry_operation(
            _navigate_once,
            retries=retries,
            initial_delay=2.0,
            backoff_factor=2.0,
            exceptions=(WebError,)
        )
            
    def click(self, selector: str, timeout: int = 10, retries: int = 3) -> None:
        """
        Click element matching selector with retry logic.
        
        Args:
            selector: Element selector (CSS, XPath, text, data-testid)
            timeout: Timeout in seconds to wait for element
            retries: Number of retry attempts on failure (default 3)
            
        Raises:
            ElementNotFoundError: If element not found after all retries
            WebError: If click fails
        """
        if not selector:
            raise ValidationError("Selector must be non-empty")
            
        self._initialize_browser()
        
        def _click_once():
            try:
                self._page.click(selector, timeout=timeout * 1000)
            except PlaywrightTimeoutError:
                raise ElementNotFoundError(selector, timeout)
            except Exception as e:
                raise WebError(f"Failed to click element '{selector}': {e}")
        
        # Apply retry logic with exponential backoff (default 3 retries, 1s initial delay)
        retry_operation(
            _click_once,
            retries=retries,
            initial_delay=1.0,
            backoff_factor=2.0,
            exceptions=(ElementNotFoundError, WebError)
        )
            
    def type_text(self, selector: str, text: str, delay: float = 0.1, retries: int = 3) -> None:
        """
        Type text into element matching selector with retry logic.
        
        Args:
            selector: Element selector
            text: Text to type
            delay: Delay between keystrokes in seconds
            retries: Number of retry attempts on failure (default 3)
            
        Raises:
            ElementNotFoundError: If element not found after all retries
            ValidationError: If text is too long
            WebError: If typing fails
        """
        if not selector:
            raise ValidationError("Selector must be non-empty")
            
        if not isinstance(text, str):
            raise ValidationError("Text must be a string")
            
        # Limit text length for safety
        if len(text) > 10000:
            raise ValidationError(f"Text too long: {len(text)} chars (max 10000)")
            
        self._initialize_browser()
        
        def _type_once():
            try:
                # Wait for element and clear existing content
                self._page.fill(selector, "")
                # Type with delay
                self._page.type(selector, text, delay=delay * 1000)  # Convert to milliseconds
            except PlaywrightTimeoutError:
                raise ElementNotFoundError(selector, 10)
            except Exception as e:
                raise WebError(f"Failed to type into element '{selector}': {e}")
        
        # Apply retry logic with exponential backoff (default 3 retries, 1s initial delay)
        retry_operation(
            _type_once,
            retries=retries,
            initial_delay=1.0,
            backoff_factor=2.0,
            exceptions=(ElementNotFoundError, WebError)
        )
            
    def select(self, selector: str, value: str) -> None:
        """
        Select option in dropdown element.
        
        Args:
            selector: Dropdown element selector
            value: Option value to select
            
        Raises:
            ElementNotFoundError: If element not found
            WebError: If selection fails
        """
        if not selector:
            raise ValidationError("Selector must be non-empty")
            
        if not isinstance(value, str):
            raise ValidationError("Value must be a string")
            
        self._initialize_browser()
        
        try:
            self._page.select_option(selector, value)
        except PlaywrightTimeoutError:
            raise ElementNotFoundError(selector, 10)
        except Exception as e:
            raise WebError(f"Failed to select option '{value}' in '{selector}': {e}")
            
    def wait_for_selector(self, selector: str, timeout: int = 10, retries: int = 3) -> None:
        """
        Wait for element matching selector to appear with retry logic.
        
        Args:
            selector: Element selector
            timeout: Timeout in seconds
            retries: Number of retry attempts on failure (default 3)
            
        Raises:
            ElementNotFoundError: If element not found after all retries
        """
        if not selector:
            raise ValidationError("Selector must be non-empty")
            
        self._initialize_browser()
        
        def _wait_once():
            try:
                self._page.wait_for_selector(selector, timeout=timeout * 1000)
            except PlaywrightTimeoutError:
                raise ElementNotFoundError(selector, timeout)
            except Exception as e:
                raise WebError(f"Failed waiting for selector '{selector}': {e}")
        
        # Apply retry logic with exponential backoff (default 3 retries, 1s initial delay)
        retry_operation(
            _wait_once,
            retries=retries,
            initial_delay=1.0,
            backoff_factor=2.0,
            exceptions=(ElementNotFoundError, WebError)
        )
            
    def screenshot(self, path: str, full_page: bool = False) -> str:
        """
        Take screenshot of current page.
        
        Args:
            path: Output file path
            full_page: Whether to capture full page or just viewport
            
        Returns:
            Path to saved screenshot
            
        Raises:
            WebError: If screenshot fails
        """
        if not path:
            raise ValidationError("Screenshot path must be non-empty")
            
        self._initialize_browser()
        
        try:
            self._page.screenshot(path=path, full_page=full_page)
            return path
        except Exception as e:
            raise WebError(f"Failed to take screenshot: {e}")
            
    def close(self) -> None:
        """
        Close browser and cleanup resources.
        """
        try:
            if self._page:
                self._page.close()
                self._page = None
                
            if self._context:
                self._context.close()
                self._context = None
                
            if self._browser:
                self._browser.close()
                self._browser = None
                
            if self._playwright:
                self._playwright.stop()
                self._playwright = None
        except Exception:
            # Suppress cleanup errors
            pass
