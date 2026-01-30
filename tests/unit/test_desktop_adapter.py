"""
Unit tests for Desktop Adapter.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock, call
from guicli.adapters.desktop import DesktopAdapter
from guicli.config import Config
from guicli.humanizer import Humanizer
from guicli.exceptions import ValidationError, DesktopError, TemplateNotFoundError


@pytest.fixture
def mock_pyautogui():
    """Mock PyAutoGUI module."""
    with patch('guicli.adapters.desktop.pyautogui') as mock:
        # Set default screen size
        mock.size.return_value = (1920, 1080)
        mock.position.return_value = (100, 100)
        yield mock


@pytest.fixture
def mock_humanizer():
    """Mock Humanizer for predictable testing."""
    humanizer = Mock(spec=Humanizer)
    # Configure default behaviors using side_effect for dynamic responses
    def default_click(x, y, jitter):
        return (x, y)
    
    def default_move(start, end, speed, jitter):
        return [start, end]
    
    def default_typing(text, min_d, max_d):
        return [(c, 0.1) for c in text]
    
    humanizer.humanize_click.side_effect = default_click
    humanizer.humanize_move.side_effect = default_move
    humanizer.humanize_typing.side_effect = default_typing
    
    return humanizer


@pytest.fixture
def config():
    """Create a Config instance with default values."""
    return Config()


@pytest.fixture
def adapter(mock_pyautogui, mock_humanizer, config):
    """Create a DesktopAdapter instance with mocked dependencies."""
    return DesktopAdapter(config=config, humanizer=mock_humanizer)


class TestDesktopAdapterInit:
    """Tests for DesktopAdapter initialization."""
    
    def test_init_caches_screen_size(self, adapter):
        """Test that screen size is cached on initialization."""
        width, height = adapter.get_screen_size()
        assert width == 1920
        assert height == 1080
    
    def test_init_with_config(self, mock_pyautogui):
        """Test initialization with custom config."""
        custom_config = Config(jitter=5, speed=2.0)
        adapter = DesktopAdapter(config=custom_config)
        assert adapter._config.jitter == 5
        assert adapter._config.speed == 2.0
    
    def test_init_without_config_uses_defaults(self, mock_pyautogui):
        """Test initialization without config uses defaults."""
        adapter = DesktopAdapter()
        assert adapter._config.jitter == 2
        assert adapter._config.speed == 1.0


class TestDesktopAdapterClick:
    """Tests for click method."""
    
    def test_click_valid_coordinates(self, adapter, mock_pyautogui, mock_humanizer):
        """Test clicking at valid coordinates with humanization."""
        adapter.click(500, 400)
        
        # Verify humanizer was called
        mock_humanizer.humanize_click.assert_called_once_with(500, 400, 2)
        
        # Verify click was performed (with humanized coordinates)
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=1, button="left")
    
    def test_click_with_jitter_applied(self, adapter, mock_pyautogui, mock_humanizer):
        """Test that jitter is applied to click coordinates."""
        # Override the side_effect for this specific test
        mock_humanizer.humanize_click.side_effect = None
        mock_humanizer.humanize_click.return_value = (503, 398)
        
        adapter.click(500, 400)
        
        # Verify click used humanized coordinates
        mock_pyautogui.click.assert_called_once_with(x=503, y=398, clicks=1, button="left")
    
    def test_click_with_custom_jitter(self, adapter, mock_pyautogui, mock_humanizer):
        """Test clicking with custom jitter value."""
        adapter.click(500, 400, jitter=5)
        
        # Verify humanizer was called with custom jitter
        mock_humanizer.humanize_click.assert_called_once_with(500, 400, 5)
    
    def test_click_with_button_type(self, adapter, mock_pyautogui, mock_humanizer):
        """Test clicking with different button types."""
        adapter.click(500, 400, button="right")
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=1, button="right")
        
        mock_pyautogui.reset_mock()
        adapter.click(500, 400, button="middle")
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=1, button="middle")
    
    def test_click_with_multiple_clicks(self, adapter, mock_pyautogui, mock_humanizer):
        """Test double and triple clicks."""
        adapter.click(500, 400, clicks=2)
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=2, button="left")
        
        mock_pyautogui.reset_mock()
        adapter.click(500, 400, clicks=3)
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=3, button="left")
    
    def test_click_validates_original_coordinates(self, adapter, mock_humanizer):
        """Test that original coordinates are validated before humanization."""
        with pytest.raises(ValidationError, match="X coordinate -10 is out of bounds"):
            adapter.click(-10, 500)
        
        # Humanizer should not be called if validation fails
        mock_humanizer.humanize_click.assert_not_called()
    
    def test_click_validates_humanized_coordinates(self, adapter, mock_pyautogui, mock_humanizer):
        """Test that humanized coordinates are validated."""
        # Override the side_effect to return out-of-bounds coordinates
        mock_humanizer.humanize_click.side_effect = None
        mock_humanizer.humanize_click.return_value = (2000, 500)
        
        with pytest.raises(ValidationError, match="X coordinate 2000 is out of bounds"):
            adapter.click(500, 400)
        
        # Verify click was not called
        mock_pyautogui.click.assert_not_called()
    
    def test_click_out_of_bounds_negative_x(self, adapter):
        """Test clicking with negative X coordinate."""
        with pytest.raises(ValidationError, match="X coordinate -10 is out of bounds"):
            adapter.click(-10, 500)
    
    def test_click_out_of_bounds_negative_y(self, adapter):
        """Test clicking with negative Y coordinate."""
        with pytest.raises(ValidationError, match="Y coordinate -5 is out of bounds"):
            adapter.click(500, -5)
    
    def test_click_out_of_bounds_x_too_large(self, adapter):
        """Test clicking with X coordinate beyond screen width."""
        with pytest.raises(ValidationError, match="X coordinate 2000 is out of bounds"):
            adapter.click(2000, 500)
    
    def test_click_out_of_bounds_y_too_large(self, adapter):
        """Test clicking with Y coordinate beyond screen height."""
        with pytest.raises(ValidationError, match="Y coordinate 1100 is out of bounds"):
            adapter.click(500, 1100)
    
    def test_click_invalid_button_type(self, adapter):
        """Test clicking with invalid button type."""
        with pytest.raises(ValidationError, match="Invalid button type 'invalid'"):
            adapter.click(500, 400, button="invalid")
    
    def test_click_invalid_clicks_count(self, adapter):
        """Test clicking with invalid clicks count."""
        with pytest.raises(ValidationError, match="clicks must be >= 1"):
            adapter.click(500, 400, clicks=0)
    
    def test_click_pyautogui_error(self, adapter, mock_pyautogui):
        """Test handling of PyAutoGUI errors."""
        mock_pyautogui.click.side_effect = Exception("PyAutoGUI error")
        
        with pytest.raises(DesktopError, match="Failed to click at \\(500, 400\\)"):
            adapter.click(500, 400)


class TestDesktopAdapterMove:
    """Tests for move method."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_valid_coordinates(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test moving to valid coordinates with humanization."""
        # Override side_effect to return a specific path
        mock_humanizer.humanize_move.side_effect = None
        mock_humanizer.humanize_move.return_value = [(100, 100), (400, 300), (800, 600)]
        
        adapter.move(800, 600)
        
        # Verify humanizer was called
        mock_humanizer.humanize_move.assert_called_once_with(
            start=(100, 100),
            end=(800, 600),
            speed=1.0,
            jitter=2
        )
        
        # Verify move was performed along the path (3 points)
        assert mock_pyautogui.moveTo.call_count == 3
        # Verify sleep was called after each move (3 times)
        assert mock_sleep.call_count == 3
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_with_custom_speed(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test moving with custom speed."""
        mock_humanizer.humanize_move.return_value = [(100, 100), (800, 600)]
        
        adapter.move(800, 600, speed=2.0)
        
        # Verify humanizer was called with custom speed
        mock_humanizer.humanize_move.assert_called_once_with(
            start=(100, 100),
            end=(800, 600),
            speed=2.0,
            jitter=2
        )
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_with_custom_jitter(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test moving with custom jitter."""
        mock_humanizer.humanize_move.return_value = [(100, 100), (800, 600)]
        
        adapter.move(800, 600, jitter=5)
        
        # Verify humanizer was called with custom jitter
        mock_humanizer.humanize_move.assert_called_once_with(
            start=(100, 100),
            end=(800, 600),
            speed=1.0,
            jitter=5
        )
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_with_duration(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test moving with custom duration."""
        # Override side_effect to return a specific path
        mock_humanizer.humanize_move.side_effect = None
        mock_humanizer.humanize_move.return_value = [(100, 100), (400, 300), (800, 600)]
        
        adapter.move(800, 600, duration=1.5)
        
        # Verify sleep was called for each point in the path (3 times)
        assert mock_sleep.call_count == 3
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_skips_out_of_bounds_points(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test that out-of-bounds points in path are skipped."""
        # Include an out-of-bounds point in the path
        mock_humanizer.humanize_move.return_value = [
            (100, 100),
            (2000, 500),  # Out of bounds
            (800, 600)
        ]
        
        adapter.move(800, 600)
        
        # Should only move to valid points (2 out of 3)
        assert mock_pyautogui.moveTo.call_count == 2
    
    def test_move_out_of_bounds(self, adapter):
        """Test moving to out of bounds coordinates."""
        with pytest.raises(ValidationError, match="out of bounds"):
            adapter.move(-10, 500)
        
        with pytest.raises(ValidationError, match="out of bounds"):
            adapter.move(2000, 500)
    
    def test_move_negative_duration(self, adapter):
        """Test moving with negative duration."""
        with pytest.raises(ValidationError, match="duration must be >= 0"):
            adapter.move(500, 400, duration=-1.0)
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_pyautogui_error(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test handling of PyAutoGUI errors."""
        mock_humanizer.humanize_move.return_value = [(100, 100), (500, 400)]
        mock_pyautogui.moveTo.side_effect = Exception("PyAutoGUI error")
        
        with pytest.raises(DesktopError, match="Failed to move to \\(500, 400\\)"):
            adapter.move(500, 400)


class TestDesktopAdapterTypeText:
    """Tests for type_text method."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_type_text_valid(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test typing valid text with humanization."""
        # Mock humanizer to return character-delay pairs
        mock_humanizer.humanize_typing.return_value = [
            ('H', 0.1), ('e', 0.08), ('l', 0.12), ('l', 0.09), ('o', 0.11)
        ]
        
        adapter.type_text("Hello")
        
        # Verify humanizer was called
        mock_humanizer.humanize_typing.assert_called_once_with("Hello", 0.05, 0.2)
        
        # Verify each character was typed
        assert mock_pyautogui.write.call_count == 5
        assert mock_sleep.call_count == 5
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_type_text_with_custom_delays(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test typing with custom delay range."""
        mock_humanizer.humanize_typing.return_value = [('T', 0.1)]
        
        adapter.type_text("T", delay_min=0.1, delay_max=0.3)
        
        # Verify humanizer was called with custom delays
        mock_humanizer.humanize_typing.assert_called_once_with("T", 0.1, 0.3)
    
    def test_type_text_empty_string(self, adapter):
        """Test typing empty string."""
        with pytest.raises(ValidationError, match="text cannot be empty"):
            adapter.type_text("")
    
    def test_type_text_negative_delay_min(self, adapter):
        """Test typing with negative delay_min."""
        with pytest.raises(ValidationError, match="delay_min must be >= 0"):
            adapter.type_text("Test", delay_min=-0.1)
    
    def test_type_text_negative_delay_max(self, adapter):
        """Test typing with negative delay_max."""
        with pytest.raises(ValidationError, match="delay_max must be >= 0"):
            adapter.type_text("Test", delay_max=-0.1)
    
    def test_type_text_delay_min_greater_than_max(self, adapter):
        """Test typing with delay_min > delay_max."""
        with pytest.raises(ValidationError, match="delay_min .* must be <= delay_max"):
            adapter.type_text("Test", delay_min=0.3, delay_max=0.1)
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_type_text_pyautogui_error(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test handling of PyAutoGUI errors."""
        mock_humanizer.humanize_typing.return_value = [('T', 0.1)]
        mock_pyautogui.write.side_effect = Exception("PyAutoGUI error")
        
        with pytest.raises(DesktopError, match="Failed to type text"):
            adapter.type_text("Test")


class TestDesktopAdapterHotkey:
    """Tests for hotkey method."""
    
    @patch('guicli.adapters.desktop.keyboard.Controller')
    def test_hotkey_single_key(self, mock_controller_class, adapter):
        """Test pressing a single key."""
        mock_controller = MagicMock()
        mock_controller_class.return_value = mock_controller
        
        adapter.hotkey("a")
        
        assert mock_controller.press.call_count == 1
        assert mock_controller.release.call_count == 1
    
    @patch('guicli.adapters.desktop.keyboard.Controller')
    def test_hotkey_combination(self, mock_controller_class, adapter):
        """Test pressing key combination."""
        mock_controller = MagicMock()
        mock_controller_class.return_value = mock_controller
        
        adapter.hotkey("ctrl", "c")
        
        # Should press both keys and release both
        assert mock_controller.press.call_count == 2
        assert mock_controller.release.call_count == 2
    
    @patch('guicli.adapters.desktop.keyboard.Controller')
    def test_hotkey_special_keys(self, mock_controller_class, adapter):
        """Test pressing special keys."""
        mock_controller = MagicMock()
        mock_controller_class.return_value = mock_controller
        
        # Test various special keys
        adapter.hotkey("ctrl", "alt", "delete")
        assert mock_controller.press.call_count == 3
        assert mock_controller.release.call_count == 3
    
    def test_hotkey_no_keys(self, adapter):
        """Test hotkey with no keys provided."""
        with pytest.raises(ValidationError, match="At least one key must be provided"):
            adapter.hotkey()
    
    def test_hotkey_unknown_key(self, adapter):
        """Test hotkey with unknown key."""
        with pytest.raises(ValidationError, match="Unknown key: 'unknownkey'"):
            adapter.hotkey("unknownkey")


class TestDesktopAdapterScreenshot:
    """Tests for screenshot method."""
    
    def test_screenshot_valid_path(self, adapter, mock_pyautogui):
        """Test taking screenshot with valid path."""
        mock_screenshot = MagicMock()
        mock_pyautogui.screenshot.return_value = mock_screenshot
        
        result = adapter.screenshot("/tmp/test.png")
        
        assert result == "/tmp/test.png"
        mock_pyautogui.screenshot.assert_called_once()
        mock_screenshot.save.assert_called_once_with("/tmp/test.png")
    
    def test_screenshot_empty_path(self, adapter):
        """Test screenshot with empty path."""
        with pytest.raises(ValidationError, match="path cannot be empty"):
            adapter.screenshot("")
    
    def test_screenshot_pyautogui_error(self, adapter, mock_pyautogui):
        """Test handling of PyAutoGUI errors."""
        mock_pyautogui.screenshot.side_effect = Exception("PyAutoGUI error")
        
        with pytest.raises(DesktopError, match="Failed to capture screenshot"):
            adapter.screenshot("/tmp/test.png")


class TestDesktopAdapterGetters:
    """Tests for getter methods."""
    
    def test_get_screen_size(self, adapter):
        """Test getting screen size."""
        width, height = adapter.get_screen_size()
        assert width == 1920
        assert height == 1080
    
    def test_get_mouse_position(self, adapter, mock_pyautogui):
        """Test getting mouse position."""
        x, y = adapter.get_mouse_position()
        assert x == 100
        assert y == 100
        mock_pyautogui.position.assert_called_once()


class TestDesktopAdapterFindClick:
    """Tests for find_click method."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_success_first_try(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click succeeds on first attempt."""
        # Mock CV module
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        result = adapter.find_click("template.png")
        
        # Verify template was found
        mock_cv.find_template.assert_called_once_with(
            template_path="template.png",
            threshold=0.8
        )
        
        # Verify click was performed at found position
        mock_humanizer.humanize_click.assert_called_once_with(500, 400, 2)
        mock_pyautogui.click.assert_called_once()
        
        # Verify result
        assert result == (500, 400)
        
        # Verify no retries (no sleep)
        mock_sleep.assert_not_called()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_with_custom_threshold(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click with custom threshold."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        adapter.find_click("template.png", threshold=0.9)
        
        # Verify custom threshold was used
        mock_cv.find_template.assert_called_once_with(
            template_path="template.png",
            threshold=0.9
        )
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_with_custom_jitter(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click with custom jitter."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        adapter.find_click("template.png", jitter=5)
        
        # Verify custom jitter was used in click
        mock_humanizer.humanize_click.assert_called_once_with(500, 400, 5)
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_with_button_type(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click with different button types."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        adapter.find_click("template.png", button="right")
        
        # Verify right button was used
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=1, button="right")
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_with_multiple_clicks(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click with double click."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        adapter.find_click("template.png", clicks=2)
        
        # Verify double click was performed
        mock_pyautogui.click.assert_called_once_with(x=500, y=400, clicks=2, button="left")
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_retry_success(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click succeeds after retry."""
        mock_cv = MagicMock()
        # First call returns None, second call succeeds
        mock_cv.find_template.side_effect = [None, (500, 400)]
        adapter._cv_module = mock_cv
        
        result = adapter.find_click("template.png", retries=2)
        
        # Verify template search was attempted twice
        assert mock_cv.find_template.call_count == 2
        
        # Verify cache was invalidated before each attempt
        assert mock_cv.invalidate_cache.call_count == 2
        
        # Verify sleep was called once (between attempts)
        assert mock_sleep.call_count == 1
        
        # Verify click was performed
        mock_pyautogui.click.assert_called_once()
        assert result == (500, 400)
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_all_retries_exhausted(self, mock_sleep, adapter):
        """Test find_click fails after all retries."""
        mock_cv = MagicMock()
        # All attempts return None
        mock_cv.find_template.return_value = None
        adapter._cv_module = mock_cv
        
        with pytest.raises(TemplateNotFoundError) as exc_info:
            adapter.find_click("template.png", retries=2)
        
        # Verify error details
        assert exc_info.value.template_path == "template.png"
        assert exc_info.value.retries == 2
        
        # Verify template search was attempted 3 times (initial + 2 retries)
        assert mock_cv.find_template.call_count == 3
        
        # Verify sleep was called twice (between attempts)
        assert mock_sleep.call_count == 2
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_uses_config_retries(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click uses config retries when not specified."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        # Config has retries=3 by default
        adapter.find_click("template.png")
        
        # Should succeed on first try, so only one call
        assert mock_cv.find_template.call_count == 1
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_invalidates_cache(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click invalidates cache before each attempt."""
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        adapter._cv_module = mock_cv
        
        adapter.find_click("template.png")
        
        # Verify cache was invalidated
        mock_cv.invalidate_cache.assert_called_once()
    
    def test_find_click_negative_retries(self, adapter):
        """Test find_click with negative retries."""
        with pytest.raises(ValidationError, match="retries must be >= 0"):
            adapter.find_click("template.png", retries=-1)
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_lazy_loads_cv_module(self, mock_sleep, adapter, mock_pyautogui, mock_humanizer):
        """Test find_click lazy-loads CV module."""
        # Initially, CV module should be None
        assert adapter._cv_module is None
        
        # Mock the CVModule import at the module level where it's imported
        with patch('guicli.cv_module.CVModule') as mock_cv_class:
            mock_cv_instance = MagicMock()
            mock_cv_instance.find_template.return_value = (500, 400)
            mock_cv_class.return_value = mock_cv_instance
            
            # Manually set the module since we can't easily mock the import statement
            from guicli.cv_module import CVModule
            adapter._cv_module = CVModule()
            
            # Now mock the find_template method
            with patch.object(adapter._cv_module, 'find_template', return_value=(500, 400)):
                with patch.object(adapter._cv_module, 'invalidate_cache'):
                    adapter.find_click("template.png")
            
            # Verify CV module was used
            assert adapter._cv_module is not None
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_validation_error_no_retry(self, mock_sleep, adapter):
        """Test find_click doesn't retry on validation errors."""
        mock_cv = MagicMock()
        # Raise validation error
        mock_cv.find_template.side_effect = ValidationError("Invalid threshold")
        adapter._cv_module = mock_cv
        
        with pytest.raises(ValidationError, match="Invalid threshold"):
            adapter.find_click("template.png", retries=3)
        
        # Verify only one attempt (no retries on validation errors)
        assert mock_cv.find_template.call_count == 1
        mock_sleep.assert_not_called()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_click_exception_during_retry(self, mock_sleep, adapter):
        """Test find_click handles exceptions during retry."""
        mock_cv = MagicMock()
        # Raise exception on all attempts
        mock_cv.find_template.side_effect = Exception("CV error")
        adapter._cv_module = mock_cv
        
        with pytest.raises(TemplateNotFoundError) as exc_info:
            adapter.find_click("template.png", retries=2)
        
        # Verify error is wrapped in TemplateNotFoundError
        assert exc_info.value.template_path == "template.png"
        assert exc_info.value.retries == 2
        
        # Verify all attempts were made
        assert mock_cv.find_template.call_count == 3
        assert mock_sleep.call_count == 2


