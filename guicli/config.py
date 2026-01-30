"""
Configuration management for guicli.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional
import yaml

from guicli.exceptions import ConfigError, ValidationError


@dataclass
class Config:
    """Configuration for guicli operations."""
    
    # Humanization parameters
    jitter: int = 2
    speed: float = 1.0
    delay_min: float = 0.05
    delay_max: float = 0.2
    
    # Retry and timeout parameters
    timeout: int = 10
    retries: int = 3
    retry_delay: float = 0.5
    
    # Web automation parameters
    browser: str = "chromium"
    
    # Logging parameters
    log_text: bool = True
    screenshot_on_error: bool = True
    
    # Dry-run parameters
    dry_run: bool = False
    highlight: bool = False
    
    def __post_init__(self):
        """Validate config values after initialization."""
        self._validate()
    
    def _validate(self) -> None:
        """
        Validate all config values.
        
        Raises:
            ValidationError: If any config value is invalid.
        """
        errors = []
        
        # Validate jitter
        if self.jitter < 0:
            errors.append(f"jitter must be >= 0, got {self.jitter}")
        
        # Validate speed
        if self.speed <= 0:
            errors.append(f"speed must be > 0, got {self.speed}")
        
        # Validate delay_min
        if self.delay_min < 0:
            errors.append(f"delay_min must be >= 0, got {self.delay_min}")
        
        # Validate delay_max
        if self.delay_max < 0:
            errors.append(f"delay_max must be >= 0, got {self.delay_max}")
        
        # Validate delay_min <= delay_max
        if self.delay_min > self.delay_max:
            errors.append(
                f"delay_min ({self.delay_min}) must be <= delay_max ({self.delay_max})"
            )
        
        # Validate timeout
        if self.timeout <= 0:
            errors.append(f"timeout must be > 0, got {self.timeout}")
        
        # Validate retries
        if self.retries < 0:
            errors.append(f"retries must be >= 0, got {self.retries}")
        
        # Validate retry_delay
        if self.retry_delay < 0:
            errors.append(f"retry_delay must be >= 0, got {self.retry_delay}")
        
        # Validate browser
        valid_browsers = ["chromium", "firefox", "webkit", "chrome", "edge"]
        if self.browser not in valid_browsers:
            errors.append(
                f"browser must be one of {valid_browsers}, got '{self.browser}'"
            )
        
        if errors:
            raise ValidationError("Invalid config values:\n  " + "\n  ".join(errors))


class ConfigManager:
    """Manager for loading and merging configuration."""
    
    DEFAULT_CONFIG_PATH = "~/.guicli/config.yaml"
    
    @staticmethod
    def load_config(path: Optional[str] = None) -> Config:
        """
        Load configuration from file.
        
        Args:
            path: Path to config file. If None, uses DEFAULT_CONFIG_PATH.
                  If file doesn't exist, returns Config with defaults.
        
        Returns:
            Config object with values from file or defaults.
        
        Raises:
            ConfigError: If config file has invalid syntax or values.
        """
        if path is None:
            path = ConfigManager.DEFAULT_CONFIG_PATH
        
        config_path = Path(path).expanduser()
        
        # If config file doesn't exist, return defaults
        if not config_path.exists():
            return Config()
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # Handle empty file
            if config_data is None:
                return Config()
            
            # Extract defaults section if present
            if isinstance(config_data, dict) and 'defaults' in config_data:
                config_data = config_data['defaults']
            
            # Filter only valid Config fields
            valid_fields = {
                'jitter', 'speed', 'delay_min', 'delay_max',
                'timeout', 'retries', 'retry_delay',
                'browser', 'log_text', 'screenshot_on_error',
                'dry_run', 'highlight'
            }
            
            filtered_data = {
                k: v for k, v in config_data.items()
                if k in valid_fields
            }
            
            # Create Config with loaded values
            try:
                return Config(**filtered_data)
            except (TypeError, ValidationError) as e:
                raise ConfigError(f"Invalid config values in {path}: {e}")
        
        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML syntax in {path}: {e}")
        except Exception as e:
            raise ConfigError(f"Error loading config from {path}: {e}")
    
    @staticmethod
    def merge_with_cli_args(config: Config, cli_args: Dict[str, Any]) -> Config:
        """
        Merge config with CLI arguments.
        
        CLI arguments take precedence over config file values.
        
        Args:
            config: Base config object (from file or defaults).
            cli_args: Dictionary of CLI arguments. Keys should match Config field names.
                      Values of None are ignored (not overriding).
        
        Returns:
            New Config object with merged values.
        
        Raises:
            ValidationError: If merged config has invalid values.
        """
        # Start with config values as dict
        merged = {
            'jitter': config.jitter,
            'speed': config.speed,
            'delay_min': config.delay_min,
            'delay_max': config.delay_max,
            'timeout': config.timeout,
            'retries': config.retries,
            'retry_delay': config.retry_delay,
            'browser': config.browser,
            'log_text': config.log_text,
            'screenshot_on_error': config.screenshot_on_error,
            'dry_run': config.dry_run,
            'highlight': config.highlight,
        }
        
        # Override with CLI args (only if not None)
        for key, value in cli_args.items():
            if key in merged and value is not None:
                merged[key] = value
        
        # Create and return new Config
        return Config(**merged)


def get_default_config() -> Config:
    """
    Get default configuration.
    
    Returns:
        Config object with hardcoded default values.
    """
    return Config()
