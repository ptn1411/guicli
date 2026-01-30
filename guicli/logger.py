"""
Logger module for guicli.

Provides structured logging with JSONL format, screenshot capture on errors,
context gathering (OS, screen resolution, active window), and log file rotation.
"""

import json
import platform
import sys
import time
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, TextIO
import tempfile


class Logger:
    """
    Logger for guicli actions and errors.
    
    Logs actions in JSONL format with timestamp, level, action type,
    parameters, result, duration, and context information.
    Supports log file rotation when size exceeds threshold.
    """
    
    # Log file rotation threshold (100MB)
    MAX_LOG_SIZE_BYTES = 100 * 1024 * 1024
    
    def __init__(
        self,
        console: bool = True,
        file_path: Optional[str] = None,
        log_text: bool = True,
        screenshot_on_error: bool = True,
        max_log_size: int = MAX_LOG_SIZE_BYTES
    ):
        """
        Initialize Logger.
        
        Args:
            console: Whether to log to console (stdout).
            file_path: Path to log file (JSONL format). If None, no file logging.
            log_text: Whether to log text content (False redacts sensitive text).
            screenshot_on_error: Whether to capture screenshots on errors.
            max_log_size: Maximum log file size in bytes before rotation.
        """
        self._console = console
        self._file_path = file_path
        self._log_text = log_text
        self._screenshot_on_error = screenshot_on_error
        self._max_log_size = max_log_size
        self._file_handle: Optional[TextIO] = None
        
        # Open file handle if file logging is enabled
        if self._file_path:
            self._open_log_file()
    
    def set_output(self, console: bool = True, file_path: Optional[str] = None) -> None:
        """
        Configure log output destinations.
        
        Args:
            console: Whether to log to console.
            file_path: Path to log file. If None, disables file logging.
        """
        self._console = console
        
        # Close existing file handle if changing file path
        if self._file_handle and self._file_path != file_path:
            self._file_handle.close()
            self._file_handle = None
        
        self._file_path = file_path
        
        # Open new file handle if needed
        if self._file_path and not self._file_handle:
            self._open_log_file()
    
    def _open_log_file(self) -> None:
        """
        Open log file for writing.
        
        Creates parent directories if needed and handles errors gracefully.
        """
        try:
            log_path = Path(self._file_path).expanduser()
            log_path.parent.mkdir(parents=True, exist_ok=True)
            self._file_handle = open(log_path, 'a', encoding='utf-8')
        except Exception as e:
            print(f"Warning: Failed to open log file {self._file_path}: {e}", file=sys.stderr)
            self._file_handle = None
    
    def _check_and_rotate_log(self) -> None:
        """
        Check log file size and rotate if exceeds threshold.
        
        Rotates by renaming current log to .old and creating new log file.
        """
        if not self._file_path or not self._file_handle:
            return
        
        try:
            log_path = Path(self._file_path).expanduser()
            
            # Check file size
            if log_path.exists():
                file_size = log_path.stat().st_size
                
                if file_size >= self._max_log_size:
                    # Close current file
                    self._file_handle.close()
                    
                    # Rotate: rename to .old (overwrite if exists)
                    old_path = log_path.with_suffix(log_path.suffix + '.old')
                    if old_path.exists():
                        old_path.unlink()
                    shutil.move(str(log_path), str(old_path))
                    
                    # Open new file
                    self._file_handle = open(log_path, 'a', encoding='utf-8')
                    
                    # Log rotation event
                    self._write_log({
                        "timestamp": self._get_timestamp(),
                        "level": "INFO",
                        "action": "log.rotated",
                        "params": {
                            "old_size_mb": file_size / (1024 * 1024),
                            "threshold_mb": self._max_log_size / (1024 * 1024)
                        },
                        "result": "success",
                        "duration_ms": 0
                    })
        except Exception as e:
            print(f"Warning: Failed to rotate log file: {e}", file=sys.stderr)
    
    def log_action(
        self,
        action: str,
        params: Dict[str, Any],
        result: str,
        duration_ms: int,
        level: str = "INFO",
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log an action with structured information.
        
        Args:
            action: Action type (e.g., "desktop.click", "web.navigate").
            params: Action parameters.
            result: Result of the action (e.g., "success", "failed").
            duration_ms: Duration of action execution in milliseconds.
            level: Log level (INFO, WARNING, ERROR).
            metadata: Additional metadata to include in log.
        """
        # Redact text if log_text is False
        sanitized_params = self._sanitize_params(params)
        
        # Build log entry
        log_entry = {
            "timestamp": self._get_timestamp(),
            "level": level,
            "action": action,
            "params": sanitized_params,
            "result": result,
            "duration_ms": duration_ms,
            "context": self._gather_context()
        }
        
        # Add metadata if provided
        if metadata:
            log_entry["metadata"] = metadata
        
        self._write_log(log_entry)
    
    def log_error(
        self,
        action: str,
        params: Dict[str, Any],
        error: str,
        duration_ms: int,
        screenshot_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log an error with optional screenshot.
        
        Args:
            action: Action type that failed.
            params: Action parameters.
            error: Error message.
            duration_ms: Duration before failure in milliseconds.
            screenshot_path: Path to error screenshot (if captured).
            metadata: Additional metadata to include in log.
        """
        # Capture screenshot if enabled and not already provided
        if self._screenshot_on_error and screenshot_path is None:
            screenshot_path = self._capture_error_screenshot(action)
        
        # Redact text if log_text is False
        sanitized_params = self._sanitize_params(params)
        
        # Build log entry
        log_entry = {
            "timestamp": self._get_timestamp(),
            "level": "ERROR",
            "action": action,
            "params": sanitized_params,
            "error": error,
            "duration_ms": duration_ms,
            "context": self._gather_context()
        }
        
        # Add screenshot path if available
        if screenshot_path:
            log_entry["screenshot"] = screenshot_path
        
        # Add metadata if provided
        if metadata:
            log_entry["metadata"] = metadata
        
        self._write_log(log_entry)
    
    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize parameters by redacting text if log_text is False.
        
        Args:
            params: Original parameters.
        
        Returns:
            Sanitized parameters with text redacted if needed.
        """
        if self._log_text:
            return params.copy()
        
        # Redact text fields
        sanitized = params.copy()
        text_fields = ['text', 'password', 'value', 'input']
        
        for field in text_fields:
            if field in sanitized:
                sanitized[field] = "***"
        
        return sanitized
    
    def _gather_context(self) -> Dict[str, Any]:
        """
        Gather context information about the system.
        
        Returns:
            Dictionary with OS, screen resolution, and active window (best effort).
        """
        context = {
            "os": platform.system(),
            "os_version": platform.version(),
        }
        
        # Try to get screen resolution (best effort)
        try:
            import pyautogui
            width, height = pyautogui.size()
            context["screen_resolution"] = f"{width}x{height}"
        except Exception:
            context["screen_resolution"] = "unknown"
        
        # Try to get active window (best effort)
        try:
            active_window = self._get_active_window()
            if active_window:
                context["active_window"] = active_window
        except Exception:
            pass
        
        return context
    
    def _get_active_window(self) -> Optional[str]:
        """
        Get the title of the active window (best effort).
        
        Returns:
            Active window title or None if unable to determine.
        """
        system = platform.system()
        
        try:
            if system == "Windows":
                import ctypes
                # Get foreground window
                hwnd = ctypes.windll.user32.GetForegroundWindow()
                length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                buff = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                return buff.value if buff.value else None
            
            elif system == "Darwin":  # macOS
                from AppKit import NSWorkspace
                active_app = NSWorkspace.sharedWorkspace().activeApplication()
                return active_app.get('NSApplicationName')
            
            elif system == "Linux":
                import subprocess
                # Try using xdotool
                result = subprocess.run(
                    ['xdotool', 'getactivewindow', 'getwindowname'],
                    capture_output=True,
                    text=True,
                    timeout=1
                )
                if result.returncode == 0:
                    return result.stdout.strip()
        except Exception:
            pass
        
        return None
    
    def _capture_error_screenshot(self, action: str) -> Optional[str]:
        """
        Capture a screenshot for error logging.
        
        Args:
            action: Action type that failed.
        
        Returns:
            Path to screenshot file or None if capture failed.
        """
        try:
            import pyautogui
            
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            action_name = action.replace(".", "_")
            filename = f"guicli_error_{timestamp}_{action_name}.png"
            
            # Save to temp directory
            temp_dir = Path(tempfile.gettempdir()) / "guicli_screenshots"
            temp_dir.mkdir(parents=True, exist_ok=True)
            screenshot_path = temp_dir / filename
            
            # Capture screenshot
            screenshot = pyautogui.screenshot()
            screenshot.save(str(screenshot_path))
            
            return str(screenshot_path)
        except Exception:
            return None
    
    def _get_timestamp(self) -> str:
        """
        Get current timestamp in ISO 8601 format with UTC timezone.
        
        Returns:
            ISO 8601 formatted timestamp string.
        """
        return datetime.now(timezone.utc).isoformat()
    
    def _write_log(self, log_entry: Dict[str, Any]) -> None:
        """
        Write log entry to configured outputs.
        
        Checks for log rotation before writing to file.
        
        Args:
            log_entry: Log entry dictionary to write.
        """
        # Check and rotate log if needed
        self._check_and_rotate_log()
        
        # Convert to JSON string
        log_line = json.dumps(log_entry, ensure_ascii=False)
        
        # Write to console if enabled
        if self._console:
            print(log_line, flush=True)
        
        # Write to file if enabled
        if self._file_handle:
            try:
                self._file_handle.write(log_line + '\n')
                self._file_handle.flush()
            except Exception as e:
                print(f"Warning: Failed to write to log file: {e}", file=sys.stderr)
    
    def close(self) -> None:
        """Close the logger and cleanup resources."""
        if self._file_handle:
            try:
                self._file_handle.close()
            except Exception:
                pass
            self._file_handle = None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False
    
    def __del__(self):
        """Destructor to ensure file handle is closed."""
        self.close()
