"""Unit tests for script parser."""

import json
import os
import tempfile
from pathlib import Path

import pytest
import yaml

from guicli.config import Config
from guicli.exceptions import ScriptError
from guicli.models.actions import (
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
from guicli.script_parser import ScriptParser, Script


class TestScriptParser:
    """Test cases for ScriptParser."""
    
    def test_parse_yaml_basic(self):
        """Test parsing a basic YAML script."""
        yaml_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 100
    y: 200
  - type: wait
    seconds: 1.5
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert script.version == "1.0"
            assert len(script.steps) == 2
            assert isinstance(script.steps[0], DesktopClickAction)
            assert script.steps[0].x == 100
            assert script.steps[0].y == 200
            assert isinstance(script.steps[1], WaitAction)
            assert script.steps[1].seconds == 1.5
        finally:
            os.unlink(temp_path)
    
    def test_parse_json_basic(self):
        """Test parsing a basic JSON script."""
        json_content = {
            "version": "1.0",
            "steps": [
                {"type": "desktop.move", "x": 500, "y": 300},
                {"type": "desktop.type", "text": "Hello World"}
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(json_content, f)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert script.version == "1.0"
            assert len(script.steps) == 2
            assert isinstance(script.steps[0], DesktopMoveAction)
            assert script.steps[0].x == 500
            assert isinstance(script.steps[1], DesktopTypeAction)
            assert script.steps[1].text == "Hello World"
        finally:
            os.unlink(temp_path)
    
    def test_parse_with_config(self):
        """Test parsing script with config section."""
        yaml_content = """
version: "1.0"
config:
  jitter: 5
  speed: 1.5
  timeout: 20
steps:
  - type: desktop.click
    x: 100
    y: 200
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert script.config is not None
            assert script.config.jitter == 5
            assert script.config.speed == 1.5
            assert script.config.timeout == 20
        finally:
            os.unlink(temp_path)
    
    def test_parse_all_step_types(self):
        """Test parsing all supported step types."""
        yaml_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 100
    y: 200
  - type: desktop.move
    x: 300
    y: 400
  - type: desktop.type
    text: "test"
  - type: desktop.hotkey
    keys: ["ctrl", "c"]
  - type: desktop.find_click
    template: "button.png"
  - type: web.navigate
    url: "https://example.com"
  - type: web.click
    selector: "#button"
  - type: web.type
    selector: "#input"
    text: "test"
  - type: web.select
    selector: "#dropdown"
    value: "option1"
  - type: wait
    seconds: 2
  - type: screenshot
    output: "screen.png"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert len(script.steps) == 11
            assert isinstance(script.steps[0], DesktopClickAction)
            assert isinstance(script.steps[1], DesktopMoveAction)
            assert isinstance(script.steps[2], DesktopTypeAction)
            assert isinstance(script.steps[3], DesktopHotkeyAction)
            assert isinstance(script.steps[4], DesktopFindClickAction)
            assert isinstance(script.steps[5], WebNavigateAction)
            assert isinstance(script.steps[6], WebClickAction)
            assert isinstance(script.steps[7], WebTypeAction)
            assert isinstance(script.steps[8], WebSelectAction)
            assert isinstance(script.steps[9], WaitAction)
            assert isinstance(script.steps[10], ScreenshotAction)
        finally:
            os.unlink(temp_path)
    
    def test_parse_wait_range(self):
        """Test parsing wait with range."""
        yaml_content = """
version: "1.0"
steps:
  - type: wait
    seconds: "1-3"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert isinstance(script.steps[0].seconds, tuple)
            assert script.steps[0].seconds == (1.0, 3.0)
        finally:
            os.unlink(temp_path)
    
    def test_parse_with_humanization_override(self):
        """Test parsing step with humanization override."""
        yaml_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 100
    y: 200
    human:
      jitter: 10
      speed: 2.0
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            script = parser.parse(temp_path)
            
            assert script.steps[0].humanize is not None
            assert script.steps[0].humanize['jitter'] == 10
            assert script.steps[0].humanize['speed'] == 2.0
        finally:
            os.unlink(temp_path)
    
    def test_error_file_not_found(self):
        """Test error when file doesn't exist."""
        parser = ScriptParser()
        with pytest.raises(ScriptError, match="Script file not found"):
            parser.parse("nonexistent.yaml")
    
    def test_error_unsupported_format(self):
        """Test error for unsupported file format."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("test")
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="Unsupported file format"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_error_invalid_yaml_syntax(self):
        """Test error for invalid YAML syntax."""
        yaml_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 100
    y: [invalid
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="Invalid YAML syntax"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_error_invalid_json_syntax(self):
        """Test error for invalid JSON syntax."""
        json_content = '{"version": "1.0", "steps": [invalid]}'
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(json_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="Invalid JSON syntax.*line"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_error_missing_steps(self):
        """Test error when steps field is missing."""
        yaml_content = """
version: "1.0"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="missing required 'steps' field"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_error_unknown_step_type(self):
        """Test error for unknown step type."""
        yaml_content = """
version: "1.0"
steps:
  - type: unknown.action
    param: value
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="Unknown step type.*Valid types"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_error_missing_required_field(self):
        """Test error when required field is missing."""
        yaml_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 100
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name
        
        try:
            parser = ScriptParser()
            with pytest.raises(ScriptError, match="missing required fields.*y"):
                parser.parse(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_validate_script(self):
        """Test script validation."""
        script = Script(
            version="1.0",
            steps=[
                DesktopClickAction(x=100, y=200),
                DesktopTypeAction(text="test")
            ]
        )
        
        parser = ScriptParser()
        errors = parser.validate(script)
        
        assert len(errors) == 0
    
    def test_validate_invalid_coordinates(self):
        """Test validation catches invalid coordinates."""
        script = Script(
            version="1.0",
            steps=[
                DesktopClickAction(x=-10, y=200)
            ]
        )
        
        parser = ScriptParser()
        errors = parser.validate(script)
        
        assert len(errors) > 0
        assert any("x coordinate must be >= 0" in err for err in errors)
