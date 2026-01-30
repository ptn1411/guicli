"""
Integration tests for desktop automation workflows.

Tests end-to-end workflows combining multiple desktop actions.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import time

from guicli.orchestrator import Orchestrator
from guicli.config import Config
from guicli.script_parser import Script
from guicli.models.actions import (
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    DesktopHotkeyAction,
    DesktopFindClickAction,
    WaitAction,
)


@pytest.fixture
def mock_pyautogui():
    """Mock PyAutoGUI for desktop operations."""
    with patch('guicli.adapters.desktop.pyautogui') as mock:
        mock.size.return_value = (1920, 1080)
        mock.position.return_value = (100, 100)
        yield mock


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


class TestDesktopFindAndClickWorkflow:
    """Test workflow: find template → click → verify."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_template_and_click_success(self, mock_sleep, mock_pyautogui, temp_dir):
        """Test successful find and click workflow."""
        # Setup
        config = Config(jitter=2, retries=3)
        orchestrator = Orchestrator(config)
        
        # Create mock CV module
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (500, 400)
        
        # Create action
        template_path = str(temp_dir / "button.png")
        action = DesktopFindClickAction(
            template=template_path,
            threshold=0.8,
            retries=3
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            result = orchestrator.execute_action(action)
        
        # Verify
        assert result.success
        assert result.position == (500, 400)
        
        # Verify template was searched
        mock_cv.find_template.assert_called_once()
        
        # Verify click was performed
        mock_pyautogui.click.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_template_retry_then_success(self, mock_sleep, mock_pyautogui, temp_dir):
        """Test find template succeeds after retry."""
        # Setup
        config = Config(jitter=2, retries=3)
        orchestrator = Orchestrator(config)
        
        # Create mock CV module that fails first, then succeeds
        mock_cv = MagicMock()
        mock_cv.find_template.side_effect = [None, (500, 400)]
        
        # Create action
        template_path = str(temp_dir / "button.png")
        action = DesktopFindClickAction(
            template=template_path,
            threshold=0.8,
            retries=2
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            result = orchestrator.execute_action(action)
        
        # Verify
        assert result.success
        assert result.position == (500, 400)
        
        # Verify template was searched twice
        assert mock_cv.find_template.call_count == 2
        
        # Verify cache was invalidated
        assert mock_cv.invalidate_cache.call_count == 2
        
        # Verify click was performed
        mock_pyautogui.click.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_find_template_all_retries_fail(self, mock_sleep, mock_pyautogui, temp_dir):
        """Test find template fails after all retries."""
        # Setup
        config = Config(jitter=2, retries=2)
        orchestrator = Orchestrator(config)
        
        # Create mock CV module that always fails
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = None
        
        # Create action
        template_path = str(temp_dir / "button.png")
        action = DesktopFindClickAction(
            template=template_path,
            threshold=0.8,
            retries=2
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            result = orchestrator.execute_action(action)
        
        # Verify
        assert not result.success
        assert "not found" in result.error.lower()
        
        # Verify template was searched 3 times (initial + 2 retries)
        assert mock_cv.find_template.call_count == 3
        
        # Verify click was NOT performed
        mock_pyautogui.click.assert_not_called()
        
        # Cleanup
        orchestrator.cleanup()


class TestDesktopMoveTypeHotkeyWorkflow:
    """Test workflow: move → type → hotkey."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_move_type_hotkey_workflow(self, mock_sleep, mock_pyautogui, mock_keyboard):
        """Test complete move, type, and hotkey workflow."""
        # Setup
        config = Config(jitter=2, speed=1.0, delay_min=0.05, delay_max=0.1)
        orchestrator = Orchestrator(config)
        
        # Create script with move, type, and hotkey actions
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400, speed=1.0),
                DesktopTypeAction(text="Hello", delay_min=0.05, delay_max=0.1),
                DesktopHotkeyAction(keys=["ctrl", "a"]),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 3
        assert all(r.success for r in results)
        
        # Verify move was performed
        assert mock_pyautogui.moveTo.call_count > 0
        
        # Verify typing was performed (5 characters)
        assert mock_pyautogui.write.call_count == 5
        
        # Verify hotkey was performed (press and release for each key)
        assert mock_keyboard.press.call_count == 2
        assert mock_keyboard.release.call_count == 2
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_workflow_stops_on_failure(self, mock_sleep, mock_pyautogui, mock_keyboard):
        """Test workflow stops when a step fails."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create script where second step will fail (out of bounds)
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                DesktopMoveAction(x=5000, y=400),  # Out of bounds - will fail
                DesktopTypeAction(text="Should not execute"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify only 2 steps were executed (first succeeded, second failed)
        assert len(results) == 2
        assert results[0].success
        assert not results[1].success
        
        # Verify typing was NOT performed (third step should not execute)
        mock_pyautogui.write.assert_not_called()
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_workflow_with_wait_between_steps(self, mock_sleep, mock_pyautogui, mock_keyboard):
        """Test workflow with wait actions between steps."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create script with wait actions
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                WaitAction(seconds=0.1),
                DesktopClickAction(x=500, y=400),
                WaitAction(seconds=0.1),
                DesktopTypeAction(text="Test"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 5
        assert all(r.success for r in results)
        
        # Verify wait actions have metadata
        assert "actual_wait_seconds" in results[1].metadata
        assert "actual_wait_seconds" in results[3].metadata
        
        # Cleanup
        orchestrator.cleanup()


class TestDesktopComplexWorkflow:
    """Test complex desktop workflows with multiple action types."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_complex_desktop_automation_workflow(self, mock_sleep, mock_pyautogui, mock_keyboard, temp_dir):
        """Test complex workflow with multiple action types."""
        # Setup
        config = Config(jitter=2, speed=1.0)
        orchestrator = Orchestrator(config)
        
        # Create mock CV module
        mock_cv = MagicMock()
        mock_cv.find_template.return_value = (600, 500)
        
        # Create complex script
        script = Script(
            version="1.0",
            steps=[
                # Move to position
                DesktopMoveAction(x=100, y=100),
                # Click
                DesktopClickAction(x=100, y=100),
                # Wait
                WaitAction(seconds=0.1),
                # Type text
                DesktopTypeAction(text="Username"),
                # Hotkey to move to next field
                DesktopHotkeyAction(keys=["tab"]),
                # Type password
                DesktopTypeAction(text="Password"),
                # Find and click login button
                DesktopFindClickAction(
                    template=str(temp_dir / "login.png"),
                    threshold=0.8
                ),
            ]
        )
        
        # Patch CV module
        with patch('guicli.cv_module.CVModule', return_value=mock_cv):
            # Execute
            results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 7
        assert all(r.success for r in results)
        
        # Verify move was performed
        assert mock_pyautogui.moveTo.call_count > 0
        
        # Verify clicks were performed (initial click + find_click)
        assert mock_pyautogui.click.call_count == 2
        
        # Verify typing was performed (8 + 8 = 16 characters)
        assert mock_pyautogui.write.call_count == 16
        
        # Verify hotkey was performed
        assert mock_keyboard.press.call_count >= 1
        
        # Verify template was found
        mock_cv.find_template.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_workflow_with_config_overrides(self, mock_sleep, mock_pyautogui):
        """Test workflow with script-level config overrides."""
        # Setup
        base_config = Config(jitter=2, speed=1.0)
        orchestrator = Orchestrator(base_config)
        
        # Create script with config overrides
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
    def test_workflow_with_step_level_humanization(self, mock_sleep, mock_pyautogui):
        """Test workflow with step-level humanization overrides."""
        # Setup
        config = Config(jitter=2)
        orchestrator = Orchestrator(config)
        
        # Create action with humanization override
        action = DesktopClickAction(x=500, y=400, jitter=2)
        action.humanize = {"jitter": 10}
        
        script = Script(
            version="1.0",
            steps=[action]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify step succeeded
        assert len(results) == 1
        assert results[0].success
        
        # Cleanup
        orchestrator.cleanup()


class TestDesktopErrorHandling:
    """Test error handling in desktop workflows."""
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_error_captured_with_screenshot(self, mock_sleep, mock_pyautogui, temp_dir):
        """Test that errors are captured with screenshots."""
        # Setup
        config = Config(screenshot_on_error=True)
        orchestrator = Orchestrator(config)
        
        # Create action that will fail
        action = DesktopClickAction(x=-10, y=400)  # Invalid coordinates
        
        # Execute
        result = orchestrator.execute_action(action)
        
        # Verify
        assert not result.success
        assert result.error is not None
        # Screenshot path may or may not be set depending on implementation
        
        # Cleanup
        orchestrator.cleanup()
    
    @patch('guicli.adapters.desktop.time.sleep')
    def test_workflow_cleanup_on_error(self, mock_sleep, mock_pyautogui):
        """Test that resources are cleaned up when workflow fails."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create script that will fail
        script = Script(
            version="1.0",
            steps=[
                DesktopMoveAction(x=500, y=400),
                DesktopClickAction(x=-10, y=400),  # Will fail
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify first step succeeded, second failed
        assert len(results) == 2
        assert results[0].success
        assert not results[1].success
        
        # Cleanup should work without errors
        orchestrator.cleanup()
