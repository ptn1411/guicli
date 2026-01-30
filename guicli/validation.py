"""
Input validation functions for guicli.

Provides centralized validation for all user inputs including coordinates,
file paths, URLs, selectors, and parameter ranges. All validation functions
raise ValidationError with clear, actionable error messages.
"""

import os
import re
from typing import Tuple, Optional
from urllib.parse import urlparse

from guicli.exceptions import ValidationError


def validate_coordinates(
    x: int,
    y: int,
    screen_width: int,
    screen_height: int
) -> None:
    """
    Validate that coordinates are within screen bounds.
    
    Args:
        x: X coordinate to validate.
        y: Y coordinate to validate.
        screen_width: Width of the screen in pixels.
        screen_height: Height of the screen in pixels.
    
    Raises:
        ValidationError: If coordinates are out of bounds.
    """
    if x < 0 or x >= screen_width:
        raise ValidationError(
            f"X coordinate {x} is out of bounds. "
            f"Screen width is {screen_width} (valid range: 0-{screen_width-1})"
        )
    
    if y < 0 or y >= screen_height:
        raise ValidationError(
            f"Y coordinate {y} is out of bounds. "
            f"Screen height is {screen_height} (valid range: 0-{screen_height-1})"
        )


def validate_file_path(
    path: str,
    must_exist: bool = True,
    check_traversal: bool = True
) -> None:
    """
    Validate a file path for security and existence.
    
    Args:
        path: File path to validate.
        must_exist: If True, validates that the file exists.
        check_traversal: If True, checks for path traversal attempts.
    
    Raises:
        ValidationError: If path is invalid, contains traversal, or doesn't exist.
    """
    if not path:
        raise ValidationError("File path cannot be empty")
    
    # Check for path traversal attempts
    if check_traversal:
        # Normalize the path to resolve any .. or . components
        normalized = os.path.normpath(path)
        
        # Check for suspicious patterns
        if ".." in normalized:
            raise ValidationError(
                f"Path traversal detected in '{path}'. "
                "Paths containing '..' are not allowed for security reasons."
            )
    
    # Check if file exists (if required)
    if must_exist and not os.path.exists(path):
        raise ValidationError(f"File not found: '{path}'")


def validate_url(url: str, allowed_protocols: Optional[Tuple[str, ...]] = None) -> None:
    """
    Validate a URL and check protocol whitelist.
    
    Args:
        url: URL to validate.
        allowed_protocols: Tuple of allowed protocols. Default is ('http', 'https').
    
    Raises:
        ValidationError: If URL is invalid or uses disallowed protocol.
    """
    if not url:
        raise ValidationError("URL cannot be empty")
    
    # Set default allowed protocols
    if allowed_protocols is None:
        allowed_protocols = ('http', 'https')
    
    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception as e:
        raise ValidationError(f"Invalid URL format: '{url}' - {e}")
    
    # Check if scheme (protocol) is present
    if not parsed.scheme:
        raise ValidationError(
            f"URL must include protocol (e.g., 'https://'): '{url}'"
        )
    
    # Check if protocol is allowed
    if parsed.scheme.lower() not in allowed_protocols:
        raise ValidationError(
            f"URL protocol '{parsed.scheme}' is not allowed. "
            f"Allowed protocols: {', '.join(allowed_protocols)}"
        )
    
    # Check if netloc (domain) is present
    if not parsed.netloc:
        raise ValidationError(
            f"URL must include a domain: '{url}'"
        )


def validate_selector(selector: str) -> None:
    """
    Validate a web element selector for basic syntax.
    
    Performs basic syntax validation for CSS selectors, XPath, and
    Playwright-specific selectors. Does not guarantee the selector
    will match any elements.
    
    Args:
        selector: Selector string to validate.
    
    Raises:
        ValidationError: If selector has obvious syntax errors.
    """
    if not selector:
        raise ValidationError("Selector cannot be empty")
    
    # Check for common syntax errors
    
    # XPath selectors
    if selector.startswith('//') or selector.startswith('/'):
        # Basic XPath validation
        if selector.count('[') != selector.count(']'):
            raise ValidationError(
                f"Unmatched brackets in XPath selector: '{selector}'"
            )
        if selector.count('(') != selector.count(')'):
            raise ValidationError(
                f"Unmatched parentheses in XPath selector: '{selector}'"
            )
    
    # Text selectors (Playwright-specific)
    elif selector.startswith('text='):
        text_content = selector[5:]
        if not text_content:
            raise ValidationError("Text selector cannot be empty after 'text='")
        
        # Check for regex format
        if text_content.startswith('/') and text_content.endswith('/'):
            # Basic regex validation
            try:
                re.compile(text_content[1:-1])
            except re.error as e:
                raise ValidationError(
                    f"Invalid regex in text selector: '{selector}' - {e}"
                )
    
    # CSS selectors
    else:
        # Check for unmatched brackets/parentheses
        if selector.count('[') != selector.count(']'):
            raise ValidationError(
                f"Unmatched brackets in CSS selector: '{selector}'"
            )
        if selector.count('(') != selector.count(')'):
            raise ValidationError(
                f"Unmatched parentheses in CSS selector: '{selector}'"
            )
        
        # Check for invalid characters at start
        if selector[0] in ['+', '>', '~', ',']:
            raise ValidationError(
                f"CSS selector cannot start with combinator '{selector[0]}': '{selector}'"
            )


def validate_jitter(jitter: int) -> None:
    """
    Validate jitter parameter.
    
    Args:
        jitter: Jitter value in pixels.
    
    Raises:
        ValidationError: If jitter is negative.
    """
    if jitter < 0:
        raise ValidationError(
            f"jitter must be >= 0, got {jitter}"
        )


def validate_speed(speed: float) -> None:
    """
    Validate speed parameter.
    
    Args:
        speed: Speed multiplier value.
    
    Raises:
        ValidationError: If speed is not positive.
    """
    if speed <= 0:
        raise ValidationError(
            f"speed must be > 0, got {speed}"
        )


def validate_threshold(threshold: float) -> None:
    """
    Validate threshold parameter for template matching.
    
    Args:
        threshold: Confidence threshold value.
    
    Raises:
        ValidationError: If threshold is not in range [0.0, 1.0].
    """
    if not 0.0 <= threshold <= 1.0:
        raise ValidationError(
            f"threshold must be in range [0.0, 1.0], got {threshold}"
        )


def validate_delay_range(delay_min: float, delay_max: float) -> None:
    """
    Validate delay range parameters.
    
    Args:
        delay_min: Minimum delay value.
        delay_max: Maximum delay value.
    
    Raises:
        ValidationError: If delays are negative or min > max.
    """
    if delay_min < 0:
        raise ValidationError(
            f"delay_min must be >= 0, got {delay_min}"
        )
    
    if delay_max < 0:
        raise ValidationError(
            f"delay_max must be >= 0, got {delay_max}"
        )
    
    if delay_min > delay_max:
        raise ValidationError(
            f"delay_min ({delay_min}) must be <= delay_max ({delay_max})"
        )


def validate_timeout(timeout: int) -> None:
    """
    Validate timeout parameter.
    
    Args:
        timeout: Timeout value in seconds.
    
    Raises:
        ValidationError: If timeout is not positive.
    """
    if timeout <= 0:
        raise ValidationError(
            f"timeout must be > 0, got {timeout}"
        )


def validate_retries(retries: int) -> None:
    """
    Validate retries parameter.
    
    Args:
        retries: Number of retry attempts.
    
    Raises:
        ValidationError: If retries is negative.
    """
    if retries < 0:
        raise ValidationError(
            f"retries must be >= 0, got {retries}"
        )


def validate_text_length(text: str, max_length: int = 10000) -> None:
    """
    Validate text length.
    
    Args:
        text: Text to validate.
        max_length: Maximum allowed length. Default is 10000 characters.
    
    Raises:
        ValidationError: If text exceeds maximum length.
    """
    if not text:
        raise ValidationError("text cannot be empty")
    
    if len(text) > max_length:
        raise ValidationError(
            f"text length ({len(text)}) exceeds maximum allowed length ({max_length})"
        )


def validate_button_type(button: str) -> None:
    """
    Validate mouse button type.
    
    Args:
        button: Button type string.
    
    Raises:
        ValidationError: If button type is not valid.
    """
    valid_buttons = ["left", "right", "middle"]
    if button not in valid_buttons:
        raise ValidationError(
            f"Invalid button type '{button}'. Must be one of {valid_buttons}"
        )


def validate_clicks(clicks: int) -> None:
    """
    Validate number of clicks.
    
    Args:
        clicks: Number of clicks.
    
    Raises:
        ValidationError: If clicks is not positive.
    """
    if clicks < 1:
        raise ValidationError(
            f"clicks must be >= 1, got {clicks}"
        )


def validate_region(
    region: Tuple[int, int, int, int],
    screen_width: Optional[int] = None,
    screen_height: Optional[int] = None
) -> None:
    """
    Validate screen region coordinates.
    
    Args:
        region: Region tuple (x, y, width, height).
        screen_width: Optional screen width for bounds checking.
        screen_height: Optional screen height for bounds checking.
    
    Raises:
        ValidationError: If region coordinates or dimensions are invalid.
    """
    x, y, width, height = region
    
    # Validate coordinates are non-negative
    if x < 0 or y < 0:
        raise ValidationError(
            f"Region coordinates must be >= 0, got ({x}, {y})"
        )
    
    # Validate dimensions are positive
    if width <= 0 or height <= 0:
        raise ValidationError(
            f"Region dimensions must be > 0, got ({width}, {height})"
        )
    
    # Validate region is within screen bounds if screen size provided
    if screen_width is not None and screen_height is not None:
        if x + width > screen_width:
            raise ValidationError(
                f"Region extends beyond screen width: "
                f"x({x}) + width({width}) = {x + width} > {screen_width}"
            )
        
        if y + height > screen_height:
            raise ValidationError(
                f"Region extends beyond screen height: "
                f"y({y}) + height({height}) = {y + height} > {screen_height}"
            )
