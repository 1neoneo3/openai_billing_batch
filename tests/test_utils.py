"""
Tests for utility functions.
"""
import pytest
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from utils import (
    validate_date_string,
    get_yesterday,
    format_date_for_api,
    safe_get_attribute,
    create_directory_if_not_exists,
    sanitize_for_bigquery,
    retry_on_exception
)
from exceptions import NonRetryableError


class TestDateUtilities:
    """Test date utility functions."""
    
    def test_validate_date_string_valid(self):
        """Test valid date string validation."""
        assert validate_date_string("2024-01-15") is True
        assert validate_date_string("2023-12-31") is True
    
    def test_validate_date_string_invalid(self):
        """Test invalid date string validation."""
        assert validate_date_string("2024-13-01") is False
        assert validate_date_string("invalid-date") is False
        assert validate_date_string("01-15-2024") is False
    
    def test_get_yesterday(self):
        """Test get yesterday function."""
        yesterday = get_yesterday()
        expected = datetime.now() - timedelta(days=1)
        assert yesterday.date() == expected.date()
    
    def test_format_date_for_api(self):
        """Test date formatting for API."""
        date = datetime(2024, 1, 15)
        formatted = format_date_for_api(date)
        assert formatted == "2024-01-15"


class TestSafeGetAttribute:
    """Test safe attribute getter."""
    
    def test_existing_attribute(self):
        """Test getting existing attribute."""
        obj = MagicMock()
        obj.test_attr = "test_value"
        
        result = safe_get_attribute(obj, "test_attr", "default")
        assert result == "test_value"
    
    def test_missing_attribute(self):
        """Test getting missing attribute returns default."""
        obj = MagicMock()
        del obj.missing_attr  # Ensure it doesn't exist
        
        result = safe_get_attribute(obj, "missing_attr", "default")
        assert result == "default"


class TestDirectoryUtils:
    """Test directory utility functions."""
    
    def test_create_directory_success(self):
        """Test successful directory creation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            test_path = os.path.join(temp_dir, "test_subdir")
            result = create_directory_if_not_exists(test_path)
            
            assert result is True
            assert os.path.exists(test_path)
    
    def test_create_directory_already_exists(self):
        """Test directory creation when directory already exists."""
        with tempfile.TemporaryDirectory() as temp_dir:
            result = create_directory_if_not_exists(temp_dir)
            assert result is True


class TestSanitizeForBigQuery:
    """Test BigQuery data sanitization."""
    
    def test_sanitize_basic_types(self):
        """Test sanitization of basic data types."""
        data = {
            "string_field": "test_string",
            "int_field": 123,
            "float_field": 45.67,
            "none_field": None
        }
        
        result = sanitize_for_bigquery(data)
        
        assert result["string_field"] == "test_string"
        assert result["int_field"] == 123
        assert result["float_field"] == 45.67
        assert result["none_field"] is None
    
    def test_sanitize_datetime(self):
        """Test sanitization of datetime objects."""
        test_datetime = datetime(2024, 1, 15, 10, 30, 45)
        data = {"datetime_field": test_datetime}
        
        result = sanitize_for_bigquery(data)
        
        assert result["datetime_field"] == test_datetime.isoformat()
    
    def test_sanitize_unicode_string(self):
        """Test sanitization of unicode strings."""
        data = {"unicode_field": "test_unicode_🌟"}
        
        result = sanitize_for_bigquery(data)
        
        assert "unicode_field" in result
        assert isinstance(result["unicode_field"], str)


class TestRetryDecorator:
    """Test retry decorator."""
    
    def test_retry_success_on_first_attempt(self):
        """Test successful execution on first attempt."""
        @retry_on_exception(max_retries=3)
        def success_function():
            return "success"
        
        result = success_function()
        assert result == "success"
    
    def test_retry_success_after_failure(self):
        """Test successful execution after initial failures."""
        attempt_count = [0]
        
        @retry_on_exception(max_retries=3, delay=0.01)
        def flaky_function():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise Exception("Temporary failure")
            return "success"
        
        result = flaky_function()
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_retry_max_attempts_exceeded(self):
        """Test failure when max attempts exceeded."""
        @retry_on_exception(max_retries=2, delay=0.01)
        def always_fail_function():
            raise Exception("Always fails")
        
        with pytest.raises(Exception, match="Always fails"):
            always_fail_function()
    
    def test_retry_non_retryable_error(self):
        """Test that non-retryable errors are not retried."""
        attempt_count = [0]
        
        @retry_on_exception(max_retries=3, delay=0.01)
        def non_retryable_function():
            attempt_count[0] += 1
            raise NonRetryableError("Should not retry")
        
        with pytest.raises(NonRetryableError, match="Should not retry"):
            non_retryable_function()
        
        assert attempt_count[0] == 1  # Should not retry