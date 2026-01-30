"""
Retry utilities with exponential backoff.
"""

import time
import functools
from typing import Callable, TypeVar, Tuple, Type, Any


T = TypeVar('T')


def retry_with_backoff(
    retries: int = 3,
    initial_delay: float = 0.5,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
):
    """
    Decorator for retrying a function with exponential backoff.
    
    The delay between retries follows exponential backoff:
    - Attempt 1: initial_delay
    - Attempt 2: initial_delay * backoff_factor
    - Attempt 3: initial_delay * backoff_factor^2
    - And so on...
    
    Args:
        retries: Number of retry attempts (default 3)
        initial_delay: Initial delay in seconds before first retry (default 0.5)
        backoff_factor: Multiplier for delay on each retry (default 2.0)
        exceptions: Tuple of exception types to catch and retry (default all exceptions)
    
    Returns:
        Decorator function that wraps the target function with retry logic
    
    Example:
        @retry_with_backoff(retries=3, initial_delay=0.5, backoff_factor=2.0)
        def find_element():
            # This will retry up to 3 times with delays: 0.5s, 1.0s, 2.0s
            return some_flaky_operation()
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception = None
            
            for attempt in range(retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    # If this was the last attempt, re-raise the exception
                    if attempt == retries - 1:
                        raise
                    
                    # Calculate delay with exponential backoff
                    delay = initial_delay * (backoff_factor ** attempt)
                    time.sleep(delay)
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
            
        return wrapper
    return decorator


def retry_operation(
    func: Callable[..., T],
    retries: int = 3,
    initial_delay: float = 0.5,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> T:
    """
    Retry a function call with exponential backoff (non-decorator version).
    
    This is useful when you want to retry a function without decorating it.
    
    Args:
        func: Function to retry
        retries: Number of retry attempts (default 3)
        initial_delay: Initial delay in seconds before first retry (default 0.5)
        backoff_factor: Multiplier for delay on each retry (default 2.0)
        exceptions: Tuple of exception types to catch and retry (default all exceptions)
    
    Returns:
        Result of the function call
    
    Raises:
        The last exception if all retries fail
    
    Example:
        result = retry_operation(
            lambda: find_element(),
            retries=3,
            initial_delay=0.5
        )
    """
    last_exception = None
    
    for attempt in range(retries):
        try:
            return func()
        except exceptions as e:
            last_exception = e
            
            # If this was the last attempt, re-raise the exception
            if attempt == retries - 1:
                raise
            
            # Calculate delay with exponential backoff
            delay = initial_delay * (backoff_factor ** attempt)
            time.sleep(delay)
    
    # This should never be reached, but just in case
    if last_exception:
        raise last_exception
