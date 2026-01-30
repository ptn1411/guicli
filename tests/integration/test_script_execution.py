"""
Integration tests for script execution.

Tests full script execution with mixed desktop/web actions,
error handling, and recovery.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import yaml

from guicli.orchestrator import Orchestrator
from guicli.config import Config
from guicli.script_parser import ScriptParser, Script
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


@pytest.fixture
def mock_pyautogui():
    """Mock PyAutoGUI for desktop operations."""
    with patch('guicli.adapters.desktop.pyautogui') as mock:
        mock.size.return_value = (1920, 1080)
        mock.position.return_value = (100, 100)
        yield mock


@pytest.fixture
def mock_playwright():
    """Mock Playwright for web operations."""
    with patch('guicli.adapters.web.sync_playwright') as mock_sync:
        # Create mock hierarchy
        mock_playwright_instance = MagicMock()
        mock_browser = MagicMock()
        mock_context = MagicMock()
        mock_page = MagicMock()
        
        # Setup the chain
        mock_sync.return_value.start.return_value = mock_playwright_instance
        mock_playwright_instance.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page
        
        yield {
            'sync': mock_sync,
            'playwright': mock_playwright_instance,
            'browser': mock_browser,
            'context': mock_context,
            'page': mock_page
        }


@pytest.fixture
def mock_keyboard():
    """Mock pynput keyboard for hotkey operations."""
    with patch('guicli.adapters.desktop.keyboard.Controller') as mock_controller_class:
        mock_controller = MagicMock()
        mock_controller_class.return_value = mock_controller
        yield mock_controller


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestMixedDesktopWebScript:
    """Test scripts with mixed desktop and web actions."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_mixed_desktop_web_workflow(self, mock_sleep, mock_pyautogui, mock_playwright, mock_keyboard):
        """Test script with both desktop and web actions."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create mixed workflow script
        script = Script(
            version="1.0",
            steps=[
                # Desktop actions
                DesktopMoveAction(x=500, y=400),
                DesktopClickAction(x=500, y=400),
                DesktopTypeAction(text="Test"),
                WaitAction(seconds=0.1),
                # Web actions
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
                WebTypeAction(selector="#input", text="Hello"),
                WaitAction(seconds=0.1),
                # Back to desktop
                DesktopHotkeyAction(keys=["alt", "tab"]),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 9
        assert all(r.success for r in results)
        
        # Verify desktop actions were performed
        assert mock_pyautogui.moveTo.call_count > 0
        assert mock_pyautogui.click.call_count >= 1
        assert mock_pyautogui.write.call_count == 4  # "Test"
        
        # Verify web actions were performed
        mock_playwright['page'].goto.assert_called_once()
        mock_playwright['page'].click.assert_called_once()
        mock_playwright['page'].fill.assert_called_once()
        mock_playwright['page'].type.assert_called_once()
        
        # Verify hotkey was performed
        assert mock_keyboard.press.call_count >= 2
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_mixed_workflow_with_screenshots(self, mock_sleep, mock_pyautogui, mock_playwright, temp_dir):
        """Test mixed workflow with screenshots from both desktop and web."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        desktop_screenshot = str(temp_dir / "desktop.png")
        web_screenshot = str(temp_dir / "web.png")
        
        # Create workflow with screenshots
        script = Script(
            version="1.0",
            steps=[
                # Desktop screenshot
                DesktopClickAction(x=500, y=400),
                ScreenshotAction(output=desktop_screenshot),
                # Web screenshot
                WebNavigateAction(url="https://example.com"),
                ScreenshotAction(output=web_screenshot, full_page=True),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 4
        assert all(r.success for r in results)
        
        # Verify desktop screenshot was taken
        mock_pyautogui.screenshot.assert_called_once()
        
        # Verify web screenshot was taken
        mock_playwright['page'].screenshot.assert_called_once_with(
            path=web_screenshot,
            full_page=True
        )
        
        # Cleanup
        orchestrator.cleanup()


class TestScriptParsing:
    """Test script parsing and execution."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_parse_and_execute_yaml_script(self, mock_sleep, mock_pyautogui, mock_playwright, temp_dir):
        """Test parsing and executing a YAML script file."""
        # Create YAML script file
        script_content = """
version: "1.0"
config:
  jitter: 3
  speed: 1.5
steps:
  - type: desktop.move
    x: 500
    y: 400
  - type: desktop.click
    x: 500
    y: 400
  - type: wait
    seconds: 0.1
  - type: web.navigate
    url: "https://example.com"
  - type: web.click
    selector: "#button"
"""
        
        script_path = temp_dir / "test_script.yaml"
        script_path.write_text(script_content)
        
        # Parse script
        parser = ScriptParser()
        script = parser.parse(str(script_path))
        
        # Verify script was parsed correctly
        assert script.version == "1.0"
        assert script.config is not None
        assert script.config.jitter == 3
        assert script.config.speed == 1.5
        assert len(script.steps) == 5
        
        # Execute script
        config = Config()
        orchestrator = Orchestrator(config)
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 5
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_parse_and_execute_json_script(self, mock_sleep, mock_pyautogui, mock_playwright, temp_dir):
        """Test parsing and executing a JSON script file."""
        import json
        
        # Create JSON script file
        script_content = {
            "version": "1.0",
            "steps": [
                {"type": "desktop.move", "x": 500, "y": 400},
                {"type": "desktop.click", "x": 500, "y": 400},
                {"type": "wait", "seconds": 0.1},
            ]
        }
        
        script_path = temp_dir / "test_script.json"
        script_path.write_text(json.dumps(script_content))
        
        # Parse script
        parser = ScriptParser()
        script = parser.parse(str(script_path))
        
        # Verify script was parsed correctly
        assert script.version == "1.0"
        assert len(script.steps) == 3
        
        # Execute script
        config = Config()
        orchestrator = Orchestrator(config)
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 3
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_parse_script_with_wait_range(self, temp_dir):
        """Test parsing script with wait range (e.g., '1-3')."""
        # Create YAML script with wait range
        script_content = """
version: "1.0"
steps:
  - type: wait
    seconds: "1-2"
"""
        
        script_path = temp_dir / "test_script.yaml"
        script_path.write_text(script_content)
        
        # Parse script
        parser = ScriptParser()
        script = parser.parse(str(script_path))
        
        # Verify wait range was parsed correctly
        assert len(script.steps) == 1
        wait_action = script.steps[0]
        assert isinstance(wait_action.seconds, tuple)
        assert wait_action.seconds == (1.0, 2.0)
    
    def test_parse_script_with_humanization_overrides(self, temp_dir):
        """Test parsing script with step-level humanization overrides."""
        # Create YAML script with humanization overrides
        script_content = """
version: "1.0"
steps:
  - type: desktop.click
    x: 500
    y: 400
    human:
      jitter: 10
  - type: desktop.type
    text: "Test"
    human:
      delay_min: 0.1
      delay_max: 0.3
"""
        
        script_path = temp_dir / "test_script.yaml"
        script_path.write_text(script_content)
        
        # Parse script
        parser = ScriptParser()
        script = parser.parse(str(script_path))
        
        # Verify humanization overrides were parsed
        assert len(script.steps) == 2
        assert script.steps[0].humanize == {"jitter": 10}
        assert script.steps[1].humanize == {"delay_min": 0.1, "delay_max": 0.3}


class TestScriptErrorHandling:
    """Test error handling during script execution."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_script_stops_on_desktop_error(self, mock_sleep, mock_pyautogui):
        """Test that script stops when a desktop action fails."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create script where second step will fail
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                DesktopClickAction(x=-10, y=400),  # Invalid - will fail
                DesktopTypeAction(text="Should not execute"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify only 2 steps were executed
        assert len(results) == 2
        assert results[0].success
        assert not results[1].success
        
        # Verify typing was NOT performed
        mock_pyautogui.write.assert_not_called()
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_script_stops_on_web_error(self, mock_playwright):
        """Test that script stops when a web action fails."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Mock navigation failure
        mock_playwright['page'].goto.side_effect = PlaywrightTimeoutError("Timeout")
        
        # Create script where first web action will fail
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
                WebTypeAction(selector="#input", text="Should not execute"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify only first step was executed and failed
        assert len(results) == 1
        assert not results[0].success
        
        # Verify click and type were NOT performed
        mock_playwright['page'].click.assert_not_called()
        mock_playwright['page'].fill.assert_not_called()
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_script_error_recovery_with_retry(self, mock_sleep, mock_pyautogui, temp_dir):
        """Test error recovery with retry logic."""
        # Setup
        config = Config(retries=2)
        orchestrator = Orchestrator(config)
        
        # Create mock CV module that fails first, then succeeds
        mock_cv = MagicMock()
        mock_cv.find_template.side_effect = [None, (500, 400)]
        
        # Create script with find_click that will retry
        template_path = str(temp_dir / "button.png")
        script = Script(
            version="1.0",
            steps=[
                DesktopFindClickAction(
                    template=template_path,
                    threshold=0.8,
                    retries=2
                ),
            ]
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            results = orchestrator.execute_script(script)
        
        # Verify step succeeded after retry
        assert len(results) == 1
        assert results[0].success
        
        # Verify template was searched twice
        assert mock_cv.find_template.call_count == 2
        
        # Cleanup
        orchestrator.cleanup()


class TestScriptConfigOverrides:
    """Test script-level and step-level config overrides."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_script_config_overrides_global_config(self, mock_sleep, mock_pyautogui):
        """Test that script config overrides global config."""
        # Setup with base config
        base_config = Config(jitter=2, speed=1.0)
        orchestrator = Orchestrator(base_config)
        
        # Create script with different config
        script_config = Config(jitter=5, speed=2.0)
        script = Script(
            version="1.0",
            config=script_config,
            steps=[
                DesktopMoveAction(x=500, y=400),
                DesktopClickAction(x=500, y=400),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 2
        assert all(r.success for r in results)
        
        # Verify orchestrator config is restored after script
        assert orchestrator._config.jitter == 2
        assert orchestrator._config.speed == 1.0
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_step_humanization_overrides_script_config(self, mock_sleep, mock_pyautogui):
        """Test that step-level humanization overrides script config."""
        # Setup
        config = Config(jitter=2)
        orchestrator = Orchestrator(config)
        
        # Create action with humanization override
        action = DesktopClickAction(x=500, y=400, jitter=2)
        action.humanize = {"jitter": 10}
        
        script = Script(
            version="1.0",
            config=Config(jitter=5),
            steps=[action]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify step succeeded
        assert len(results) == 1
        assert results[0].success
        
        # Cleanup
        orchestrator.cleanup()


class TestScriptMemoryManagement:
    """Test memory management during script execution."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_memory_cleanup_after_script(self, mock_sleep, mock_pyautogui):
        """Test that memory is cleaned up after script execution."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Add something to cache
        orchestrator._memory_manager.cache_screenshot("test", "data")
        assert orchestrator._memory_manager.get_cache_size() == 1
        
        # Create and execute script
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                WaitAction(seconds=0.01),
            ]
        )
        
        results = orchestrator.execute_script(script)
        
        # Verify steps succeeded
        assert all(r.success for r in results)
        
        # Verify cache was cleared after script
        assert orchestrator._memory_manager.get_cache_size() == 0
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_memory_baseline_set_at_script_start(self, mock_sleep, mock_pyautogui):
        """Test that memory baseline is set at script start."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create simple script
        script = Script(
            version="1.0",
            steps=[
                WaitAction(seconds=0.01),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify baseline was set
        assert orchestrator._memory_manager._baseline_snapshot is not None
        
        # Cleanup
        orchestrator.cleanup()


class TestScriptValidation:
    """Test script validation."""
    
    def test_validate_valid_script(self):
        """Test validation of a valid script."""
        # Create valid script
        script = Script(
            version="1.0",
            steps=[
                DesktopClickAction(x=500, y=400),
                WebNavigateAction(url="https://example.com"),
            ]
        )
        
        # Validate
        parser = ScriptParser()
        errors = parser.validate(script)
        
        # Verify no errors
        assert len(errors) == 0
    
    def test_validate_script_with_errors(self):
        """Test validation of a script with errors."""
        # Create script with errors
        script = Script(
            version="",  # Empty version
            steps=[
                DesktopClickAction(x=-10, y=400),  # Negative coordinate
                DesktopTypeAction(text=""),  # Empty text
            ]
        )
        
        # Validate
        parser = ScriptParser()
        errors = parser.validate(script)
        
        # Verify errors were found
        assert len(errors) > 0
        assert any("version" in err.lower() for err in errors)
        assert any("coordinate" in err.lower() for err in errors)
        assert any("text" in err.lower() for err in errors)
    
    def test_validate_empty_script(self):
        """Test validation of an empty script."""
        # Create empty script
        script = Script(
            version="1.0",
            steps=[]
        )
        
        # Validate
        parser = ScriptParser()
        errors = parser.validate(script)
        
        # Verify error about no steps
        assert len(errors) > 0
        assert any("no steps" in err.lower() for err in errors)


class TestComplexScriptExecution:
    """Test complex script execution scenarios."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_long_script_execution(self, mock_sleep, mock_pyautogui, mock_playwright, mock_keyboard):
        """Test execution of a long script with many steps."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create long script with 20 steps
        steps = []
        for i in range(10):
            steps.append(DesktopMoveAction(x=100 + i*10, y=100 + i*10))
            steps.append(DesktopClickAction(x=100 + i*10, y=100 + i*10))
        
        script = Script(version="1.0", steps=steps)
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 20
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_script_with_all_action_types(self, mock_sleep, mock_pyautogui, mock_playwright, mock_keyboard, temp_dir):
        """Test script with all supported action types."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create mock CV module
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        
        # Create comprehensive script
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                DesktopClickAction(x=500, y=400),
                DesktopTypeAction(text="Test"),
                DesktopHotkeyAction(keys=["ctrl", "a"]),
                DesktopFindClickAction(
                    template=str(temp_dir / "button.png"),
                    threshold=0.8
                ),
                WaitAction(seconds=0.1),
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
                WebTypeAction(selector="#input", text="Hello"),
                WebSelectAction(selector="#dropdown", value="option1"),
                ScreenshotAction(output=str(temp_dir / "screenshot.png")),
            ]
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 11
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()
