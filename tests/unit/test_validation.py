"""
Unit tests for validation module.
"""

import os
import tempfile
import pytest

from guicli.validation import (
    validate_coordinates,
    validate_file_path,
    validate_url,
    validate_selector,
    validate_jitter,
    validate_speed,
    validate_threshold,
    validate_delay_range,
    validate_timeout,
    validate_retries,
    validate_text_length,
    validate_button_type,
    validate_clicks,
    validate_region
)
from guicli.exceptions import ValidationError


class TestValidateCoordinates:
    """Tests for coordinate validation."""
    
    def test_valid_coordinates(self):
        """Test that valid coordinates pass validation."""
        # Should not raise
        validate_coordinates(0, 0, 1920, 1080)
        validate_coordinates(100, 200, 1920, 1080)
        validate_coordinates(1919, 1079, 1920, 1080)
    
    def test_negative_x_coordinate(self):
        """Test that negative X coordinate raises ValidationError."""
        with pytest.raises(ValidationError, match="X coordinate.*out of bounds"):
            validate_coordinates(-1, 100, 1920, 1080)
    
    def test_negative_y_coordinate(self):
        """Test that negative Y coordinate raises ValidationError."""
        with pytest.raises(ValidationError, match="Y coordinate.*out of bounds"):
            validate_coordinates(100, -1, 1920, 1080)
    
    def test_x_coordinate_exceeds_screen_width(self):
        """Test that X coordinate >= screen width raises ValidationError."""
        with pytest.raises(ValidationError, match="X coordinate.*out of bounds"):
            validate_coordinates(1920, 100, 1920, 1080)
    
    def test_y_coordinate_exceeds_screen_height(self):
        """Test that Y coordinate >= screen height raises ValidationError."""
        with pytest.raises(ValidationError, match="Y coordinate.*out of bounds"):
            validate_coordinates(100, 1080, 1920, 1080)


class TestValidateFilePath:
    """Tests for file path validation."""
    
    def test_valid_file_path(self):
        """Test that valid existing file path passes validation."""
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            # Should not raise
            validate_file_path(tmp_path, must_exist=True)
        finally:
            os.unlink(tmp_path)
    
    def test_empty_path(self):
        """Test that empty path raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_file_path("")
    
    def test_path_traversal_detected(self):
        """Test that path traversal attempts are detected."""
        with pytest.raises(ValidationError, match="Path traversal detected"):
            validate_file_path("../../../etc/passwd", must_exist=False)
    
    def test_path_traversal_with_normalization(self):
        """Test that normalized path traversal is detected."""
        with pytest.raises(ValidationError, match="Path traversal detected"):
            validate_file_path("./subdir/../../etc/passwd", must_exist=False)
    
    def test_nonexistent_file_when_must_exist(self):
        """Test that non-existent file raises ValidationError when must_exist=True."""
        with pytest.raises(ValidationError, match="File not found"):
            validate_file_path("/nonexistent/file.txt", must_exist=True)
    
    def test_nonexistent_file_when_not_must_exist(self):
        """Test that non-existent file passes when must_exist=False."""
        # Should not raise
        validate_file_path("/nonexistent/file.txt", must_exist=False, check_traversal=False)
    
    def test_path_traversal_check_disabled(self):
        """Test that path traversal check can be disabled."""
        # Should not raise even with .. in path
        validate_file_path("../file.txt", must_exist=False, check_traversal=False)


class TestValidateUrl:
    """Tests for URL validation."""
    
    def test_valid_http_url(self):
        """Test that valid HTTP URL passes validation."""
        # Should not raise
        validate_url("http://example.com")
    
    def test_valid_https_url(self):
        """Test that valid HTTPS URL passes validation."""
        # Should not raise
        validate_url("https://example.com")
    
    def test_valid_url_with_path(self):
        """Test that URL with path passes validation."""
        # Should not raise
        validate_url("https://example.com/path/to/page")
    
    def test_valid_url_with_query(self):
        """Test that URL with query parameters passes validation."""
        # Should not raise
        validate_url("https://example.com/search?q=test&page=1")
    
    def test_empty_url(self):
        """Test that empty URL raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_url("")
    
    def test_url_without_protocol(self):
        """Test that URL without protocol raises ValidationError."""
        with pytest.raises(ValidationError, match="must include protocol"):
            validate_url("example.com")
    
    def test_url_with_disallowed_protocol(self):
        """Test that URL with disallowed protocol raises ValidationError."""
        with pytest.raises(ValidationError, match="protocol.*not allowed"):
            validate_url("ftp://example.com")
    
    def test_url_without_domain(self):
        """Test that URL without domain raises ValidationError."""
        with pytest.raises(ValidationError, match="must include a domain"):
            validate_url("https://")
    
    def test_custom_allowed_protocols(self):
        """Test that custom allowed protocols work."""
        # Should not raise with custom protocols
        validate_url("ftp://example.com", allowed_protocols=('ftp', 'ftps'))
        
        # Should raise for protocol not in custom list
        with pytest.raises(ValidationError, match="protocol.*not allowed"):
            validate_url("http://example.com", allowed_protocols=('ftp', 'ftps'))


class TestValidateSelector:
    """Tests for selector validation."""
    
    def test_valid_css_id_selector(self):
        """Test that valid CSS ID selector passes validation."""
        # Should not raise
        validate_selector("#my-id")
    
    def test_valid_css_class_selector(self):
        """Test that valid CSS class selector passes validation."""
        # Should not raise
        validate_selector(".my-class")
    
    def test_valid_css_tag_selector(self):
        """Test that valid CSS tag selector passes validation."""
        # Should not raise
        validate_selector("button")
    
    def test_valid_css_attribute_selector(self):
        """Test that valid CSS attribute selector passes validation."""
        # Should not raise
        validate_selector("input[type='text']")
    
    def test_valid_xpath_selector(self):
        """Test that valid XPath selector passes validation."""
        # Should not raise
        validate_selector("//div[@id='test']")
    
    def test_valid_text_selector(self):
        """Test that valid text selector passes validation."""
        # Should not raise
        validate_selector("text=Login")
    
    def test_valid_text_selector_with_regex(self):
        """Test that valid text selector with regex passes validation."""
        # Should not raise
        validate_selector("text=/Log.*in/")
    
    def test_empty_selector(self):
        """Test that empty selector raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_selector("")
    
    def test_xpath_unmatched_brackets(self):
        """Test that XPath with unmatched brackets raises ValidationError."""
        with pytest.raises(ValidationError, match="Unmatched brackets"):
            validate_selector("//div[@id='test'")
    
    def test_xpath_unmatched_parentheses(self):
        """Test that XPath with unmatched parentheses raises ValidationError."""
        with pytest.raises(ValidationError, match="Unmatched parentheses"):
            validate_selector("//div[contains(text(), 'test']")
    
    def test_css_unmatched_brackets(self):
        """Test that CSS with unmatched brackets raises ValidationError."""
        with pytest.raises(ValidationError, match="Unmatched brackets"):
            validate_selector("input[type='text'")
    
    def test_css_unmatched_parentheses(self):
        """Test that CSS with unmatched parentheses raises ValidationError."""
        with pytest.raises(ValidationError, match="Unmatched parentheses"):
            validate_selector("div:nth-child(2")
    
    def test_css_starts_with_combinator(self):
        """Test that CSS starting with combinator raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot start with combinator"):
            validate_selector("+div")
    
    def test_text_selector_empty_content(self):
        """Test that text selector with empty content raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot be empty after"):
            validate_selector("text=")
    
    def test_text_selector_invalid_regex(self):
        """Test that text selector with invalid regex raises ValidationError."""
        with pytest.raises(ValidationError, match="Invalid regex"):
            validate_selector("text=/[invalid(/")


class TestValidateJitter:
    """Tests for jitter validation."""
    
    def test_valid_jitter_zero(self):
        """Test that jitter of 0 passes validation."""
        # Should not raise
        validate_jitter(0)
    
    def test_valid_jitter_positive(self):
        """Test that positive jitter passes validation."""
        # Should not raise
        validate_jitter(5)
        validate_jitter(100)
    
    def test_negative_jitter(self):
        """Test that negative jitter raises ValidationError."""
        with pytest.raises(ValidationError, match="jitter must be >= 0"):
            validate_jitter(-1)


class TestValidateSpeed:
    """Tests for speed validation."""
    
    def test_valid_speed_positive(self):
        """Test that positive speed passes validation."""
        # Should not raise
        validate_speed(0.5)
        validate_speed(1.0)
        validate_speed(2.0)
    
    def test_zero_speed(self):
        """Test that zero speed raises ValidationError."""
        with pytest.raises(ValidationError, match="speed must be > 0"):
            validate_speed(0)
    
    def test_negative_speed(self):
        """Test that negative speed raises ValidationError."""
        with pytest.raises(ValidationError, match="speed must be > 0"):
            validate_speed(-1.0)


class TestValidateThreshold:
    """Tests for threshold validation."""
    
    def test_valid_threshold_zero(self):
        """Test that threshold of 0.0 passes validation."""
        # Should not raise
        validate_threshold(0.0)
    
    def test_valid_threshold_one(self):
        """Test that threshold of 1.0 passes validation."""
        # Should not raise
        validate_threshold(1.0)
    
    def test_valid_threshold_middle(self):
        """Test that threshold in middle range passes validation."""
        # Should not raise
        validate_threshold(0.5)
        validate_threshold(0.8)
    
    def test_threshold_below_zero(self):
        """Test that threshold < 0 raises ValidationError."""
        with pytest.raises(ValidationError, match="threshold must be in range"):
            validate_threshold(-0.1)
    
    def test_threshold_above_one(self):
        """Test that threshold > 1 raises ValidationError."""
        with pytest.raises(ValidationError, match="threshold must be in range"):
            validate_threshold(1.5)


class TestValidateDelayRange:
    """Tests for delay range validation."""
    
    def test_valid_delay_range(self):
        """Test that valid delay range passes validation."""
        # Should not raise
        validate_delay_range(0.05, 0.2)
    
    def test_valid_delay_range_equal(self):
        """Test that equal min and max delays pass validation."""
        # Should not raise
        validate_delay_range(0.1, 0.1)
    
    def test_valid_delay_range_zero(self):
        """Test that zero delays pass validation."""
        # Should not raise
        validate_delay_range(0.0, 0.0)
    
    def test_negative_delay_min(self):
        """Test that negative delay_min raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_min must be >= 0"):
            validate_delay_range(-0.1, 0.2)
    
    def test_negative_delay_max(self):
        """Test that negative delay_max raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_max must be >= 0"):
            validate_delay_range(0.1, -0.2)
    
    def test_delay_min_greater_than_max(self):
        """Test that delay_min > delay_max raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_min.*must be <= delay_max"):
            validate_delay_range(0.5, 0.1)


class TestValidateTimeout:
    """Tests for timeout validation."""
    
    def test_valid_timeout_positive(self):
        """Test that positive timeout passes validation."""
        # Should not raise
        validate_timeout(1)
        validate_timeout(10)
        validate_timeout(60)
    
    def test_zero_timeout(self):
        """Test that zero timeout raises ValidationError."""
        with pytest.raises(ValidationError, match="timeout must be > 0"):
            validate_timeout(0)
    
    def test_negative_timeout(self):
        """Test that negative timeout raises ValidationError."""
        with pytest.raises(ValidationError, match="timeout must be > 0"):
            validate_timeout(-5)


class TestValidateRetries:
    """Tests for retries validation."""
    
    def test_valid_retries_zero(self):
        """Test that retries of 0 passes validation."""
        # Should not raise
        validate_retries(0)
    
    def test_valid_retries_positive(self):
        """Test that positive retries passes validation."""
        # Should not raise
        validate_retries(1)
        validate_retries(5)
        validate_retries(10)
    
    def test_negative_retries(self):
        """Test that negative retries raises ValidationError."""
        with pytest.raises(ValidationError, match="retries must be >= 0"):
            validate_retries(-1)


class TestValidateTextLength:
    """Tests for text length validation."""
    
    def test_valid_text_short(self):
        """Test that short text passes validation."""
        # Should not raise
        validate_text_length("Hello")
    
    def test_valid_text_at_max_length(self):
        """Test that text at max length passes validation."""
        # Should not raise
        validate_text_length("a" * 10000)
    
    def test_empty_text(self):
        """Test that empty text raises ValidationError."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_text_length("")
    
    def test_text_exceeds_max_length(self):
        """Test that text exceeding max length raises ValidationError."""
        with pytest.raises(ValidationError, match="exceeds maximum allowed length"):
            validate_text_length("a" * 10001)
    
    def test_custom_max_length(self):
        """Test that custom max length works."""
        # Should not raise
        validate_text_length("Hello", max_length=10)
        
        # Should raise
        with pytest.raises(ValidationError, match="exceeds maximum allowed length"):
            validate_text_length("Hello World", max_length=10)


class TestValidateButtonType:
    """Tests for button type validation."""
    
    def test_valid_button_left(self):
        """Test that 'left' button passes validation."""
        # Should not raise
        validate_button_type("left")
    
    def test_valid_button_right(self):
        """Test that 'right' button passes validation."""
        # Should not raise
        validate_button_type("right")
    
    def test_valid_button_middle(self):
        """Test that 'middle' button passes validation."""
        # Should not raise
        validate_button_type("middle")
    
    def test_invalid_button_type(self):
        """Test that invalid button type raises ValidationError."""
        with pytest.raises(ValidationError, match="Invalid button type"):
            validate_button_type("invalid")


class TestValidateClicks:
    """Tests for clicks validation."""
    
    def test_valid_clicks_one(self):
        """Test that 1 click passes validation."""
        # Should not raise
        validate_clicks(1)
    
    def test_valid_clicks_multiple(self):
        """Test that multiple clicks pass validation."""
        # Should not raise
        validate_clicks(2)
        validate_clicks(3)
    
    def test_zero_clicks(self):
        """Test that zero clicks raises ValidationError."""
        with pytest.raises(ValidationError, match="clicks must be >= 1"):
            validate_clicks(0)
    
    def test_negative_clicks(self):
        """Test that negative clicks raises ValidationError."""
        with pytest.raises(ValidationError, match="clicks must be >= 1"):
            validate_clicks(-1)


class TestValidateRegion:
    """Tests for region validation."""
    
    def test_valid_region(self):
        """Test that valid region passes validation."""
        # Should not raise
        validate_region((0, 0, 100, 100))
        validate_region((50, 50, 200, 150))
    
    def test_valid_region_with_screen_bounds(self):
        """Test that valid region within screen bounds passes validation."""
        # Should not raise
        validate_region((0, 0, 100, 100), screen_width=1920, screen_height=1080)
        validate_region((100, 100, 500, 400), screen_width=1920, screen_height=1080)
    
    def test_negative_x_coordinate(self):
        """Test that negative X coordinate raises ValidationError."""
        with pytest.raises(ValidationError, match="coordinates must be >= 0"):
            validate_region((-10, 0, 100, 100))
    
    def test_negative_y_coordinate(self):
        """Test that negative Y coordinate raises ValidationError."""
        with pytest.raises(ValidationError, match="coordinates must be >= 0"):
            validate_region((0, -10, 100, 100))
    
    def test_zero_width(self):
        """Test that zero width raises ValidationError."""
        with pytest.raises(ValidationError, match="dimensions must be > 0"):
            validate_region((0, 0, 0, 100))
    
    def test_zero_height(self):
        """Test that zero height raises ValidationError."""
        with pytest.raises(ValidationError, match="dimensions must be > 0"):
            validate_region((0, 0, 100, 0))
    
    def test_negative_width(self):
        """Test that negative width raises ValidationError."""
        with pytest.raises(ValidationError, match="dimensions must be > 0"):
            validate_region((0, 0, -100, 100))
    
    def test_negative_height(self):
        """Test that negative height raises ValidationError."""
        with pytest.raises(ValidationError, match="dimensions must be > 0"):
            validate_region((0, 0, 100, -100))
    
    def test_region_exceeds_screen_width(self):
        """Test that region exceeding screen width raises ValidationError."""
        with pytest.raises(ValidationError, match="extends beyond screen width"):
            validate_region((1800, 0, 200, 100), screen_width=1920, screen_height=1080)
    
    def test_region_exceeds_screen_height(self):
        """Test that region exceeding screen height raises ValidationError."""
        with pytest.raises(ValidationError, match="extends beyond screen height"):
            validate_region((0, 1000, 100, 200), screen_width=1920, screen_height=1080)
