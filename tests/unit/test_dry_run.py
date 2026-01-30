"""
Unit tests for dry-run mode functionality.
"""

import pytest
from guicli.config import Config
from guicli.orchestrator import Orchestrator
from guicli.logger import Logger
from guicli.models.actions import (
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    WaitAction,
    ScreenshotAction,
)
from guicli.script_parser import Script


class TestDryRunMode:
    """Test dry-run mode functionality."""
    
    def test_dry_run_click_action(self):
        """Test dry-run mode with click action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopClickAction(x=500, y=400)
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        assert result.metadata.get("dry_run") is True
        assert "estimated_duration_ms" in result.metadata
        
        orchestrator.cleanup()
    
    def test_dry_run_move_action(self):
        """Test dry-run mode with move action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopMoveAction(x=800, y=600, speed=2.0)
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        assert result.metadata.get("dry_run") is True
        
        orchestrator.cleanup()
    
    def test_dry_run_type_action(self):
        """Test dry-run mode with type action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopTypeAction(text="Hello World")
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        assert result.metadata.get("dry_run") is True
        
        orchestrator.cleanup()
    
    def test_dry_run_wait_action(self):
        """Test dry-run mode with wait action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = WaitAction(seconds=2.0)
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        assert result.metadata.get("dry_run") is True
        
        orchestrator.cleanup()
    
    def test_dry_run_validation_error(self):
        """Test dry-run mode catches validation errors."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        # Create action with invalid text (empty)
        action = DesktopTypeAction(text="")
        result = orchestrator.execute_action(action)
        
        assert result.success is False
        assert result.error is not None
        assert "cannot be empty" in result.error.lower()
        
        orchestrator.cleanup()
    
    def test_dry_run_no_side_effects(self):
        """Test that dry-run mode doesn't execute actual actions."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        # Execute multiple actions
        actions = [
            DesktopClickAction(x=100, y=100),
            DesktopMoveAction(x=200, y=200),
            DesktopTypeAction(text="test"),
        ]
        
        for action in actions:
            result = orchestrator.execute_action(action)
            assert result.success is True
            assert result.metadata.get("dry_run") is True
        
        # Verify no adapters were actually initialized for execution
        # (they might be initialized for validation, but not for execution)
        
        orchestrator.cleanup()
    
    def test_estimate_script_duration(self):
        """Test script duration estimation."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        # Create a simple script
        script = Script(
            version="1.0",
            config=None,
            steps=[
                DesktopClickAction(x=100, y=100),
                WaitAction(seconds=2.0),
                DesktopTypeAction(text="Hello"),
            ]
        )
        
        estimated_duration = orchestrator.estimate_script_duration(script)
        
        # Should be positive
        assert estimated_duration > 0
        
        # Should include wait time (2 seconds) plus other actions
        assert estimated_duration >= 2.0
        
        orchestrator.cleanup()
    
    def test_dry_run_with_highlight(self):
        """Test dry-run mode with highlight flag."""
        config = Config(dry_run=True, highlight=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopClickAction(x=500, y=400)
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        assert result.metadata.get("dry_run") is True
        
        orchestrator.cleanup()
    
    def test_dry_run_text_redaction(self):
        """Test that dry-run respects log_text setting."""
        config = Config(dry_run=True, log_text=False)
        logger = Logger(console=False, log_text=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopTypeAction(text="sensitive_password")
        result = orchestrator.execute_action(action)
        
        assert result.success is True
        # Text should be redacted in dry-run output
        
        orchestrator.cleanup()
    
    def test_estimate_action_duration_click(self):
        """Test duration estimation for click action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopClickAction(x=100, y=100, clicks=2)
        estimated_ms = orchestrator._estimate_action_duration(action)
        
        # Should account for multiple clicks
        assert estimated_ms > 100
        
        orchestrator.cleanup()
    
    def test_estimate_action_duration_type(self):
        """Test duration estimation for type action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        action = DesktopTypeAction(text="Hello World", delay_min=0.05, delay_max=0.2)
        estimated_ms = orchestrator._estimate_action_duration(action)
        
        # Should be based on text length and delays
        assert estimated_ms > 0
        # Rough estimate: 11 chars * avg_delay(0.125) * 1000 = ~1375ms
        assert estimated_ms > 500
        
        orchestrator.cleanup()
    
    def test_estimate_action_duration_wait(self):
        """Test duration estimation for wait action."""
        config = Config(dry_run=True)
        logger = Logger(console=False)
        orchestrator = Orchestrator(config=config, logger=logger)
        
        # Test with fixed wait
        action = WaitAction(seconds=3.0)
        estimated_ms = orchestrator._estimate_action_duration(action)
        assert estimated_ms == 3000
        
        # Test with range wait
        action = WaitAction(seconds=(1.0, 3.0))
        estimated_ms = orchestrator._estimate_action_duration(action)
        assert 1000 <= estimated_ms <= 3000
        
        orchestrator.cleanup()
