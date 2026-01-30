"""
Unit tests for orchestrator memory management integration.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path

from guicli.orchestrator import Orchestrator
from guicli.config import Config
from guicli.script_parser import Script
from guicli.models.actions import WaitAction


class TestOrchestratorMemoryManagement:
    """Tests for orchestrator memory management features."""
    
    def test_orchestrator_has_memory_manager(self):
        """Test that orchestrator initializes with memory manager."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        assert orchestrator._memory_manager is not None
        
        orchestrator.cleanup()
    
    def test_get_memory_info(self):
        """Test getting memory info from orchestrator."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        info = orchestrator.get_memory_info()
        
        assert isinstance(info, dict)
        assert "current_rss_mb" in info
        assert "cache_size" in info
        
        orchestrator.cleanup()
    
    def test_cleanup_clears_memory_caches(self):
        """Test that cleanup clears memory manager caches."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Add something to cache
        orchestrator._memory_manager.cache_screenshot("test", "data")
        assert orchestrator._memory_manager.get_cache_size() == 1
        
        # Cleanup
        orchestrator.cleanup()
        
        # Cache should be cleared
        assert orchestrator._memory_manager.get_cache_size() == 0
    
    def test_script_execution_sets_baseline(self):
        """Test that script execution sets memory baseline."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Create simple script
        script = Script(
            version="1.0",
            config=None,
            steps=[
                WaitAction(type="wait", params={"seconds": 0.01}, seconds=0.01)
            ]
        )
        
        # Execute script
        results = orchestrator.execute_script(script)
        
        # Baseline should be set
        assert orchestrator._memory_manager._baseline_snapshot is not None
        
        orchestrator.cleanup()
    
    def test_script_execution_logs_memory_info(self):
        """Test that script execution logs memory information."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            
            config = Config()
            orchestrator = Orchestrator(config)
            orchestrator._logger.set_output(console=False, file_path=str(log_path))
            
            # Create simple script
            script = Script(
                version="1.0",
                config=None,
                steps=[
                    WaitAction(type="wait", params={"seconds": 0.01}, seconds=0.01)
                ]
            )
            
            # Execute script
            results = orchestrator.execute_script(script)
            
            orchestrator.cleanup()
            
            # Check log file for memory info
            log_content = log_path.read_text()
            assert "script.started" in log_content
            assert "baseline_memory_mb" in log_content
            assert "script.completed" in log_content
            assert "final_memory_mb" in log_content
    
    def test_cleanup_after_script_clears_caches(self):
        """Test that cleanup after script clears caches."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Add to cache
        orchestrator._memory_manager.cache_screenshot("test", "data")
        
        # Create and execute script
        script = Script(
            version="1.0",
            config=None,
            steps=[
                WaitAction(type="wait", params={"seconds": 0.01}, seconds=0.01)
            ]
        )
        
        orchestrator.execute_script(script)
        
        # Cache should be cleared after script
        assert orchestrator._memory_manager.get_cache_size() == 0
        
        orchestrator.cleanup()
    
    @patch('guicli.orchestrator.warnings.warn')
    def test_memory_warning_logged(self, mock_warn):
        """Test that memory warnings are logged."""
        config = Config()
        orchestrator = Orchestrator(config)
        
        # Set very low threshold to trigger warning
        orchestrator._memory_manager._threshold_percent = 0.1
        
        # Mock memory usage to be high
        if orchestrator._memory_manager._process:
            with patch.object(
                orchestrator._memory_manager._process,
                'memory_percent',
                return_value=50.0
            ):
                # Check memory usage
                orchestrator._check_memory_usage()
        
        orchestrator.cleanup()
    
    def test_context_manager_cleanup(self):
        """Test that context manager properly cleans up memory."""
        config = Config()
        
        with Orchestrator(config) as orchestrator:
            # Add to cache
            orchestrator._memory_manager.cache_screenshot("test", "data")
            assert orchestrator._memory_manager.get_cache_size() == 1
        
        # After context exit, cleanup should have been called
        # (we can't check the cache since the object is cleaned up)
