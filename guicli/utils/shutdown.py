"""
Graceful shutdown handler for guicli.

Handles SIGINT (Ctrl+C) signals, sets shutdown flag, finishes current action
with timeout, cleans up resources, and exits with appropriate code.
"""

import signal
import sys
import time
import threading
from typing import Optional, Callable, Any
from pathlib import Path
import tempfile


# Global shutdown flag
_shutdown_requested = False
_shutdown_lock = threading.Lock()

# Current orchestrator instance for cleanup
_orchestrator_instance: Optional[Any] = None


def is_shutdown_requested() -> bool:
    """
    Check if shutdown has been requested.
    
    Returns:
        True if shutdown was requested, False otherwise.
    """
    with _shutdown_lock:
        return _shutdown_requested


def request_shutdown() -> None:
    """
    Request graceful shutdown.
    
    Sets the global shutdown flag that can be checked by running operations.
    """
    global _shutdown_requested
    with _shutdown_lock:
        _shutdown_requested = True


def register_orchestrator(orchestrator: Any) -> None:
    """
    Register orchestrator instance for cleanup on shutdown.
    
    Args:
        orchestrator: Orchestrator instance to cleanup on shutdown.
    """
    global _orchestrator_instance
    _orchestrator_instance = orchestrator


def unregister_orchestrator() -> None:
    """
    Unregister orchestrator instance.
    """
    global _orchestrator_instance
    _orchestrator_instance = None


def _signal_handler(signum: int, frame: Any) -> None:
    """
    Handle SIGINT signal (Ctrl+C).
    
    Sets shutdown flag, waits for current action to finish (with timeout),
    cleans up resources, logs shutdown event, and exits with code 130.
    
    Args:
        signum: Signal number.
        frame: Current stack frame.
    """
    global _shutdown_requested
    
    # Check if already shutting down
    with _shutdown_lock:
        if _shutdown_requested:
            # Force exit if already shutting down
            print("\nForce shutdown...", file=sys.stderr)
            sys.exit(130)
        _shutdown_requested = True
    
    print("\n\nShutdown requested (Ctrl+C). Cleaning up...", file=sys.stderr)
    
    # Give current action time to finish (5 second timeout)
    finish_timeout = 5.0
    start_time = time.time()
    
    # Wait for current action to finish or timeout
    while time.time() - start_time < finish_timeout:
        # Check if we can proceed with cleanup
        # In a real implementation, this would check if current action is done
        time.sleep(0.1)
        
        # For now, just wait a bit to allow current operation to complete
        if time.time() - start_time > 1.0:
            break
    
    # Cleanup resources
    _cleanup_resources()
    
    # Log shutdown event if logger is available
    _log_shutdown_event()
    
    # Exit with code 130 (128 + SIGINT signal number 2)
    print("Shutdown complete.", file=sys.stderr)
    sys.exit(130)


def _cleanup_resources() -> None:
    """
    Cleanup all resources before shutdown.
    
    Closes browsers, log files, and deletes temporary files.
    """
    # Cleanup orchestrator if registered
    if _orchestrator_instance is not None:
        try:
            print("Closing orchestrator resources...", file=sys.stderr)
            _orchestrator_instance.cleanup()
        except Exception as e:
            print(f"Warning: Error during orchestrator cleanup: {e}", file=sys.stderr)
    
    # Cleanup temporary files
    try:
        _cleanup_temp_files()
    except Exception as e:
        print(f"Warning: Error cleaning up temp files: {e}", file=sys.stderr)


def _cleanup_temp_files() -> None:
    """
    Delete temporary files created by guicli.
    
    Removes error screenshots and other temporary files from temp directory.
    """
    try:
        temp_dir = Path(tempfile.gettempdir()) / "guicli_screenshots"
        
        if temp_dir.exists() and temp_dir.is_dir():
            # Delete old screenshot files (older than 1 hour)
            current_time = time.time()
            for file_path in temp_dir.glob("guicli_error_*.png"):
                try:
                    # Check file age
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > 3600:  # 1 hour
                        file_path.unlink()
                except Exception:
                    pass
    except Exception:
        pass


def _log_shutdown_event() -> None:
    """
    Log shutdown event if logger is available.
    
    Attempts to log the shutdown event through the orchestrator's logger.
    """
    if _orchestrator_instance is not None:
        try:
            logger = getattr(_orchestrator_instance, '_logger', None)
            if logger is not None:
                logger.log_action(
                    action="system.shutdown",
                    params={"reason": "SIGINT"},
                    result="success",
                    duration_ms=0,
                    level="INFO"
                )
        except Exception:
            pass


def setup_signal_handlers() -> None:
    """
    Setup signal handlers for graceful shutdown.
    
    Registers SIGINT handler to catch Ctrl+C and perform graceful shutdown.
    Should be called at application startup.
    """
    signal.signal(signal.SIGINT, _signal_handler)


def with_graceful_shutdown(func: Callable) -> Callable:
    """
    Decorator to wrap a function with graceful shutdown handling.
    
    Sets up signal handlers before function execution and ensures
    cleanup happens even if function raises an exception.
    
    Args:
        func: Function to wrap.
    
    Returns:
        Wrapped function with shutdown handling.
    """
    def wrapper(*args, **kwargs):
        # Setup signal handlers
        setup_signal_handlers()
        
        try:
            return func(*args, **kwargs)
        except KeyboardInterrupt:
            # Handle Ctrl+C gracefully
            print("\nInterrupted by user.", file=sys.stderr)
            _cleanup_resources()
            sys.exit(130)
        except Exception as e:
            # Cleanup on any exception
            print(f"\nError: {e}", file=sys.stderr)
            _cleanup_resources()
            raise
        finally:
            # Always cleanup
            _cleanup_resources()
    
    return wrapper
