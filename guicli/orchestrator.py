"""
Core orchestrator for guicli automation.

Coordinates execution of actions and scripts, manages adapters,
handles errors, applies humanization delays between steps, and
monitors memory usage.
"""

import time
import random
import warnings
from typing import List, Optional, Union
from dataclasses import dataclass

from guicli.config import Config
from guicli.logger import Logger
from guicli.humanizer import Humanizer
from guicli.memory_manager import MemoryManager
from guicli.adapters.desktop import DesktopAdapter
from guicli.adapters.web import WebAdapter
from guicli.models.actions import (
    Action,
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    DesktopHotkeyAction,
    DesktopFindClickAction,
    DesktopScrollAction,
    DesktopDragAction,
    WebNavigateAction,
    WebClickAction,
    WebTypeAction,
    WebSelectAction,
    WebScrollAction,
    WaitAction,
    WaitForImageAction,
    ScreenshotAction,
)
from guicli.models.results import Result, FindResult
from guicli.script_parser import Script
from guicli.exceptions import GuiCLIError, ValidationError


class Orchestrator:
    """
    Core orchestrator for coordinating automation actions.
    
    Routes actions to appropriate adapters (desktop/web), applies
    humanization delays, handles errors with logging and screenshots,
    manages resource cleanup, and monitors memory usage.
    """
    
    def __init__(self, config: Config, logger: Optional[Logger] = None):
        """
        Initialize the orchestrator.
        
        Args:
            config: Configuration object with humanization and retry settings.
            logger: Logger instance. If None, creates a default logger.
        """
        self._config = config
        self._logger = logger if logger is not None else Logger(
            console=True,
            log_text=config.log_text,
            screenshot_on_error=config.screenshot_on_error
        )
        self._humanizer = Humanizer()
        self._memory_manager = MemoryManager()
        
        # Lazy-initialize adapters
        self._desktop_adapter: Optional[DesktopAdapter] = None
        self._web_adapter: Optional[WebAdapter] = None
    
    def execute_action(self, action: Action) -> Result:
        """
        Execute a single action and return the result.
        
        Routes the action to the appropriate adapter based on action type,
        measures execution time, handles errors with logging and screenshots.
        
        In dry-run mode, validates parameters and prints action without executing.
        
        Args:
            action: Action object to execute.
        
        Returns:
            Result object with success status, duration, and error info if failed.
        """
        start_time = time.time()
        
        # Dry-run mode: validate and print without executing
        if self._config.dry_run:
            return self._dry_run_action(action)
        
        try:
            # Route action to appropriate handler
            if isinstance(action, (DesktopClickAction, DesktopMoveAction, 
                                   DesktopTypeAction, DesktopHotkeyAction,
                                   DesktopFindClickAction, DesktopScrollAction,
                                   DesktopDragAction)):
                result = self._execute_desktop_action(action)
            
            elif isinstance(action, (WebNavigateAction, WebClickAction,
                                     WebTypeAction, WebSelectAction, WebScrollAction)):
                result = self._execute_web_action(action)
            
            elif isinstance(action, WaitAction):
                result = self._execute_wait_action(action)
            
            elif isinstance(action, WaitForImageAction):
                result = self._execute_wait_for_image_action(action)
            
            elif isinstance(action, ScreenshotAction):
                result = self._execute_screenshot_action(action)
            
            else:
                raise GuiCLIError(f"Unknown action type: {action.type}")
            
            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)
            result.duration_ms = duration_ms
            
            # Log successful action
            self._logger.log_action(
                action=action.type,
                params=action.params,
                result="success",
                duration_ms=duration_ms,
                metadata=result.metadata
            )
            
            return result
        
        except Exception as e:
            # Calculate duration up to failure
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Handle error with logging and screenshot
            error_msg = str(e)
            screenshot_path = None
            
            # Capture screenshot on error if enabled
            if self._config.screenshot_on_error:
                screenshot_path = self._capture_error_screenshot(action)
            
            # Log error
            self._logger.log_error(
                action=action.type,
                params=action.params,
                error=error_msg,
                duration_ms=duration_ms,
                screenshot_path=screenshot_path
            )
            
            # Return failed result
            return Result(
                success=False,
                action=action,
                duration_ms=duration_ms,
                error=error_msg,
                screenshot_path=screenshot_path
            )
    
    def execute_script(self, script: Script) -> List[Result]:
        """
        Execute a sequence of actions from a script.
        
        Executes steps in sequential order, applies humanization delays
        between steps, stops execution if any step fails, and monitors
        memory usage throughout execution.
        
        Args:
            script: Script object containing steps to execute.
        
        Returns:
            List of Result objects, one per executed step.
        """
        results = []
        
        # Set memory baseline at start of script
        baseline = self._memory_manager.set_baseline()
        self._logger.log_action(
            action="script.started",
            params={"total_steps": len(script.steps)},
            result="success",
            duration_ms=0,
            metadata={"baseline_memory_mb": baseline.rss_mb}
        )
        
        # Merge script config with orchestrator config if provided
        if script.config is not None:
            # Script config takes precedence
            effective_config = self._merge_configs(self._config, script.config)
        else:
            effective_config = self._config
        
        # Temporarily update config for this script execution
        original_config = self._config
        self._config = effective_config
        
        try:
            for i, action in enumerate(script.steps):
                # Apply step-level humanization overrides if present
                if action.humanize:
                    action = self._apply_humanization_overrides(action)
                
                # Execute the action
                result = self.execute_action(action)
                results.append(result)
                
                # Stop execution if step failed (Requirement 7.6)
                if not result.success:
                    self._logger.log_action(
                        action="script.stopped",
                        params={"step": i + 1, "total_steps": len(script.steps)},
                        result="failed",
                        duration_ms=0,
                        level="WARNING"
                    )
                    break
                
                # Apply inter-step delay if not the last step (Requirement 5.7)
                if i < len(script.steps) - 1:
                    self._apply_inter_step_delay()
                
                # Check memory usage periodically (every 10 steps)
                if (i + 1) % 10 == 0:
                    self._check_memory_usage()
        
        finally:
            # Restore original config
            self._config = original_config
            
            # Cleanup after script execution
            self._cleanup_after_script()
            
            # Final memory check
            final_check = self._memory_manager.check_memory_usage(warn=False)
            self._logger.log_action(
                action="script.completed",
                params={
                    "total_steps": len(script.steps),
                    "executed_steps": len(results),
                    "successful_steps": sum(1 for r in results if r.success)
                },
                result="success",
                duration_ms=0,
                metadata={
                    "final_memory_mb": final_check["current"].rss_mb,
                    "memory_growth_mb": final_check.get("growth_mb", 0),
                    "memory_warnings": final_check.get("warnings", [])
                }
            )
        
        return results
    
    def handle_error(self, error: Exception, context: dict) -> None:
        """
        Handle an error with logging and context information.
        
        Args:
            error: Exception that occurred.
            context: Dictionary with context information (action, params, etc.).
        """
        error_msg = str(error)
        action_type = context.get("action", "unknown")
        params = context.get("params", {})
        
        # Capture screenshot if enabled
        screenshot_path = None
        if self._config.screenshot_on_error:
            screenshot_path = self._logger._capture_error_screenshot(action_type)
        
        # Log error with context
        self._logger.log_error(
            action=action_type,
            params=params,
            error=error_msg,
            duration_ms=0,
            screenshot_path=screenshot_path,
            metadata=context
        )
    
    def cleanup(self) -> None:
        """
        Cleanup resources (close adapters, logger, etc.).
        
        Should be called when done with orchestrator or on error.
        """
        # Close web adapter if initialized
        if self._web_adapter is not None:
            try:
                self._web_adapter.close()
            except Exception:
                pass
            self._web_adapter = None
        
        # Clear memory manager caches
        try:
            self._memory_manager.cleanup_caches()
        except Exception:
            pass
        
        # Close logger
        try:
            self._logger.close()
        except Exception:
            pass
    
    def _cleanup_after_script(self) -> None:
        """
        Cleanup after script execution.
        
        Clears caches, closes connections, and forces garbage collection
        to prevent memory leaks in long-running scripts.
        """
        # Clear screenshot cache in memory manager
        self._memory_manager.clear_screenshot_cache()
        
        # Close web adapter if it was used (will be recreated if needed)
        if self._web_adapter is not None:
            try:
                self._web_adapter.close()
            except Exception:
                pass
            self._web_adapter = None
        
        # Force garbage collection
        self._memory_manager.cleanup_caches()
    
    def _check_memory_usage(self) -> None:
        """
        Check memory usage and log warnings if thresholds exceeded.
        
        Called periodically during script execution.
        """
        check_result = self._memory_manager.check_memory_usage(warn=True)
        
        # Log warnings if any
        if check_result.get("warnings"):
            for warning in check_result["warnings"]:
                self._logger.log_action(
                    action="memory.warning",
                    params={},
                    result="warning",
                    duration_ms=0,
                    level="WARNING",
                    metadata={
                        "memory_info": self._memory_manager.get_memory_info(),
                        "warning": warning
                    }
                )
    
    def _execute_desktop_action(self, action: Action) -> Result:
        """Execute a desktop action using DesktopAdapter."""
        # Lazy-initialize desktop adapter
        if self._desktop_adapter is None:
            self._desktop_adapter = DesktopAdapter(
                config=self._config,
                humanizer=self._humanizer
            )
        
        adapter = self._desktop_adapter
        
        if isinstance(action, DesktopClickAction):
            adapter.click(
                x=action.x,
                y=action.y,
                button=action.button,
                clicks=action.clicks,
                jitter=action.jitter
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, DesktopMoveAction):
            adapter.move(
                x=action.x,
                y=action.y,
                speed=action.speed,
                jitter=action.jitter
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, DesktopTypeAction):
            adapter.type_text(
                text=action.text,
                delay_min=action.delay_min,
                delay_max=action.delay_max
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, DesktopHotkeyAction):
            adapter.hotkey(*action.keys)
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, DesktopFindClickAction):
            position = adapter.find_click(
                template_path=action.template,
                threshold=action.threshold,
                retries=action.retries,
                timeout=action.timeout,
                jitter=action.jitter
            )
            return FindResult(
                success=True,
                action=action,
                duration_ms=0,
                position=position,
                confidence=action.threshold
            )
        
        else:
            raise GuiCLIError(f"Unknown desktop action: {action.type}")
    
    def _execute_web_action(self, action: Action) -> Result:
        """Execute a web action using WebAdapter."""
        # Lazy-initialize web adapter
        if self._web_adapter is None:
            self._web_adapter = WebAdapter(
                browser=self._config.browser,
                headless=False
            )
            self._web_adapter._initialize_browser()
        
        adapter = self._web_adapter
        
        if isinstance(action, WebNavigateAction):
            adapter.navigate(
                url=action.url,
                timeout=action.timeout
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, WebClickAction):
            adapter.click(
                selector=action.selector,
                timeout=action.timeout
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, WebTypeAction):
            adapter.type_text(
                selector=action.selector,
                text=action.text,
                delay=action.delay
            )
            return Result(success=True, action=action, duration_ms=0)
        
        elif isinstance(action, WebSelectAction):
            adapter.select(
                selector=action.selector,
                value=action.value
            )
            return Result(success=True, action=action, duration_ms=0)
        
        else:
            raise GuiCLIError(f"Unknown web action: {action.type}")
    
    def _execute_wait_action(self, action: WaitAction) -> Result:
        """Execute a wait action."""
        seconds = action.seconds
        
        # Handle range (tuple) or single value
        if isinstance(seconds, tuple):
            min_sec, max_sec = seconds
            actual_wait = random.uniform(min_sec, max_sec)
        else:
            actual_wait = float(seconds)
        
        time.sleep(actual_wait)
        
        return Result(
            success=True,
            action=action,
            duration_ms=0,
            metadata={"actual_wait_seconds": actual_wait}
        )
    
    def _execute_screenshot_action(self, action: ScreenshotAction) -> Result:
        """Execute a screenshot action."""
        # Determine which adapter to use based on current state
        if self._web_adapter is not None and self._web_adapter._page is not None:
            # Use web adapter if browser is active
            screenshot_path = self._web_adapter.screenshot(
                path=action.output,
                full_page=action.full_page
            )
        else:
            # Use desktop adapter for desktop screenshot
            if self._desktop_adapter is None:
                self._desktop_adapter = DesktopAdapter(
                    config=self._config,
                    humanizer=self._humanizer
                )
            screenshot_path = self._desktop_adapter.screenshot(action.output)
        
        return Result(
            success=True,
            action=action,
            duration_ms=0,
            metadata={"screenshot_path": screenshot_path}
        )
    
    def _apply_inter_step_delay(self) -> None:
        """
        Apply humanization delay between script steps.
        
        Uses random sleep based on config delay_min and delay_max.
        """
        self._humanizer.random_sleep(
            self._config.delay_min,
            self._config.delay_max
        )
    
    def _capture_error_screenshot(self, action: Action) -> Optional[str]:
        """
        Capture a screenshot when an error occurs.
        
        Args:
            action: Action that failed.
        
        Returns:
            Path to screenshot file or None if capture failed.
        """
        try:
            # Use logger's screenshot capture method
            return self._logger._capture_error_screenshot(action.type)
        except Exception:
            return None
    
    def _merge_configs(self, base: Config, override: Config) -> Config:
        """
        Merge two configs, with override taking precedence.
        
        Args:
            base: Base configuration.
            override: Override configuration.
        
        Returns:
            New Config with merged values.
        """
        return Config(
            jitter=override.jitter if override.jitter != Config().jitter else base.jitter,
            speed=override.speed if override.speed != Config().speed else base.speed,
            delay_min=override.delay_min if override.delay_min != Config().delay_min else base.delay_min,
            delay_max=override.delay_max if override.delay_max != Config().delay_max else base.delay_max,
            timeout=override.timeout if override.timeout != Config().timeout else base.timeout,
            retries=override.retries if override.retries != Config().retries else base.retries,
            retry_delay=override.retry_delay if override.retry_delay != Config().retry_delay else base.retry_delay,
            browser=override.browser if override.browser != Config().browser else base.browser,
            log_text=override.log_text if override.log_text != Config().log_text else base.log_text,
            screenshot_on_error=override.screenshot_on_error if override.screenshot_on_error != Config().screenshot_on_error else base.screenshot_on_error,
        )
    
    def _apply_humanization_overrides(self, action: Action) -> Action:
        """
        Apply step-level humanization overrides to an action.
        
        Args:
            action: Action with potential humanize overrides.
        
        Returns:
            Action with overrides applied.
        """
        if action.humanize is None:
            return action
        
        # Apply overrides based on action type
        if isinstance(action, (DesktopClickAction, DesktopMoveAction)):
            if "jitter" in action.humanize:
                action.jitter = action.humanize["jitter"]
            if isinstance(action, DesktopMoveAction) and "speed" in action.humanize:
                action.speed = action.humanize["speed"]
        
        elif isinstance(action, DesktopTypeAction):
            if "delay_min" in action.humanize:
                action.delay_min = action.humanize["delay_min"]
            if "delay_max" in action.humanize:
                action.delay_max = action.humanize["delay_max"]
        
        return action
    
    def _dry_run_action(self, action: Action) -> Result:
        """
        Perform dry-run of an action: validate parameters and print without executing.
        
        Args:
            action: Action to dry-run.
        
        Returns:
            Result object with success=True if validation passed, False otherwise.
        """
        try:
            # Validate action parameters
            self._validate_action(action)
            
            # Print action details
            print(f"[DRY RUN] {action.type}")
            for key, value in action.params.items():
                # Redact text if no_log_text is enabled
                if key == "text" and not self._config.log_text:
                    value = "***"
                print(f"  {key}: {value}")
            
            # Highlight click location if enabled (optional feature)
            if self._config.highlight and isinstance(action, (DesktopClickAction, DesktopMoveAction)):
                self._highlight_position(action.x, action.y)
            
            # Estimate duration for this action
            estimated_ms = self._estimate_action_duration(action)
            
            return Result(
                success=True,
                action=action,
                duration_ms=estimated_ms,
                metadata={"dry_run": True, "estimated_duration_ms": estimated_ms}
            )
        
        except Exception as e:
            # Validation failed
            print(f"[DRY RUN] Validation error for {action.type}: {e}")
            return Result(
                success=False,
                action=action,
                duration_ms=0,
                error=str(e),
                metadata={"dry_run": True}
            )
    
    def _validate_action(self, action: Action) -> None:
        """
        Validate action parameters before execution.
        
        Args:
            action: Action to validate.
        
        Raises:
            ValidationError: If any parameter is invalid.
        """
        from guicli.validation import (
            validate_file_path,
            validate_url,
            validate_text_length,
            validate_threshold,
        )
        
        # Validate based on action type
        if isinstance(action, (DesktopClickAction, DesktopMoveAction)):
            # Validate coordinates are within screen bounds
            # Get screen size for validation
            try:
                if self._desktop_adapter is None:
                    self._desktop_adapter = DesktopAdapter(
                        config=self._config,
                        humanizer=self._humanizer
                    )
                screen_width, screen_height = self._desktop_adapter.get_screen_size()
                
                from guicli.validation import validate_coordinates
                validate_coordinates(action.x, action.y, screen_width, screen_height)
            except Exception as e:
                # If we can't get screen size, just check for negative values
                if action.x < 0 or action.y < 0:
                    raise ValidationError(f"Coordinates must be non-negative: ({action.x}, {action.y})")
        
        elif isinstance(action, DesktopTypeAction):
            # Validate text length
            validate_text_length(action.text)
        
        elif isinstance(action, DesktopFindClickAction):
            # Validate template file exists
            validate_file_path(action.template, must_exist=True)
            # Validate threshold range
            validate_threshold(action.threshold)
        
        elif isinstance(action, WebNavigateAction):
            # Validate URL
            validate_url(action.url)
        
        elif isinstance(action, ScreenshotAction):
            # Validate output path (directory must exist)
            import os
            output_dir = os.path.dirname(action.output)
            if output_dir and not os.path.exists(output_dir):
                raise ValidationError(f"Output directory does not exist: {output_dir}")
    
    def _estimate_action_duration(self, action: Action) -> int:
        """
        Estimate duration for an action in milliseconds.
        
        Args:
            action: Action to estimate.
        
        Returns:
            Estimated duration in milliseconds.
        """
        # Base estimates for different action types
        if isinstance(action, DesktopClickAction):
            return 100 + (action.clicks * 50)
        
        elif isinstance(action, DesktopMoveAction):
            # Estimate based on speed (slower = longer)
            base_duration = 500
            return int(base_duration / action.speed)
        
        elif isinstance(action, DesktopTypeAction):
            # Estimate based on text length and delays
            char_count = len(action.text)
            avg_delay = (action.delay_min + action.delay_max) / 2
            return int(char_count * avg_delay * 1000)
        
        elif isinstance(action, DesktopHotkeyAction):
            return 100
        
        elif isinstance(action, DesktopFindClickAction):
            # Template matching can take longer
            return 500 + (action.retries * 200)
        
        elif isinstance(action, WebNavigateAction):
            # Navigation typically takes longer
            return 2000
        
        elif isinstance(action, (WebClickAction, WebTypeAction, WebSelectAction)):
            return 300
        
        elif isinstance(action, WaitAction):
            # Calculate wait time
            if isinstance(action.seconds, tuple):
                min_sec, max_sec = action.seconds
                avg_sec = (min_sec + max_sec) / 2
                return int(avg_sec * 1000)
            else:
                return int(action.seconds * 1000)
        
        elif isinstance(action, ScreenshotAction):
            return 200
        
        else:
            return 100
    
    def _highlight_position(self, x: int, y: int) -> None:
        """
        Highlight a position on screen by drawing a rectangle (optional feature).
        
        This is a best-effort implementation. If it fails, it silently continues.
        
        Args:
            x: X coordinate.
            y: Y coordinate.
        """
        try:
            # Lazy-initialize desktop adapter for highlighting
            if self._desktop_adapter is None:
                self._desktop_adapter = DesktopAdapter(
                    config=self._config,
                    humanizer=self._humanizer
                )
            
            # Draw a temporary rectangle around the position
            # This is a simplified implementation - could be enhanced with actual drawing
            print(f"  [HIGHLIGHT] Position: ({x}, {y})")
            
            # Note: Full implementation would use PIL or similar to draw on screen
            # For now, just print the position
        except Exception:
            # Silently ignore highlight errors
            pass
    
    def estimate_script_duration(self, script: Script) -> float:
        """
        Estimate total duration for a script in seconds.
        
        Args:
            script: Script to estimate.
        
        Returns:
            Estimated duration in seconds.
        """
        total_ms = 0
        
        for action in script.steps:
            total_ms += self._estimate_action_duration(action)
        
        # Add inter-step delays (N-1 delays for N steps)
        if len(script.steps) > 1:
            avg_delay = (self._config.delay_min + self._config.delay_max) / 2
            total_ms += int((len(script.steps) - 1) * avg_delay * 1000)
        
        return total_ms / 1000.0
    
    def get_memory_info(self) -> dict:
        """
        Get current memory usage information.
        
        Returns:
            Dictionary with memory metrics.
        """
        return self._memory_manager.get_memory_info()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources."""
        self.cleanup()
        return False
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
