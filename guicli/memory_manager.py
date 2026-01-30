"""
Memory management module for guicli.

Provides memory profiling, monitoring, and cleanup utilities to prevent
memory leaks during long-running scripts.
"""

import gc
import os
import sys
import warnings
from typing import Optional, Dict, Any
from dataclasses import dataclass


# Try to import psutil for detailed memory monitoring
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    warnings.warn(
        "psutil not installed. Memory monitoring will use basic fallback. "
        "Install with: pip install psutil",
        ImportWarning
    )


@dataclass
class MemorySnapshot:
    """Snapshot of memory usage at a point in time."""
    
    rss_mb: float  # Resident Set Size in MB
    vms_mb: float  # Virtual Memory Size in MB
    percent: float  # Memory usage as percentage of total
    timestamp: float  # Unix timestamp
    
    def __str__(self) -> str:
        return f"RSS: {self.rss_mb:.1f}MB, VMS: {self.vms_mb:.1f}MB, {self.percent:.1f}%"


class MemoryManager:
    """
    Manager for memory profiling and monitoring.
    
    Tracks memory usage, detects leaks, and provides cleanup utilities.
    """
    
    # Memory threshold: warn if usage exceeds this percentage
    DEFAULT_MEMORY_THRESHOLD_PERCENT = 80.0
    
    # Memory growth threshold: warn if growth exceeds this factor
    DEFAULT_GROWTH_THRESHOLD_FACTOR = 1.5
    
    def __init__(
        self,
        threshold_percent: float = DEFAULT_MEMORY_THRESHOLD_PERCENT,
        growth_threshold: float = DEFAULT_GROWTH_THRESHOLD_FACTOR,
        enable_profiling: bool = True
    ):
        """
        Initialize MemoryManager.
        
        Args:
            threshold_percent: Warn if memory usage exceeds this percentage.
            growth_threshold: Warn if memory grows by this factor.
            enable_profiling: Whether to enable memory profiling.
        """
        self._threshold_percent = threshold_percent
        self._growth_threshold = growth_threshold
        self._enable_profiling = enable_profiling
        
        # Track memory snapshots
        self._baseline_snapshot: Optional[MemorySnapshot] = None
        self._last_snapshot: Optional[MemorySnapshot] = None
        
        # Cache for cleanup
        self._screenshot_cache: Dict[str, Any] = {}
        
        # Get process handle if psutil available
        if HAS_PSUTIL:
            self._process = psutil.Process(os.getpid())
        else:
            self._process = None
    
    def take_snapshot(self) -> MemorySnapshot:
        """
        Take a snapshot of current memory usage.
        
        Returns:
            MemorySnapshot with current memory metrics.
        """
        import time
        
        if HAS_PSUTIL and self._process:
            # Use psutil for accurate memory info
            mem_info = self._process.memory_info()
            mem_percent = self._process.memory_percent()
            
            snapshot = MemorySnapshot(
                rss_mb=mem_info.rss / (1024 * 1024),
                vms_mb=mem_info.vms / (1024 * 1024),
                percent=mem_percent,
                timestamp=time.time()
            )
        else:
            # Fallback: use basic resource module (Unix only)
            try:
                import resource
                usage = resource.getrusage(resource.RUSAGE_SELF)
                # ru_maxrss is in KB on Linux, bytes on macOS
                if sys.platform == 'darwin':
                    rss_mb = usage.ru_maxrss / (1024 * 1024)
                else:
                    rss_mb = usage.ru_maxrss / 1024
                
                snapshot = MemorySnapshot(
                    rss_mb=rss_mb,
                    vms_mb=0.0,  # Not available
                    percent=0.0,  # Not available
                    timestamp=time.time()
                )
            except (ImportError, AttributeError):
                # Last resort: return zero snapshot
                snapshot = MemorySnapshot(
                    rss_mb=0.0,
                    vms_mb=0.0,
                    percent=0.0,
                    timestamp=time.time()
                )
        
        self._last_snapshot = snapshot
        return snapshot
    
    def set_baseline(self) -> MemorySnapshot:
        """
        Set baseline memory snapshot for comparison.
        
        Should be called at the start of script execution.
        
        Returns:
            Baseline MemorySnapshot.
        """
        self._baseline_snapshot = self.take_snapshot()
        return self._baseline_snapshot
    
    def check_memory_usage(self, warn: bool = True) -> Dict[str, Any]:
        """
        Check current memory usage and compare to baseline.
        
        Args:
            warn: Whether to print warnings if thresholds exceeded.
        
        Returns:
            Dictionary with memory metrics and warnings.
        """
        current = self.take_snapshot()
        
        result = {
            "current": current,
            "baseline": self._baseline_snapshot,
            "warnings": []
        }
        
        # Check absolute memory threshold
        if current.percent > 0 and current.percent > self._threshold_percent:
            warning = (
                f"Memory usage high: {current.percent:.1f}% "
                f"(threshold: {self._threshold_percent:.1f}%)"
            )
            result["warnings"].append(warning)
            if warn:
                warnings.warn(warning, ResourceWarning)
        
        # Check memory growth if baseline exists
        if self._baseline_snapshot and self._baseline_snapshot.rss_mb > 0:
            growth_factor = current.rss_mb / self._baseline_snapshot.rss_mb
            result["growth_factor"] = growth_factor
            
            if growth_factor > self._growth_threshold:
                warning = (
                    f"Memory growth detected: {growth_factor:.2f}x "
                    f"(baseline: {self._baseline_snapshot.rss_mb:.1f}MB, "
                    f"current: {current.rss_mb:.1f}MB, "
                    f"threshold: {self._growth_threshold:.2f}x)"
                )
                result["warnings"].append(warning)
                if warn:
                    warnings.warn(warning, ResourceWarning)
        
        return result
    
    def cleanup_caches(self) -> None:
        """
        Clear internal caches to free memory.
        
        Clears screenshot cache and forces garbage collection.
        """
        # Clear screenshot cache
        self._screenshot_cache.clear()
        
        # Force garbage collection
        gc.collect()
    
    def get_cache_size(self) -> int:
        """
        Get size of screenshot cache.
        
        Returns:
            Number of items in cache.
        """
        return len(self._screenshot_cache)
    
    def cache_screenshot(self, key: str, screenshot: Any) -> None:
        """
        Cache a screenshot for reuse.
        
        Args:
            key: Cache key (e.g., timestamp or action ID).
            screenshot: Screenshot data to cache.
        """
        self._screenshot_cache[key] = screenshot
    
    def get_cached_screenshot(self, key: str) -> Optional[Any]:
        """
        Get cached screenshot.
        
        Args:
            key: Cache key.
        
        Returns:
            Cached screenshot or None if not found.
        """
        return self._screenshot_cache.get(key)
    
    def clear_screenshot_cache(self) -> None:
        """Clear screenshot cache."""
        self._screenshot_cache.clear()
    
    def get_memory_info(self) -> Dict[str, Any]:
        """
        Get detailed memory information.
        
        Returns:
            Dictionary with memory metrics.
        """
        current = self.take_snapshot()
        
        info = {
            "current_rss_mb": current.rss_mb,
            "current_vms_mb": current.vms_mb,
            "current_percent": current.percent,
        }
        
        if self._baseline_snapshot:
            info["baseline_rss_mb"] = self._baseline_snapshot.rss_mb
            info["growth_mb"] = current.rss_mb - self._baseline_snapshot.rss_mb
            if self._baseline_snapshot.rss_mb > 0:
                info["growth_factor"] = current.rss_mb / self._baseline_snapshot.rss_mb
        
        info["cache_size"] = len(self._screenshot_cache)
        
        return info


def get_memory_manager() -> MemoryManager:
    """
    Get or create global MemoryManager instance.
    
    Returns:
        Global MemoryManager instance.
    """
    global _memory_manager_instance
    
    if '_memory_manager_instance' not in globals():
        _memory_manager_instance = MemoryManager()
    
    return _memory_manager_instance
