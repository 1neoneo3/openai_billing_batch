"""
Utility functions for OpenAI billing batch processor.
"""
import time
import logging
from functools import wraps
from typing import Callable, Any, Optional
from datetime import datetime, timedelta

from exceptions import RetryableError, NonRetryableError


logger = logging.getLogger(__name__)


def retry_on_exception(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
) -> Callable:
    """
    Decorator for retrying function calls on exceptions.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier for delay
        exceptions: Tuple of exceptions to catch and retry
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except NonRetryableError:
                    # Don't retry non-retryable errors
                    raise
                except exceptions as e:
                    if attempt == max_retries:
                        logger.error(f"Function {func.__name__} failed after {max_retries} retries: {str(e)}")
                        raise
                    
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {str(e)}. Retrying in {current_delay} seconds...")
                    time.sleep(current_delay)
                    current_delay *= backoff
                    
            return None  # This should never be reached
        return wrapper
    return decorator


def validate_date_string(date_str: str) -> bool:
    """
    Validate date string format (YYYY-MM-DD).
    
    Args:
        date_str: Date string to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def get_yesterday() -> datetime:
    """
    Get yesterday's date.
    
    Returns:
        Yesterday's date as datetime object
    """
    return datetime.now() - timedelta(days=1)


def format_date_for_api(date: datetime) -> str:
    """
    Format date for API calls.
    
    Args:
        date: Date to format
        
    Returns:
        Formatted date string (YYYY-MM-DD)
    """
    return date.strftime('%Y-%m-%d')


def safe_get_attribute(obj: Any, attr: str, default: Any = None) -> Any:
    """
    Safely get attribute from object with default value.
    
    Args:
        obj: Object to get attribute from
        attr: Attribute name
        default: Default value if attribute doesn't exist
        
    Returns:
        Attribute value or default
    """
    return getattr(obj, attr, default)


def create_directory_if_not_exists(path: str) -> bool:
    """
    Create directory if it doesn't exist.
    
    Args:
        path: Directory path to create
        
    Returns:
        True if successful, False otherwise
    """
    import os
    
    try:
        os.makedirs(path, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {path}: {str(e)}")
        return False


def log_execution_time(func: Callable) -> Callable:
    """
    Decorator to log function execution time.
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"Function {func.__name__} executed in {execution_time:.2f} seconds")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Function {func.__name__} failed after {execution_time:.2f} seconds: {str(e)}")
            raise
    return wrapper


def sanitize_for_bigquery(data: dict) -> dict:
    """
    Sanitize data for BigQuery insertion.
    
    Args:
        data: Data dictionary to sanitize
        
    Returns:
        Sanitized data dictionary
    """
    sanitized = {}
    
    for key, value in data.items():
        # Convert None values to appropriate types
        if value is None:
            sanitized[key] = None
        # Ensure strings are properly encoded
        elif isinstance(value, str):
            sanitized[key] = value.encode('utf-8', errors='ignore').decode('utf-8')
        # Convert datetime objects to ISO format strings
        elif isinstance(value, datetime):
            sanitized[key] = value.isoformat()
        else:
            sanitized[key] = value
    
    return sanitized