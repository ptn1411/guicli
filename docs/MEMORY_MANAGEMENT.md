# Memory Management in guicli

## Overview

guicli includes comprehensive memory management features to prevent memory leaks and ensure stable operation during long-running automation scripts. The memory management system includes:

1. **Memory Profiling**: Track memory usage throughout script execution
2. **Automatic Cleanup**: Clear caches and close connections after each script
3. **Log File Rotation**: Automatically rotate log files when they exceed 100MB
4. **Memory Monitoring**: Warn when memory usage exceeds configurable thresholds

## Features

### 1. Memory Profiling

The `MemoryManager` class tracks memory usage and provides detailed metrics:

```python
from guicli.orchestrator import Orchestrator
from guicli.config import Config

orchestrator = Orchestrator(Config())

# Get current memory info
memory_info = orchestrator.get_memory_info()
print(f"Current RSS: {memory_info['current_rss_mb']:.1f}MB")
print(f"Cache size: {memory_info['cache_size']} items")
```

### 2. Automatic Cleanup After Scripts

After each script execution, guicli automatically:
- Clears screenshot caches
- Closes web browser connections
- Forces garbage collection
- Logs memory usage statistics

This happens automatically - no user action required.

### 3. Log File Rotation

Log files are automatically rotated when they exceed 100MB:

```python
from guicli.logger import Logger

# Logger with custom rotation threshold
logger = Logger(
    file_path="~/.guicli/logs/automation.log",
    max_log_size=50 * 1024 * 1024  # 50MB threshold
)
```

When rotation occurs:
- Current log file is renamed to `.log.old`
- New log file is created
- Rotation event is logged

### 4. Memory Monitoring

During script execution, memory usage is checked periodically (every 10 steps):

```python
# Memory warnings are logged automatically
# Default thresholds:
# - Warn if memory usage > 80% of system memory
# - Warn if memory grows > 1.5x baseline
```

## Configuration

### Memory Thresholds

You can customize memory monitoring thresholds:

```python
from guicli.memory_manager import MemoryManager

memory_manager = MemoryManager(
    threshold_percent=90.0,      # Warn at 90% memory usage
    growth_threshold=2.0,        # Warn at 2x growth
    enable_profiling=True
)
```

### Log Rotation

Configure log rotation in the Logger:

```python
from guicli.logger import Logger

logger = Logger(
    file_path="automation.log",
    max_log_size=100 * 1024 * 1024  # 100MB (default)
)
```

## Memory Usage Logs

Memory information is automatically logged during script execution:

```json
{
  "timestamp": "2024-01-15T10:30:00.000Z",
  "level": "INFO",
  "action": "script.started",
  "params": {"total_steps": 100},
  "result": "success",
  "metadata": {
    "baseline_memory_mb": 45.2
  }
}
```

```json
{
  "timestamp": "2024-01-15T10:35:00.000Z",
  "level": "INFO",
  "action": "script.completed",
  "params": {"total_steps": 100, "executed_steps": 100},
  "result": "success",
  "metadata": {
    "final_memory_mb": 52.1,
    "memory_growth_mb": 6.9,
    "memory_warnings": []
  }
}
```

## Memory Warnings

If memory usage exceeds thresholds, warnings are logged:

```json
{
  "timestamp": "2024-01-15T10:32:00.000Z",
  "level": "WARNING",
  "action": "memory.warning",
  "params": {},
  "result": "warning",
  "metadata": {
    "memory_info": {
      "current_rss_mb": 850.5,
      "baseline_rss_mb": 45.2,
      "growth_factor": 18.8
    },
    "warning": "Memory growth detected: 18.80x (baseline: 45.2MB, current: 850.5MB, threshold: 1.50x)"
  }
}
```

## Best Practices

### For Long-Running Scripts

1. **Monitor logs**: Check for memory warnings in your logs
2. **Break into smaller scripts**: Split very long scripts into multiple smaller ones
3. **Use cleanup**: Ensure proper cleanup with context managers:

```python
with Orchestrator(config) as orchestrator:
    results = orchestrator.execute_script(script)
# Cleanup happens automatically
```

### For High-Volume Automation

1. **Rotate logs frequently**: Use smaller log rotation thresholds
2. **Monitor memory**: Set up alerts for memory warnings
3. **Test memory usage**: Run test scripts to establish baseline memory usage

## Optional: Enhanced Memory Monitoring

For more detailed memory monitoring, install psutil:

```bash
pip install guicli[memory]
# or
pip install psutil
```

With psutil installed, you get:
- More accurate memory measurements
- Memory percentage of total system memory
- Virtual memory size tracking
- Better cross-platform support

Without psutil, guicli falls back to basic memory monitoring using the `resource` module (Unix) or minimal tracking (Windows).

## Troubleshooting

### High Memory Usage

If you see memory warnings:

1. **Check script length**: Very long scripts may accumulate memory
2. **Check for leaks**: Look for patterns in memory growth
3. **Reduce cache**: Clear caches more frequently
4. **Close browsers**: Ensure web adapters are properly closed

### Log File Growth

If log files grow too quickly:

1. **Reduce log verbosity**: Use `--no-log-text` to redact text
2. **Lower rotation threshold**: Set smaller `max_log_size`
3. **Disable file logging**: Use console-only logging for testing

### Memory Monitoring Not Working

If memory monitoring shows 0.0MB:

1. **Install psutil**: `pip install psutil` for better monitoring
2. **Check platform**: Some platforms have limited memory APIs
3. **Check permissions**: Ensure process can read memory info

## Implementation Details

### Memory Manager

The `MemoryManager` class provides:
- `take_snapshot()`: Capture current memory usage
- `set_baseline()`: Set baseline for comparison
- `check_memory_usage()`: Check and warn about memory usage
- `cleanup_caches()`: Clear caches and force GC
- `get_memory_info()`: Get detailed memory metrics

### Integration with Orchestrator

The orchestrator automatically:
1. Sets memory baseline at script start
2. Checks memory every 10 steps
3. Cleans up after script completion
4. Logs memory metrics

### Log Rotation

The logger checks file size before each write and rotates if needed:
1. Close current log file
2. Rename to `.log.old` (overwrite if exists)
3. Open new log file
4. Log rotation event

## Performance Impact

Memory management has minimal performance impact:
- Memory snapshots: <1ms per snapshot
- Cache cleanup: <10ms per cleanup
- Log rotation: <50ms per rotation
- Overall overhead: <0.1% for typical scripts

## Requirements

- **Minimum**: Python 3.8+ (basic memory monitoring)
- **Recommended**: Python 3.8+ with psutil (enhanced monitoring)
- **Platforms**: Windows, macOS, Linux (all supported)
