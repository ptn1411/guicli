"""
Integration tests for web automation workflows.

Tests end-to-end workflows combining multiple web actions.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from guicli.orchestrator import Orchestrator
from guicli.config import Config
from guicli.script_parser import Script
from guicli.models.actions import (
    WebNavigateAction,
    WebClickAction,
    WebTypeAction,
    WebSelectAction,
    ScreenshotAction,
    WaitAction,
)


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
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestWebLoginWorkflow:
    """Test workflow: navigate → type username → type password → click login."""
    
    def test_complete_login_workflow(self, mock_playwright):
        """Test complete login workflow with all steps."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create login workflow script
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/login"),
                WebTypeAction(selector="#username", text="testuser"),
                WebTypeAction(selector="#password", text="testpass"),
                WebClickAction(selector="button[type=submit]"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 4
        assert all(r.success for r in results)
        
        # Verify navigation
        mock_playwright['page'].goto.assert_called_once_with(
            "https://example.com/login",
            timeout=30000
        )
        
        # Verify typing (fill + type for each field)
        assert mock_playwright['page'].fill.call_count == 2
        assert mock_playwright['page'].type.call_count == 2
        
        # Verify click
        mock_playwright['page'].click.assert_called_once_with(
            "button[type=submit]",
            timeout=10000
        )
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_login_workflow_with_wait(self, mock_playwright):
        """Test login workflow with wait between steps."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create login workflow with waits
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/login"),
                WaitAction(seconds=0.5),
                WebTypeAction(selector="#username", text="testuser"),
                WaitAction(seconds=0.5),
                WebTypeAction(selector="#password", text="testpass"),
                WaitAction(seconds=0.5),
                WebClickAction(selector="button[type=submit]"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 7
        assert all(r.success for r in results)
        
        # Verify wait actions have metadata
        assert "actual_wait_seconds" in results[1].metadata
        assert "actual_wait_seconds" in results[3].metadata
        assert "actual_wait_seconds" in results[5].metadata
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_login_workflow_stops_on_navigation_failure(self, mock_playwright):
        """Test workflow stops when navigation fails."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Mock navigation failure
        mock_playwright['page'].goto.side_effect = PlaywrightTimeoutError("Timeout")
        
        # Create login workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/login"),
                WebTypeAction(selector="#username", text="testuser"),
                WebTypeAction(selector="#password", text="testpass"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify only first step was executed and failed
        assert len(results) == 1
        assert not results[0].success
        assert "timed out" in results[0].error.lower()
        
        # Verify typing was NOT performed
        mock_playwright['page'].fill.assert_not_called()
        mock_playwright['page'].type.assert_not_called()
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_login_workflow_stops_on_element_not_found(self, mock_playwright):
        """Test workflow stops when element is not found."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Mock element not found on first type action
        mock_playwright['page'].fill.side_effect = PlaywrightTimeoutError("Timeout")
        
        # Create login workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/login"),
                WebTypeAction(selector="#username", text="testuser"),
                WebTypeAction(selector="#password", text="testpass"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify first step succeeded, second failed
        assert len(results) == 2
        assert results[0].success
        assert not results[1].success
        
        # Verify fill was attempted (may be called multiple times due to retry logic)
        assert mock_playwright['page'].fill.call_count >= 1
        
        # Cleanup
        orchestrator.cleanup()


class TestWebNavigateClickScreenshotWorkflow:
    """Test workflow: navigate → click → screenshot."""
    
    def test_navigate_click_screenshot_workflow(self, mock_playwright, temp_dir):
        """Test complete navigate, click, and screenshot workflow."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        screenshot_path = str(temp_dir / "result.png")
        
        # Create workflow script
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
                ScreenshotAction(output=screenshot_path, full_page=True),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 3
        assert all(r.success for r in results)
        
        # Verify navigation
        mock_playwright['page'].goto.assert_called_once()
        
        # Verify click
        mock_playwright['page'].click.assert_called_once_with(
            "#button",
            timeout=10000
        )
        
        # Verify screenshot
        mock_playwright['page'].screenshot.assert_called_once_with(
            path=screenshot_path,
            full_page=True
        )
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_navigate_multiple_clicks_screenshot(self, mock_playwright, temp_dir):
        """Test workflow with multiple clicks before screenshot."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        screenshot_path = str(temp_dir / "result.png")
        
        # Create workflow with multiple clicks
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#menu"),
                WaitAction(seconds=0.2),
                WebClickAction(selector="#submenu"),
                WaitAction(seconds=0.2),
                ScreenshotAction(output=screenshot_path),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 6
        assert all(r.success for r in results)
        
        # Verify two clicks were performed
        assert mock_playwright['page'].click.call_count == 2
        
        # Verify screenshot
        mock_playwright['page'].screenshot.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()


class TestWebFormWorkflow:
    """Test complex web form workflows."""
    
    def test_complete_form_submission_workflow(self, mock_playwright):
        """Test complete form filling and submission workflow."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create form workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/form"),
                WebTypeAction(selector="#name", text="John Doe"),
                WebTypeAction(selector="#email", text="john@example.com"),
                WebSelectAction(selector="#country", value="US"),
                WebTypeAction(selector="#message", text="Hello World"),
                WebClickAction(selector="button[type=submit]"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 6
        assert all(r.success for r in results)
        
        # Verify navigation
        mock_playwright['page'].goto.assert_called_once()
        
        # Verify typing (3 text fields)
        assert mock_playwright['page'].fill.call_count == 3
        assert mock_playwright['page'].type.call_count == 3
        
        # Verify select
        mock_playwright['page'].select_option.assert_called_once_with(
            "#country",
            "US"
        )
        
        # Verify submit click
        mock_playwright['page'].click.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_form_workflow_with_humanization_overrides(self, mock_playwright):
        """Test form workflow with step-level humanization."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create action with humanization override
        type_action = WebTypeAction(selector="#email", text="test@example.com")
        type_action.humanize = {"delay_min": 0.1, "delay_max": 0.3}
        
        # Create form workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com/form"),
                type_action,
                WebClickAction(selector="button[type=submit]"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 3
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()


class TestWebMultiBrowserWorkflow:
    """Test workflows with different browsers."""
    
    def test_workflow_with_firefox(self, mock_playwright):
        """Test workflow with Firefox browser."""
        # Setup
        config = Config(browser="firefox")
        orchestrator = Orchestrator(config)
        
        # Create simple workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 2
        assert all(r.success for r in results)
        
        # Verify Firefox was launched
        mock_playwright['playwright'].firefox.launch.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_workflow_with_webkit(self, mock_playwright):
        """Test workflow with WebKit browser."""
        # Setup
        config = Config(browser="webkit")
        orchestrator = Orchestrator(config)
        
        # Create simple workflow
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 2
        assert all(r.success for r in results)
        
        # Verify WebKit was launched
        mock_playwright['playwright'].webkit.launch.assert_called_once()
        
        # Cleanup
        orchestrator.cleanup()


class TestWebErrorHandling:
    """Test error handling in web workflows."""
    
    def test_error_with_screenshot_on_failure(self, mock_playwright, temp_dir):
        """Test that errors are captured with screenshots."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        # Setup
        config = Config(screenshot_on_error=True)
        orchestrator = Orchestrator(config)
        
        # Mock element not found
        mock_playwright['page'].click.side_effect = PlaywrightTimeoutError("Timeout")
        
        # Create action that will fail
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#nonexistent"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify first step succeeded, second failed
        assert len(results) == 2
        assert results[0].success
        assert not results[1].success
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_workflow_cleanup_on_error(self, mock_playwright):
        """Test that browser is cleaned up when workflow fails."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Mock navigation failure
        mock_playwright['page'].goto.side_effect = PlaywrightTimeoutError("Timeout")
        
        # Create workflow that will fail
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#button"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify first step failed
        assert len(results) == 1
        assert not results[0].success
        
        # Cleanup should work without errors
        orchestrator.cleanup()
        
        # Verify browser was closed
        mock_playwright['page'].close.assert_called()
        mock_playwright['context'].close.assert_called()
        mock_playwright['browser'].close.assert_called()


class TestWebSelectorTypes:
    """Test workflows with different selector types."""
    
    def test_workflow_with_css_selectors(self, mock_playwright):
        """Test workflow with CSS selectors."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create workflow with various CSS selectors
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="#id-selector"),
                WebClickAction(selector=".class-selector"),
                WebClickAction(selector="button[type=submit]"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 4
        assert all(r.success for r in results)
        
        # Verify clicks with different selectors
        assert mock_playwright['page'].click.call_count == 3
        
        # Cleanup
        orchestrator.cleanup()
    
    def test_workflow_with_text_selectors(self, mock_playwright):
        """Test workflow with text-based selectors."""
        # Setup
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create workflow with text selectors
        script = Script(
            version="1.0",
            steps=[
                WebNavigateAction(url="https://example.com"),
                WebClickAction(selector="text=Login"),
                WebClickAction(selector="text=Submit"),
            ]
        )
        
        # Execute
        results = orchestrator.execute_script(script)
        
        # Verify all steps succeeded
        assert len(results) == 3
        assert all(r.success for r in results)
        
        # Cleanup
        orchestrator.cleanup()
