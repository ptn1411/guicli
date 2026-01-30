"""
Unit tests for the Humanizer module.
"""

import pytest
from guicli.humanizer import Humanizer


class TestHumanizer:
    """Test suite for Humanizer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.humanizer = Humanizer()
    
    def test_humanize_click_applies_jitter(self):
        """Test that humanize_click applies jitter within expected range."""
        x, y = 100, 200
        jitter = 5
        
        new_x, new_y = self.humanizer.humanize_click(x, y, jitter)
        
        # Check that coordinates are within jitter range
        assert x - jitter <= new_x <= x + jitter
        assert y - jitter <= new_y <= y + jitter
    
    def test_humanize_click_zero_jitter(self):
        """Test that zero jitter returns exact coordinates."""
        x, y = 100, 200
        
        new_x, new_y = self.humanizer.humanize_click(x, y, jitter=0)
        
        assert new_x == x
        assert new_y == y
    
    def test_humanize_move_returns_path(self):
        """Test that humanize_move returns a list of coordinates."""
        start = (0, 0)
        end = (100, 100)
        
        path = self.humanizer.humanize_move(start, end)
        
        # Should return a list of tuples
        assert isinstance(path, list)
        assert len(path) > 0
        assert all(isinstance(point, tuple) and len(point) == 2 for point in path)
    
    def test_humanize_move_starts_and_ends_correctly(self):
        """Test that path starts at start and ends near end (with jitter)."""
        start = (0, 0)
        end = (100, 100)
        jitter = 2
        
        path = self.humanizer.humanize_move(start, end, jitter=jitter)
        
        # First point should be start
        assert path[0] == start
        
        # Last point should be near end (within jitter range)
        last_x, last_y = path[-1]
        assert end[0] - jitter <= last_x <= end[0] + jitter
        assert end[1] - jitter <= last_y <= end[1] + jitter
    
    def test_humanize_move_speed_affects_steps(self):
        """Test that higher speed results in fewer steps."""
        start = (0, 0)
        end = (200, 200)
        
        path_slow = self.humanizer.humanize_move(start, end, speed=0.5)
        path_fast = self.humanizer.humanize_move(start, end, speed=2.0)
        
        # Faster speed should result in fewer steps
        assert len(path_fast) < len(path_slow)
    
    def test_humanize_typing_returns_char_delay_pairs(self):
        """Test that humanize_typing returns list of (char, delay) tuples."""
        text = "Hello"
        
        result = self.humanizer.humanize_typing(text)
        
        assert isinstance(result, list)
        assert len(result) == len(text)
        assert all(isinstance(item, tuple) and len(item) == 2 for item in result)
        
        # Check characters match
        chars = [item[0] for item in result]
        assert ''.join(chars) == text
    
    def test_humanize_typing_delays_in_range(self):
        """Test that typing delays are within specified range."""
        text = "abc"
        delay_min = 0.05
        delay_max = 0.2
        
        result = self.humanizer.humanize_typing(text, delay_min, delay_max)
        
        for char, delay in result:
            # For regular characters, delay should be in base range
            # (punctuation and spaces have multipliers, so we skip those)
            if char not in '.!?,;: ':
                assert delay_min <= delay <= delay_max
    
    def test_humanize_typing_punctuation_longer_delay(self):
        """Test that punctuation gets longer delays."""
        text = "a.b"
        delay_min = 0.05
        delay_max = 0.2
        
        result = self.humanizer.humanize_typing(text, delay_min, delay_max)
        
        # Get delays
        delay_a = result[0][1]
        delay_period = result[1][1]
        delay_b = result[2][1]
        
        # Period should have longer delay (1.5x to 2.5x base)
        # This is probabilistic, but period delay should be > max base delay
        assert delay_period > delay_max
    
    def test_humanize_typing_space_shorter_delay(self):
        """Test that spaces get shorter delays on average."""
        text = "a b"
        delay_min = 0.1
        delay_max = 0.2
        
        # Run multiple times to check average behavior
        space_delays = []
        regular_delays = []
        
        for _ in range(20):
            result = self.humanizer.humanize_typing(text, delay_min, delay_max)
            regular_delays.append(result[0][1])  # 'a'
            space_delays.append(result[1][1])    # ' '
        
        # Average space delay should be less than average regular delay
        avg_space = sum(space_delays) / len(space_delays)
        avg_regular = sum(regular_delays) / len(regular_delays)
        
        assert avg_space < avg_regular
    
    def test_random_sleep_executes(self):
        """Test that random_sleep executes without error."""
        import time
        
        start = time.time()
        self.humanizer.random_sleep(0.01, 0.02)
        elapsed = time.time() - start
        
        # Should sleep at least min_sec
        assert elapsed >= 0.01
        # Should not sleep more than max_sec + small overhead
        assert elapsed < 0.05
