"""
Unit tests for memory management module.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import time

from guicli.memory_manager import MemoryManager, MemorySnapshot


class TestMemorySnapshot:
    """Tests for MemorySnapshot dataclass."""
    
    def test_memory_snapshot_creation(self):
        """Test creating a memory snapshot."""
        snapshot = MemorySnapshot(
            rss_mb=100.5,
            vms_mb=200.3,
            percent=25.5,
            timestamp=time.time()
        )
        
        assert snapshot.rss_mb == 100.5
        assert snapshot.vms_mb == 200.3
        assert snapshot.percent == 25.5
        assert snapshot.timestamp > 0
    
    def test_memory_snapshot_str(self):
        """Test string representation of memory snapshot."""
        snapshot = MemorySnapshot(
            rss_mb=100.5,
            vms_mb=200.3,
            percent=25.5,
            timestamp=time.time()
        )
        
        str_repr = str(snapshot)
        assert "100.5MB" in str_repr
        assert "200.3MB" in str_repr
        assert "25.5%" in str_repr


class TestMemoryManager:
    """Tests for MemoryManager class."""
    
    def test_initialization(self):
        """Test MemoryManager initialization."""
        manager = MemoryManager()
        
        assert manager._threshold_percent == MemoryManager.DEFAULT_MEMORY_THRESHOLD_PERCENT
        assert manager._growth_threshold == MemoryManager.DEFAULT_GROWTH_THRESHOLD_FACTOR
        assert manager._enable_profiling is True
        assert manager._baseline_snapshot is None
        assert manager._last_snapshot is None
    
    def test_initialization_with_custom_values(self):
        """Test MemoryManager initialization with custom values."""
        manager = MemoryManager(
            threshold_percent=90.0,
            growth_threshold=2.0,
            enable_profiling=False
        )
        
        assert manager._threshold_percent == 90.0
        assert manager._growth_threshold == 2.0
        assert manager._enable_profiling is False
    
    def test_take_snapshot(self):
        """Test taking a memory snapshot."""
        manager = MemoryManager()
        snapshot = manager.take_snapshot()
        
        assert isinstance(snapshot, MemorySnapshot)
        assert snapshot.rss_mb >= 0
        assert snapshot.timestamp > 0
    
    def test_set_baseline(self):
        """Test setting baseline memory snapshot."""
        manager = MemoryManager()
        baseline = manager.set_baseline()
        
        assert isinstance(baseline, MemorySnapshot)
        assert manager._baseline_snapshot is baseline
        assert baseline.rss_mb >= 0
    
    def test_check_memory_usage_without_baseline(self):
        """Test checking memory usage without baseline."""
        manager = MemoryManager()
        result = manager.check_memory_usage(warn=False)
        
        assert "current" in result
        assert "baseline" in result
        assert "warnings" in result
        assert isinstance(result["current"], MemorySnapshot)
        assert result["baseline"] is None
    
    def test_check_memory_usage_with_baseline(self):
        """Test checking memory usage with baseline."""
        manager = MemoryManager()
        manager.set_baseline()
        
        result = manager.check_memory_usage(warn=False)
        
        assert "current" in result
        assert "baseline" in result
        assert "warnings" in result
        assert result["baseline"] is not None
        # growth_factor only present if baseline.rss_mb > 0
        if result["baseline"].rss_mb > 0:
            assert "growth_factor" in result
    
    @patch('guicli.memory_manager.warnings.warn')
    def test_check_memory_usage_high_threshold_warning(self, mock_warn):
        """Test warning when memory usage exceeds threshold."""
        manager = MemoryManager(threshold_percent=1.0)  # Very low threshold
        
        # Mock psutil to return high memory usage
        if manager._process:
            with patch.object(manager._process, 'memory_percent', return_value=50.0):
                result = manager.check_memory_usage(warn=True)
                
                # Should have warning
                assert len(result["warnings"]) > 0
                assert "Memory usage high" in result["warnings"][0]
    
    def test_cleanup_caches(self):
        """Test cleaning up caches."""
        manager = MemoryManager()
        
        # Add some items to cache
        manager.cache_screenshot("key1", "data1")
        manager.cache_screenshot("key2", "data2")
        assert manager.get_cache_size() == 2
        
        # Cleanup
        manager.cleanup_caches()
        
        # Cache should be empty
        assert manager.get_cache_size() == 0
    
    def test_cache_screenshot(self):
        """Test caching screenshots."""
        manager = MemoryManager()
        
        manager.cache_screenshot("test_key", "test_data")
        
        assert manager.get_cache_size() == 1
        assert manager.get_cached_screenshot("test_key") == "test_data"
    
    def test_get_cached_screenshot_not_found(self):
        """Test getting non-existent cached screenshot."""
        manager = MemoryManager()
        
        result = manager.get_cached_screenshot("nonexistent")
        
        assert result is None
    
    def test_clear_screenshot_cache(self):
        """Test clearing screenshot cache."""
        manager = MemoryManager()
        
        manager.cache_screenshot("key1", "data1")
        manager.cache_screenshot("key2", "data2")
        assert manager.get_cache_size() == 2
        
        manager.clear_screenshot_cache()
        
        assert manager.get_cache_size() == 0
    
    def test_get_memory_info(self):
        """Test getting memory information."""
        manager = MemoryManager()
        manager.set_baseline()
        
        info = manager.get_memory_info()
        
        assert "current_rss_mb" in info
        assert "current_vms_mb" in info
        assert "current_percent" in info
        assert "baseline_rss_mb" in info
        assert "growth_mb" in info
        assert "cache_size" in info
    
    def test_get_memory_info_without_baseline(self):
        """Test getting memory info without baseline."""
        manager = MemoryManager()
        
        info = manager.get_memory_info()
        
        assert "current_rss_mb" in info
        assert "baseline_rss_mb" not in info
        assert "cache_size" in info
