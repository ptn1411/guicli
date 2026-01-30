"""
Script parser for guicli automation scripts.

Supports YAML and JSON formats for defining automation workflows.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import yaml

from guicli.config import Config
from guicli.exceptions import ScriptError, ValidationError
from guicli.models.actions import (
    Action,
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    DesktopHotkeyAction,
    DesktopFindClickAction,
    WebNavigateAction,
    WebClickAction,
    WebTypeAction,
    WebSelectAction,
    WaitAction,
    ScreenshotAction,
)


@dataclass
class Script:
    """Represents a parsed automation script."""
    version: str
    config: Optional[Config] = None
    steps: List[Action] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ScriptParser:
    """Parser for automation scripts in YAML or JSON format."""
    
    # Mapping of step types to Action classes
    ACTION_TYPES = {
        "desktop.click": DesktopClickAction,
        "desktop.move": DesktopMoveAction,
        "desktop.type": DesktopTypeAction,
        "desktop.hotkey": DesktopHotkeyAction,
        "desktop.find_click": DesktopFindClickAction,
        "web.navigate": WebNavigateAction,
        "web.click": WebClickAction,
        "web.type": WebTypeAction,
        "web.select": WebSelectAction,
        "wait": WaitAction,
        "screenshot": ScreenshotAction,
    }
    
    # Required fields for each action type
    REQUIRED_FIELDS = {
        "desktop.click": ["x", "y"],
        "desktop.move": ["x", "y"],
        "desktop.type": ["text"],
        "desktop.hotkey": ["keys"],
        "desktop.find_click": ["template"],
        "web.navigate": ["url"],
        "web.click": ["selector"],
        "web.type": ["selector", "text"],
        "web.select": ["selector", "value"],
        "wait": ["seconds"],
        "screenshot": ["output"],
    }
    
    def parse(self, file_path: str) -> Script:
        """
        Parse a script file (YAML or JSON).
        
        Args:
            file_path: Path to the script file.
        
        Returns:
            Parsed Script object.
        
        Raises:
            ScriptError: If file doesn't exist, has invalid syntax, or invalid content.
        """
        path = Path(file_path)
        
        # Check if file exists
        if not path.exists():
            raise ScriptError(f"Script file not found: {file_path}")
        
        # Detect format based on extension
        extension = path.suffix.lower()
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if extension in ['.yaml', '.yml']:
                data = self._parse_yaml(content, file_path)
            elif extension == '.json':
                data = self._parse_json(content, file_path)
            else:
                raise ScriptError(
                    f"Unsupported file format: {extension}. "
                    f"Supported formats: .yaml, .yml, .json"
                )
        
        except (IOError, OSError) as e:
            raise ScriptError(f"Error reading script file {file_path}: {e}")
        
        # Parse the data into Script object
        return self._parse_script_data(data, file_path)
    
    def _parse_yaml(self, content: str, file_path: str) -> Dict[str, Any]:
        """
        Parse YAML content.
        
        Args:
            content: YAML string content.
            file_path: Path to file (for error messages).
        
        Returns:
            Parsed dictionary.
        
        Raises:
            ScriptError: If YAML syntax is invalid.
        """
        try:
            data = yaml.safe_load(content)
            if data is None:
                raise ScriptError(f"Empty YAML file: {file_path}")
            return data
        except yaml.YAMLError as e:
            # Extract line number if available
            line_info = ""
            if hasattr(e, 'problem_mark'):
                mark = e.problem_mark
                line_info = f" at line {mark.line + 1}, column {mark.column + 1}"
            raise ScriptError(f"Invalid YAML syntax in {file_path}{line_info}: {e}")
    
    def _parse_json(self, content: str, file_path: str) -> Dict[str, Any]:
        """
        Parse JSON content.
        
        Args:
            content: JSON string content.
            file_path: Path to file (for error messages).
        
        Returns:
            Parsed dictionary.
        
        Raises:
            ScriptError: If JSON syntax is invalid.
        """
        try:
            data = json.loads(content)
            return data
        except json.JSONDecodeError as e:
            raise ScriptError(
                f"Invalid JSON syntax in {file_path} at line {e.lineno}, "
                f"column {e.colno}: {e.msg}"
            )
    
    def _parse_script_data(self, data: Dict[str, Any], file_path: str) -> Script:
        """
        Parse script data dictionary into Script object.
        
        Args:
            data: Parsed dictionary from YAML/JSON.
            file_path: Path to file (for error messages).
        
        Returns:
            Script object.
        
        Raises:
            ScriptError: If script structure is invalid.
        """
        # Validate top-level structure
        if not isinstance(data, dict):
            raise ScriptError(f"Script must be a dictionary/object, got {type(data).__name__}")
        
        # Extract version (optional, default to "1.0")
        version = data.get("version", "1.0")
        
        # Parse config section
        config = None
        if "config" in data:
            config = self._parse_config(data["config"], file_path)
        
        # Parse steps (required)
        if "steps" not in data:
            raise ScriptError(f"Script missing required 'steps' field in {file_path}")
        
        steps = self._parse_steps(data["steps"], file_path)
        
        # Extract metadata
        metadata = data.get("metadata", {})
        
        return Script(
            version=version,
            config=config,
            steps=steps,
            metadata=metadata
        )
    
    def _parse_config(self, config_data: Any, file_path: str) -> Config:
        """
        Parse config section into Config object.
        
        Args:
            config_data: Config dictionary from script.
            file_path: Path to file (for error messages).
        
        Returns:
            Config object.
        
        Raises:
            ScriptError: If config is invalid.
        """
        if not isinstance(config_data, dict):
            raise ScriptError(
                f"Config section must be a dictionary in {file_path}, "
                f"got {type(config_data).__name__}"
            )
        
        # Filter only valid Config fields
        valid_fields = {
            'jitter', 'speed', 'delay_min', 'delay_max',
            'timeout', 'retries', 'retry_delay',
            'browser', 'log_text', 'screenshot_on_error'
        }
        
        filtered_data = {
            k: v for k, v in config_data.items()
            if k in valid_fields
        }
        
        try:
            return Config(**filtered_data)
        except (TypeError, ValidationError) as e:
            raise ScriptError(f"Invalid config in {file_path}: {e}")
    
    def _parse_steps(self, steps_data: Any, file_path: str) -> List[Action]:
        """
        Parse steps array into list of Action objects.
        
        Args:
            steps_data: Steps array from script.
            file_path: Path to file (for error messages).
        
        Returns:
            List of Action objects.
        
        Raises:
            ScriptError: If steps are invalid.
        """
        if not isinstance(steps_data, list):
            raise ScriptError(
                f"Steps must be an array/list in {file_path}, "
                f"got {type(steps_data).__name__}"
            )
        
        if len(steps_data) == 0:
            raise ScriptError(f"Steps array is empty in {file_path}")
        
        actions = []
        for i, step_data in enumerate(steps_data, start=1):
            try:
                action = self._parse_step(step_data, i, file_path)
                actions.append(action)
            except ScriptError as e:
                # Re-raise with step number context
                raise ScriptError(f"Error in step {i}: {e}")
        
        return actions
    
    def _parse_step(self, step_data: Any, step_num: int, file_path: str) -> Action:
        """
        Parse a single step into an Action object.
        
        Args:
            step_data: Step dictionary.
            step_num: Step number (for error messages).
            file_path: Path to file (for error messages).
        
        Returns:
            Action object.
        
        Raises:
            ScriptError: If step is invalid.
        """
        if not isinstance(step_data, dict):
            raise ScriptError(
                f"Step must be a dictionary, got {type(step_data).__name__}"
            )
        
        # Check for required 'type' field
        if "type" not in step_data:
            raise ScriptError("Step missing required 'type' field")
        
        step_type = step_data["type"]
        
        # Validate step type
        if step_type not in self.ACTION_TYPES:
            valid_types = ", ".join(sorted(self.ACTION_TYPES.keys()))
            raise ScriptError(
                f"Unknown step type '{step_type}'. "
                f"Valid types: {valid_types}"
            )
        
        # Check required fields
        required_fields = self.REQUIRED_FIELDS.get(step_type, [])
        missing_fields = [f for f in required_fields if f not in step_data]
        if missing_fields:
            raise ScriptError(
                f"Step type '{step_type}' missing required fields: "
                f"{', '.join(missing_fields)}"
            )
        
        # Get the Action class
        action_class = self.ACTION_TYPES[step_type]
        
        # Extract parameters (all fields except 'type' and 'human')
        params = {k: v for k, v in step_data.items() if k not in ['type', 'human']}
        
        # Handle special case for wait with range (e.g., "1-3")
        if step_type == "wait" and isinstance(params.get("seconds"), str):
            params["seconds"] = self._parse_wait_range(params["seconds"])
        
        # Create action instance
        try:
            action = action_class(**params)
        except TypeError as e:
            raise ScriptError(f"Invalid parameters for step type '{step_type}': {e}")
        
        # Handle humanization overrides
        if "human" in step_data:
            action.humanize = step_data["human"]
        
        return action
    
    def _parse_wait_range(self, wait_str: str) -> Union[float, tuple]:
        """
        Parse wait range string like "1-3" into tuple (1.0, 3.0).
        
        Args:
            wait_str: Wait string (e.g., "1-3" or "2.5").
        
        Returns:
            Float for single value, tuple for range.
        
        Raises:
            ScriptError: If format is invalid.
        """
        if "-" in wait_str:
            try:
                parts = wait_str.split("-")
                if len(parts) != 2:
                    raise ValueError("Invalid range format")
                min_val = float(parts[0].strip())
                max_val = float(parts[1].strip())
                if min_val > max_val:
                    raise ValueError("Min value greater than max value")
                return (min_val, max_val)
            except ValueError as e:
                raise ScriptError(
                    f"Invalid wait range '{wait_str}': {e}. "
                    f"Expected format: 'min-max' (e.g., '1-3')"
                )
        else:
            try:
                return float(wait_str)
            except ValueError:
                raise ScriptError(
                    f"Invalid wait value '{wait_str}': must be a number or range (e.g., '1-3')"
                )
    
    def validate(self, script: Script) -> List[str]:
        """
        Validate a parsed script.
        
        Args:
            script: Script object to validate.
        
        Returns:
            List of validation error messages (empty if valid).
        """
        errors = []
        
        # Validate version
        if not script.version:
            errors.append("Script version is empty")
        
        # Validate steps
        if not script.steps:
            errors.append("Script has no steps")
        
        # Validate each step
        for i, step in enumerate(script.steps, start=1):
            step_errors = self._validate_step(step, i)
            errors.extend(step_errors)
        
        return errors
    
    def _validate_step(self, step: Action, step_num: int) -> List[str]:
        """
        Validate a single step.
        
        Args:
            step: Action object to validate.
            step_num: Step number (for error messages).
        
        Returns:
            List of validation error messages.
        """
        errors = []
        
        # Validate based on action type
        if isinstance(step, (DesktopClickAction, DesktopMoveAction)):
            if step.x < 0:
                errors.append(f"Step {step_num}: x coordinate must be >= 0")
            if step.y < 0:
                errors.append(f"Step {step_num}: y coordinate must be >= 0")
        
        if isinstance(step, DesktopTypeAction):
            if not step.text:
                errors.append(f"Step {step_num}: text cannot be empty")
        
        if isinstance(step, DesktopHotkeyAction):
            if not step.keys:
                errors.append(f"Step {step_num}: keys list cannot be empty")
        
        if isinstance(step, DesktopFindClickAction):
            if not step.template:
                errors.append(f"Step {step_num}: template path cannot be empty")
            if not (0.0 <= step.threshold <= 1.0):
                errors.append(f"Step {step_num}: threshold must be between 0.0 and 1.0")
        
        if isinstance(step, WebNavigateAction):
            if not step.url:
                errors.append(f"Step {step_num}: url cannot be empty")
        
        if isinstance(step, (WebClickAction, WebTypeAction, WebSelectAction)):
            if not step.selector:
                errors.append(f"Step {step_num}: selector cannot be empty")
        
        if isinstance(step, WebTypeAction):
            if not step.text:
                errors.append(f"Step {step_num}: text cannot be empty")
        
        if isinstance(step, ScreenshotAction):
            if not step.output:
                errors.append(f"Step {step_num}: output path cannot be empty")
        
        return errors
