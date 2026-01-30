"""
guicli - CLI tool for human-like UI automation on desktop and web.
"""

__version__ = "0.1.0"
__author__ = "guicli team"

from guicli.exceptions import (
    GuiCLIError,
    ValidationError,
    PlatformError,
    DesktopError,
    WebError,
    TemplateNotFoundError,
    ElementNotFoundError,
    ScriptError,
    ConfigError,
)
from guicli.config import Config, ConfigManager, get_default_config
from guicli.logger import Logger

__all__ = [
    "GuiCLIError",
    "ValidationError",
    "PlatformError",
    "DesktopError",
    "WebError",
    "TemplateNotFoundError",
    "ElementNotFoundError",
    "ScriptError",
    "ConfigError",
    "Config",
    "ConfigManager",
    "get_default_config",
    "Logger",
]
