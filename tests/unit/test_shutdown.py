"""
Unit tests for graceful shutdown utilities.
"""

import pytest
import signal
import time
from unittest.mock import Mock, patch, MagicMock
from guicli.utils.shutdown import (
    is_shutdown_requested,
    request_shutdown,
    register_orchestrator,
    unregister_orchestrator,
    setup_signal_handlers,
    _cleanup_resources,
    _cleanup_temp_files,
)


class TestShutdownFlag:
    """Tests for shutdown flag management."""
    
    def test_shutdown_flag_initially_false(self):
        """Test that shutdown flag is initially False."""
        # Reset flag by importing fresh
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._shutdown_requested = False
        
        assert not is_shutdown_requested()
    
    def test_request_shutdown_sets_flag(self):
        """Test that request_shutdown sets the flag to True."""
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._shutdown_requested = False
        
        request_shutdown()
        assert is_shutdown_requested()
        
        # Reset for other tests
        shutdown_module._shutdown_requested = False
    
    def test_shutdown_flag_thread_safe(self):
        """Test that shutdown flag operations are thread-safe."""
        import threading
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._shutdown_requested = False
        
        results = []
        
        def check_and_set():
            for _ in range(100):
                if not is_shutdown_requested():
                    request_shutdown()
                results.append(is_shutdown_requested())
        
        threads = [threading.Thread(target=check_and_set) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        # All results should be True after first set
        assert all(results)
        
        # Reset
        shutdown_module._shutdown_requested = False


class TestOrchestratorRegistration:
    """Tests for orchestrator registration."""
    
    def test_register_orchestrator(self):
        """Test registering an orchestrator instance."""
        mock_orchestrator = Mock()
        register_orchestrator(mock_orchestrator)
        
        import guicli.utils.shutdown as shutdown_module
        assert shutdown_module._orchestrator_instance is mock_orchestrator
        
        # Cleanup
        unregister_orchestrator()
    
    def test_unregister_orchestrator(self):
        """Test unregistering an orchestrator instance."""
        mock_orchestrator = Mock()
        register_orchestrator(mock_orchestrator)
        
        unregister_orchestrator()
        
        import guicli.utils.shutdown as shutdown_module
        assert shutdown_module._orchestrator_instance is None
    
    def test_register_replaces_previous(self):
        """Test that registering a new orchestrator replaces the previous one."""
        mock_orchestrator1 = Mock()
        mock_orchestrator2 = Mock()
        
        register_orchestrator(mock_orchestrator1)
        register_orchestrator(mock_orchestrator2)
        
        import guicli.utils.shutdown as shutdown_module
        assert shutdown_module._orchestrator_instance is mock_orchestrator2
        
        # Cleanup
        unregister_orchestrator()


class TestSignalHandlers:
    """Tests for signal handler setup."""
    
    def test_setup_signal_handlers(self):
        """Test that signal handlers are registered."""
        with patch('signal.signal') as mock_signal:
            setup_signal_handlers()
            
            # Verify SIGINT handler was registered
            mock_signal.assert_called_once()
            call_args = mock_signal.call_args
            assert call_args[0][0] == signal.SIGINT
            assert callable(call_args[0][1])


class TestResourceCleanup:
    """Tests for resource cleanup functions."""
    
    def test_cleanup_resources_with_orchestrator(self):
        """Test that cleanup calls orchestrator.cleanup()."""
        mock_orchestrator = Mock()
        register_orchestrator(mock_orchestrator)
        
        _cleanup_resources()
        
        mock_orchestrator.cleanup.assert_called_once()
        
        # Cleanup
        unregister_orchestrator()
    
    def test_cleanup_resources_without_orchestrator(self):
        """Test that cleanup works when no orchestrator is registered."""
        unregister_orchestrator()
        
        # Should not raise exception
        _cleanup_resources()
    
    def test_cleanup_resources_handles_orchestrator_error(self):
        """Test that cleanup handles errors from orchestrator.cleanup()."""
        mock_orchestrator = Mock()
        mock_orchestrator.cleanup.side_effect = Exception("Cleanup error")
        register_orchestrator(mock_orchestrator)
        
        # Should not raise exception
        _cleanup_resources()
        
        # Cleanup
        unregister_orchestrator()
    
    @patch('guicli.utils.shutdown.Path')
    @patch('guicli.utils.shutdown.tempfile.gettempdir')
    def test_cleanup_temp_files(self, mock_gettempdir, mock_path_class):
        """Test that temporary files are cleaned up."""
        # Setup mock temp directory
        mock_temp_dir = MagicMock()
        mock_gettempdir.return_value = "/tmp"
        
        # Create mock path
        mock_path = MagicMock()
        mock_path_class.return_value = mock_path
        mock_path.__truediv__ = lambda self, other: mock_temp_dir
        mock_temp_dir.exists.return_value = True
        mock_temp_dir.is_dir.return_value = True
        
        # Create mock old file
        mock_old_file = MagicMock()
        mock_old_file.stat.return_value.st_mtime = time.time() - 7200  # 2 hours old
        
        # Create mock recent file
        mock_recent_file = MagicMock()
        mock_recent_file.stat.return_value.st_mtime = time.time() - 1800  # 30 minutes old
        
        mock_temp_dir.glob.return_value = [mock_old_file, mock_recent_file]
        
        _cleanup_temp_files()
        
        # Old file should be deleted
        mock_old_file.unlink.assert_called_once()
        
        # Recent file should not be deleted
        mock_recent_file.unlink.assert_not_called()
    
    @patch('guicli.utils.shutdown.Path')
    @patch('guicli.utils.shutdown.tempfile.gettempdir')
    def test_cleanup_temp_files_handles_errors(self, mock_gettempdir, mock_path_class):
        """Test that cleanup handles errors gracefully."""
        mock_gettempdir.return_value = "/tmp"
        mock_path = MagicMock()
        mock_path_class.return_value = mock_path
        mock_path.__truediv__ = lambda self, other: MagicMock(exists=lambda: False)
        
        # Should not raise exception
        _cleanup_temp_files()


class TestSignalHandlerBehavior:
    """Tests for signal handler behavior."""
    
    @patch('guicli.utils.shutdown._cleanup_resources')
    @patch('guicli.utils.shutdown._log_shutdown_event')
    @patch('sys.exit')
    def test_signal_handler_sets_flag_and_exits(self, mock_exit, mock_log, mock_cleanup):
        """Test that signal handler sets flag, cleans up, and exits with code 130."""
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._shutdown_requested = False
        
        # Call signal handler
        shutdown_module._signal_handler(signal.SIGINT, None)
        
        # Verify shutdown was requested
        assert is_shutdown_requested()
        
        # Verify cleanup was called
        mock_cleanup.assert_called_once()
        
        # Verify log was called
        mock_log.assert_called_once()
        
        # Verify exit with code 130
        mock_exit.assert_called_once_with(130)
        
        # Reset
        shutdown_module._shutdown_requested = False
    
    @patch('sys.exit')
    def test_signal_handler_force_exit_on_second_signal(self, mock_exit):
        """Test that second SIGINT forces immediate exit."""
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._shutdown_requested = True  # Already shutting down
        
        # Call signal handler again
        shutdown_module._signal_handler(signal.SIGINT, None)
        
        # Should force exit immediately (may be called multiple times due to cleanup)
        # Just verify it was called with 130
        assert mock_exit.called
        assert any(call[0][0] == 130 for call in mock_exit.call_args_list)
        
        # Reset
        shutdown_module._shutdown_requested = False


class TestLogShutdownEvent:
    """Tests for shutdown event logging."""
    
    def test_log_shutdown_event_with_logger(self):
        """Test that shutdown event is logged when logger is available."""
        mock_logger = Mock()
        mock_orchestrator = Mock()
        mock_orchestrator._logger = mock_logger
        
        register_orchestrator(mock_orchestrator)
        
        import guicli.utils.shutdown as shutdown_module
        shutdown_module._log_shutdown_event()
        
        # Verify log_action was called
        mock_logger.log_action.assert_called_once()
        call_args = mock_logger.log_action.call_args
        assert call_args[1]['action'] == 'system.shutdown'
        assert call_args[1]['params'] == {'reason': 'SIGINT'}
        
        # Cleanup
        unregister_orchestrator()
    
    def test_log_shutdown_event_without_logger(self):
        """Test that logging handles missing logger gracefully."""
        mock_orchestrator = Mock(spec=[])  # No _logger attribute
        register_orchestrator(mock_orchestrator)
        
        import guicli.utils.shutdown as shutdown_module
        
        # Should not raise exception
        shutdown_module._log_shutdown_event()
        
        # Cleanup
        unregister_orchestrator()
    
    def test_log_shutdown_event_without_orchestrator(self):
        """Test that logging handles missing orchestrator gracefully."""
        unregister_orchestrator()
        
        import guicli.utils.shutdown as shutdown_module
        
        # Should not raise exception
        shutdown_module._log_shutdown_event()


class TestGracefulShutdownDecorator:
    """Tests for with_graceful_shutdown decorator."""
    
    @patch('guicli.utils.shutdown.setup_signal_handlers')
    @patch('guicli.utils.shutdown._cleanup_resources')
    def test_decorator_sets_up_handlers(self, mock_cleanup, mock_setup):
        """Test that decorator sets up signal handlers."""
        from guicli.utils.shutdown import with_graceful_shutdown
        
        @with_graceful_shutdown
        def test_func():
            return "success"
        
        result = test_func()
        
        assert result == "success"
        mock_setup.assert_called_once()
        mock_cleanup.assert_called_once()
    
    @patch('guicli.utils.shutdown.setup_signal_handlers')
    @patch('guicli.utils.shutdown._cleanup_resources')
    def test_decorator_handles_keyboard_interrupt(self, mock_cleanup, mock_setup):
        """Test that decorator handles KeyboardInterrupt."""
        from guicli.utils.shutdown import with_graceful_shutdown
        
        @with_graceful_shutdown
        def test_func():
            raise KeyboardInterrupt()
        
        with pytest.raises(SystemExit) as exc_info:
            test_func()
        
        assert exc_info.value.code == 130
        mock_cleanup.assert_called()
    
    @patch('guicli.utils.shutdown.setup_signal_handlers')
    @patch('guicli.utils.shutdown._cleanup_resources')
    def test_decorator_cleans_up_on_exception(self, mock_cleanup, mock_setup):
        """Test that decorator cleans up on exception."""
        from guicli.utils.shutdown import with_graceful_shutdown
        
        @with_graceful_shutdown
        def test_func():
            raise ValueError("Test error")
        
        with pytest.raises(ValueError, match="Test error"):
            test_func()
        
        mock_cleanup.assert_called()
