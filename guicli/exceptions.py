"""
Exception hierarchy for guicli.
"""


class GuiCLIError(Exception):
    """Base exception for all guicli errors."""
    pass


class ValidationError(GuiCLIError):
    """Error for invalid input parameters."""
    pass


class PlatformError(GuiCLIError):
    """Error related to unsupported platform or missing permissions."""
    pass


class DesktopError(GuiCLIError):
    """Error from desktop adapter."""
    pass


class WebError(GuiCLIError):
    """Error from web adapter."""
    pass


class TemplateNotFoundError(GuiCLIError):
    """Template not found after retries."""
    
    def __init__(self, template_path: str, retries: int):
        self.template_path = template_path
        self.retries = retries
        super().__init__(f"Template '{template_path}' not found after {retries} retries")


class ElementNotFoundError(WebError):
    """Web element not found."""
    
    def __init__(self, selector: str, timeout: int):
        self.selector = selector
        self.timeout = timeout
        super().__init__(f"Element '{selector}' not found after {timeout}s timeout")


class ScriptError(GuiCLIError):
    """Error parsing or executing script."""
    pass


class ConfigError(GuiCLIError):
    """Error loading or parsing config."""
    pass
