"""
Unit tests for retry utilities.
"""

import pytest
import time
from guicli.utils.retry import retry_with_backoff, retry_operation


class TestRetryWithBackoff:
    """Tests for retry_with_backoff decorator."""
    
    def test_retry_succeeds_on_first_attempt(self):
        """Test that function succeeds on first attempt without retry."""
        call_count = 0
        
        @retry_with_backoff(retries=3, initial_delay=0.1)
        def succeeds_immediately():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = succeeds_immediately()
        assert result == "success"
        assert call_count == 1
    
    def test_retry_succeeds_after_failures(self):
        """Test that function retries and eventually succeeds."""
        call_count = 0
        
        @retry_with_backoff(retries=3, initial_delay=0.1)
        def succeeds_on_third_attempt():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Not yet")
            return "success"
        
        result = succeeds_on_third_attempt()
        assert result == "success"
        assert call_count == 3
    
    def test_retry_exhausts_all_attempts(self):
        """Test that function raises exception after all retries exhausted."""
        call_count = 0
        
        @retry_with_backoff(retries=3, initial_delay=0.1)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError, match="Always fails"):
            always_fails()
        
        assert call_count == 3
    
    def test_retry_exponential_backoff_timing(self):
        """Test that exponential backoff delays are correct."""
        call_times = []
        
        @retry_with_backoff(retries=3, initial_delay=0.1, backoff_factor=2.0)
        def fails_with_timing():
            call_times.append(time.time())
            raise ValueError("Fail")
        
        with pytest.raises(ValueError):
            fails_with_timing()
        
        # Should have 3 attempts
        assert len(call_times) == 3
        
        # Check delays between attempts (with some tolerance for timing)
        # Delay 1: 0.1s, Delay 2: 0.2s
        delay1 = call_times[1] - call_times[0]
        delay2 = call_times[2] - call_times[1]
        
        assert 0.08 <= delay1 <= 0.15  # ~0.1s with tolerance
        assert 0.18 <= delay2 <= 0.25  # ~0.2s with tolerance
    
    def test_retry_with_specific_exceptions(self):
        """Test that only specified exceptions are retried."""
        call_count = 0
        
        @retry_with_backoff(retries=3, initial_delay=0.1, exceptions=(ValueError,))
        def raises_different_exceptions():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("Retry this")
            else:
                raise TypeError("Don't retry this")
        
        # Should retry ValueError but not TypeError
        with pytest.raises(TypeError, match="Don't retry this"):
            raises_different_exceptions()
        
        assert call_count == 2  # First attempt + one retry
    
    def test_retry_with_zero_retries(self):
        """Test that zero retries means no retry attempts (but still one initial attempt)."""
        call_count = 0
        
        @retry_with_backoff(retries=1, initial_delay=0.1)
        def fails_immediately():
            nonlocal call_count
            call_count += 1
            raise ValueError("Fail")
        
        with pytest.raises(ValueError):
            fails_immediately()
        
        assert call_count == 1  # One initial attempt with retries=1


class TestRetryOperation:
    """Tests for retry_operation function."""
    
    def test_retry_operation_succeeds_on_first_attempt(self):
        """Test that operation succeeds on first attempt."""
        call_count = 0
        
        def succeeds_immediately():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = retry_operation(succeeds_immediately, retries=3, initial_delay=0.1)
        assert result == "success"
        assert call_count == 1
    
    def test_retry_operation_succeeds_after_failures(self):
        """Test that operation retries and eventually succeeds."""
        call_count = 0
        
        def succeeds_on_second_attempt():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Not yet")
            return "success"
        
        result = retry_operation(succeeds_on_second_attempt, retries=3, initial_delay=0.1)
        assert result == "success"
        assert call_count == 2
    
    def test_retry_operation_exhausts_all_attempts(self):
        """Test that operation raises exception after all retries."""
        call_count = 0
        
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError, match="Always fails"):
            retry_operation(always_fails, retries=3, initial_delay=0.1)
        
        assert call_count == 3
    
    def test_retry_operation_with_lambda(self):
        """Test retry_operation with lambda function."""
        call_count = 0
        
        def increment_and_check():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Not yet")
            return call_count
        
        result = retry_operation(
            lambda: increment_and_check(),
            retries=3,
            initial_delay=0.1
        )
        assert result == 2
        assert call_count == 2
    
    def test_retry_operation_exponential_backoff(self):
        """Test that exponential backoff is applied correctly."""
        call_times = []
        
        def fails_with_timing():
            call_times.append(time.time())
            raise ValueError("Fail")
        
        with pytest.raises(ValueError):
            retry_operation(
                fails_with_timing,
                retries=3,
                initial_delay=0.1,
                backoff_factor=2.0
            )
        
        # Should have 3 attempts
        assert len(call_times) == 3
        
        # Check delays are increasing (exponential backoff)
        delay1 = call_times[1] - call_times[0]
        delay2 = call_times[2] - call_times[1]
        
        # delay2 should be approximately 2x delay1
        assert delay2 > delay1
        assert 0.08 <= delay1 <= 0.15  # ~0.1s
        assert 0.18 <= delay2 <= 0.25  # ~0.2s


class TestRetryIntegration:
    """Integration tests for retry with CV and Web modules."""
    
    def test_cv_module_find_template_with_retry(self):
        """Test that CV module uses retry logic for template matching."""
        from guicli.cv_module import CVModule
        from guicli.exceptions import ValidationError
        
        cv = CVModule()
        
        # Test with non-existent template - should fail validation immediately
        with pytest.raises(ValidationError, match="Template file not found"):
            cv.find_template("nonexistent.png", retries=3)
    
    def test_web_adapter_navigate_with_retry(self):
        """Test that web adapter accepts retry parameter for navigation."""
        from guicli.adapters.web import WebAdapter
        
        # Just verify the method signature accepts retries parameter
        adapter = WebAdapter()
        
        # We can't test actual navigation without a real browser,
        # but we can verify the parameter is accepted
        import inspect
        sig = inspect.signature(adapter.navigate)
        assert 'retries' in sig.parameters
        assert sig.parameters['retries'].default == 2
    
    def test_web_adapter_click_with_retry(self):
        """Test that web adapter accepts retry parameter for click."""
        from guicli.adapters.web import WebAdapter
        
        adapter = WebAdapter()
        
        # Verify the method signature accepts retries parameter
        import inspect
        sig = inspect.signature(adapter.click)
        assert 'retries' in sig.parameters
        assert sig.parameters['retries'].default == 3
