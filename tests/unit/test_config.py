"""
Unit tests for Config Manager.
"""

import tempfile
import os
import pytest
from pathlib import Path

from guicli.config import Config, ConfigManager, get_default_config
from guicli.exceptions import ValidationError, ConfigError


class TestConfig:
    """Tests for Config dataclass."""
    
    def test_default_values(self):
        """Test that default config has expected values."""
        config = Config()
        
        assert config.jitter == 2
        assert config.speed == 1.0
        assert config.delay_min == 0.05
        assert config.delay_max == 0.2
        assert config.timeout == 10
        assert config.retries == 3
        assert config.retry_delay == 0.5
        assert config.browser == "chromium"
        assert config.log_text is True
        assert config.screenshot_on_error is True
    
    def test_custom_values(self):
        """Test creating config with custom values."""
        config = Config(
            jitter=5,
            speed=2.0,
            delay_min=0.1,
            delay_max=0.3,
            timeout=20,
            retries=5,
            retry_delay=1.0,
            browser="firefox",
            log_text=False,
            screenshot_on_error=False
        )
        
        assert config.jitter == 5
        assert config.speed == 2.0
        assert config.delay_min == 0.1
        assert config.delay_max == 0.3
        assert config.timeout == 20
        assert config.retries == 5
        assert config.retry_delay == 1.0
        assert config.browser == "firefox"
        assert config.log_text is False
        assert config.screenshot_on_error is False
    
    def test_validation_negative_jitter(self):
        """Test that negative jitter raises ValidationError."""
        with pytest.raises(ValidationError, match="jitter"):
            Config(jitter=-1)
    
    def test_validation_zero_speed(self):
        """Test that zero speed raises ValidationError."""
        with pytest.raises(ValidationError, match="speed"):
            Config(speed=0)
    
    def test_validation_negative_speed(self):
        """Test that negative speed raises ValidationError."""
        with pytest.raises(ValidationError, match="speed"):
            Config(speed=-1.0)
    
    def test_validation_negative_delay_min(self):
        """Test that negative delay_min raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_min"):
            Config(delay_min=-0.1)
    
    def test_validation_negative_delay_max(self):
        """Test that negative delay_max raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_max"):
            Config(delay_max=-0.1)
    
    def test_validation_delay_min_greater_than_max(self):
        """Test that delay_min > delay_max raises ValidationError."""
        with pytest.raises(ValidationError, match="delay_min.*delay_max"):
            Config(delay_min=0.5, delay_max=0.1)
    
    def test_validation_zero_timeout(self):
        """Test that zero timeout raises ValidationError."""
        with pytest.raises(ValidationError, match="timeout"):
            Config(timeout=0)
    
    def test_validation_negative_timeout(self):
        """Test that negative timeout raises ValidationError."""
        with pytest.raises(ValidationError, match="timeout"):
            Config(timeout=-5)
    
    def test_validation_negative_retries(self):
        """Test that negative retries raises ValidationError."""
        with pytest.raises(ValidationError, match="retries"):
            Config(retries=-1)
    
    def test_validation_zero_retries_allowed(self):
        """Test that zero retries is allowed."""
        config = Config(retries=0)
        assert config.retries == 0
    
    def test_validation_negative_retry_delay(self):
        """Test that negative retry_delay raises ValidationError."""
        with pytest.raises(ValidationError, match="retry_delay"):
            Config(retry_delay=-0.5)
    
    def test_validation_invalid_browser(self):
        """Test that invalid browser raises ValidationError."""
        with pytest.raises(ValidationError, match="browser"):
            Config(browser="invalid_browser")
    
    def test_validation_valid_browsers(self):
        """Test that all valid browsers are accepted."""
        valid_browsers = ["chromium", "firefox", "webkit", "chrome", "edge"]
        for browser in valid_browsers:
            config = Config(browser=browser)
            assert config.browser == browser


class TestConfigManager:
    """Tests for ConfigManager."""
    
    def test_load_config_nonexistent_file(self):
        """Test loading config from nonexistent file returns defaults."""
        config = ConfigManager.load_config("/nonexistent/path/config.yaml")
        
        # Should return default config
        assert config.jitter == 2
        assert config.speed == 1.0
        assert config.browser == "chromium"
    
    def test_load_config_from_yaml_file(self):
        """Test loading config from YAML file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
jitter: 5
speed: 2.0
delay_min: 0.1
delay_max: 0.3
timeout: 20
retries: 5
retry_delay: 1.0
browser: firefox
log_text: false
screenshot_on_error: false
""")
            temp_path = f.name
        
        try:
            config = ConfigManager.load_config(temp_path)
            
            assert config.jitter == 5
            assert config.speed == 2.0
            assert config.delay_min == 0.1
            assert config.delay_max == 0.3
            assert config.timeout == 20
            assert config.retries == 5
            assert config.retry_delay == 1.0
            assert config.browser == "firefox"
            assert config.log_text is False
            assert config.screenshot_on_error is False
        finally:
            os.unlink(temp_path)
    
    def test_load_config_with_defaults_section(self):
        """Test loading config with 'defaults' section."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
defaults:
  jitter: 10
  speed: 0.5
  browser: webkit
""")
            temp_path = f.name
        
        try:
            config = ConfigManager.load_config(temp_path)
            
            assert config.jitter == 10
            assert config.speed == 0.5
            assert config.browser == "webkit"
            # Other values should be defaults
            assert config.timeout == 10
            assert config.retries == 3
        finally:
            os.unlink(temp_path)
    
    def test_load_config_empty_file(self):
        """Test loading config from empty file returns defaults."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("")
            temp_path = f.name
        
        try:
            config = ConfigManager.load_config(temp_path)
            
            # Should return default config
            assert config.jitter == 2
            assert config.speed == 1.0
        finally:
            os.unlink(temp_path)
    
    def test_load_config_invalid_yaml_syntax(self):
        """Test loading config with invalid YAML syntax raises ConfigError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("jitter: [invalid yaml")
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigError, match="YAML|syntax"):
                ConfigManager.load_config(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_load_config_invalid_values(self):
        """Test loading config with invalid values raises ConfigError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("jitter: -5\n")
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigError, match="Invalid config values"):
                ConfigManager.load_config(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_load_config_ignores_unknown_fields(self):
        """Test that unknown fields in config file are ignored."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
jitter: 5
unknown_field: 123
another_unknown: "value"
speed: 2.0
""")
            temp_path = f.name
        
        try:
            config = ConfigManager.load_config(temp_path)
            
            # Known fields should be loaded
            assert config.jitter == 5
            assert config.speed == 2.0
            # Unknown fields should be ignored (no error)
        finally:
            os.unlink(temp_path)
    
    def test_merge_with_cli_args_override(self):
        """Test that CLI args override config values."""
        base_config = Config(jitter=2, speed=1.0, browser="chromium")
        
        cli_args = {
            'jitter': 10,
            'speed': 2.5,
            'timeout': 30
        }
        
        merged = ConfigManager.merge_with_cli_args(base_config, cli_args)
        
        assert merged.jitter == 10  # Overridden
        assert merged.speed == 2.5  # Overridden
        assert merged.timeout == 30  # Overridden
        assert merged.browser == "chromium"  # Not overridden
    
    def test_merge_with_cli_args_none_values_ignored(self):
        """Test that None values in CLI args don't override config."""
        base_config = Config(jitter=5, speed=2.0)
        
        cli_args = {
            'jitter': None,  # Should not override
            'speed': 3.0,    # Should override
            'browser': None  # Should not override
        }
        
        merged = ConfigManager.merge_with_cli_args(base_config, cli_args)
        
        assert merged.jitter == 5  # Not overridden (None ignored)
        assert merged.speed == 3.0  # Overridden
        assert merged.browser == "chromium"  # Not overridden (None ignored)
    
    def test_merge_with_cli_args_validation(self):
        """Test that merged config is validated."""
        base_config = Config()
        
        # Invalid CLI args should raise ValidationError
        cli_args = {'jitter': -5}
        
        with pytest.raises(ValidationError, match="jitter"):
            ConfigManager.merge_with_cli_args(base_config, cli_args)
    
    def test_merge_with_empty_cli_args(self):
        """Test merging with empty CLI args returns same config."""
        base_config = Config(jitter=5, speed=2.0)
        
        merged = ConfigManager.merge_with_cli_args(base_config, {})
        
        assert merged.jitter == 5
        assert merged.speed == 2.0
    
    def test_merge_with_unknown_cli_args(self):
        """Test that unknown CLI args are ignored."""
        base_config = Config(jitter=5)
        
        cli_args = {
            'jitter': 10,
            'unknown_arg': 123
        }
        
        merged = ConfigManager.merge_with_cli_args(base_config, cli_args)
        
        assert merged.jitter == 10
        # Unknown arg should be ignored (no error)


class TestGetDefaultConfig:
    """Tests for get_default_config function."""
    
    def test_get_default_config(self):
        """Test that get_default_config returns Config with defaults."""
        config = get_default_config()
        
        assert isinstance(config, Config)
        assert config.jitter == 2
        assert config.speed == 1.0
        assert config.browser == "chromium"
