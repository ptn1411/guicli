"""
Unit tests for logger file rotation.
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch

from guicli.logger import Logger


class TestLoggerRotation:
    """Tests for log file rotation functionality."""
    
    def test_logger_initialization_with_max_log_size(self):
        """Test logger initialization with custom max log size."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=1024  # 1KB for testing
            )
            
            assert logger._max_log_size == 1024
            logger.close()
    
    def test_log_rotation_when_size_exceeds_threshold(self):
        """Test that log file is rotated when size exceeds threshold."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            old_log_path = Path(tmpdir) / "test.log.old"
            
            # Create logger with small max size
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=500  # Small for testing
            )
            
            # Write enough logs to exceed threshold
            for i in range(30):
                logger.log_action(
                    action="test.action",
                    params={"iteration": i, "data": "x" * 50},
                    result="success",
                    duration_ms=10
                )
            
            # Close logger before checking files
            logger.close()
            
            # Check that rotation occurred
            # The old file should exist
            assert old_log_path.exists(), "Old log file should exist after rotation"
            
            # The new file should exist
            assert log_path.exists(), "New log file should exist"
    
    def test_log_rotation_overwrites_old_file(self):
        """Test that rotation overwrites existing .old file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            old_log_path = Path(tmpdir) / "test.log.old"
            
            # Create an existing .old file
            old_log_path.write_text("old content")
            old_size = old_log_path.stat().st_size
            
            # Create logger and trigger rotation
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=100
            )
            
            # Write enough to trigger rotation
            for i in range(20):
                logger.log_action(
                    action="test.action",
                    params={"iteration": i, "data": "x" * 50},
                    result="success",
                    duration_ms=10
                )
            
            # Old file should be replaced
            assert old_log_path.exists()
            new_old_size = old_log_path.stat().st_size
            assert new_old_size != old_size, "Old file should be replaced"
            
            logger.close()
    
    def test_no_rotation_when_below_threshold(self):
        """Test that no rotation occurs when file size is below threshold."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            old_log_path = Path(tmpdir) / "test.log.old"
            
            # Create logger with large max size
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=10 * 1024 * 1024  # 10MB
            )
            
            # Write a few logs
            for i in range(5):
                logger.log_action(
                    action="test.action",
                    params={"iteration": i},
                    result="success",
                    duration_ms=10
                )
            
            # Old file should not exist
            assert not old_log_path.exists(), "Old log file should not exist"
            
            # Main file should exist
            assert log_path.exists()
            
            logger.close()
    
    def test_rotation_logs_rotation_event(self):
        """Test that rotation event is logged."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=100
            )
            
            # Write enough to trigger rotation
            for i in range(20):
                logger.log_action(
                    action="test.action",
                    params={"iteration": i, "data": "x" * 50},
                    result="success",
                    duration_ms=10
                )
            
            # Read new log file and check for rotation event
            log_content = log_path.read_text()
            assert "log.rotated" in log_content, "Rotation event should be logged"
            
            logger.close()
    
    def test_rotation_handles_errors_gracefully(self):
        """Test that rotation errors are handled gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            
            logger = Logger(
                console=False,
                file_path=str(log_path),
                max_log_size=100
            )
            
            # Mock shutil.move to raise an exception
            with patch('guicli.logger.shutil.move', side_effect=Exception("Move failed")):
                # Write logs - should not crash even if rotation fails
                for i in range(20):
                    logger.log_action(
                        action="test.action",
                        params={"iteration": i, "data": "x" * 50},
                        result="success",
                        duration_ms=10
                    )
            
            # Logger should still be functional
            logger.log_action(
                action="test.final",
                params={},
                result="success",
                duration_ms=10
            )
            
            logger.close()
