"""
Tests for utility functions.
"""
import pytest
import tempfile
import os
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock, Mock

from utils.utils import (
    validate_date_string,
    get_yesterday,
    format_date_for_api,
    safe_get_attribute,
    create_directory_if_not_exists,
    sanitize_for_bigquery,
    retry_on_exception,
    log_execution_time
)
from core.exceptions import NonRetryableError, RetryableError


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


class TestLogExecutionTime:
    """Test log execution time decorator."""
    
    @patch('utils.utils.time.time')
    def test_log_execution_time_success(self, mock_time):
        """Test successful execution time logging."""
        # Mock time.time() to return predictable values
        mock_time.side_effect = [100.0, 102.5]  # Start: 100.0, End: 102.5
        
        @log_execution_time
        def test_function():
            return "success"
        
        with patch('utils.utils.logger') as mock_logger:
            result = test_function()
        
        assert result == "success"
        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "test_function executed in 2.50 seconds" in call_args
    
    @patch('utils.utils.time.time')
    def test_log_execution_time_with_exception(self, mock_time):
        """Test execution time logging when function raises exception."""
        # Mock time.time() to return predictable values
        mock_time.side_effect = [100.0, 101.8]  # Start: 100.0, End: 101.8
        
        @log_execution_time
        def failing_function():
            raise ValueError("Test error")
        
        with patch('utils.utils.logger') as mock_logger:
            with pytest.raises(ValueError, match="Test error"):
                failing_function()
        
        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args[0][0]
        assert "failing_function failed after 1.80 seconds" in call_args
    
    def test_log_execution_time_preserves_function_metadata(self):
        """Test that decorator preserves function metadata."""
        @log_execution_time
        def documented_function():
            """This is a test function."""
            return "result"
        
        assert documented_function.__name__ == "documented_function"
        assert documented_function.__doc__ == "This is a test function."
    
    @patch('utils.utils.time.time')
    def test_log_execution_time_with_arguments(self, mock_time):
        """Test execution time logging with function arguments."""
        mock_time.side_effect = [200.0, 200.1]  # Very fast execution
        
        @log_execution_time
        def function_with_args(arg1, arg2, kwarg1=None):
            return f"{arg1}-{arg2}-{kwarg1}"
        
        with patch('utils.utils.logger'):
            result = function_with_args("test", "value", kwarg1="keyword")
        
        assert result == "test-value-keyword"


class TestSanitizeForBigQueryAdvanced:
    """Test advanced BigQuery sanitization scenarios."""
    
    def test_sanitize_nested_datetime(self):
        """Test sanitization with nested datetime objects."""
        nested_data = {
            "metadata": {
                "created_at": datetime(2024, 1, 15, 10, 30, 45),
                "updated_at": datetime(2024, 1, 16, 14, 20, 30)
            },
            "timestamps": [
                datetime(2024, 1, 17, 9, 0, 0),
                datetime(2024, 1, 18, 11, 15, 30)
            ]
        }
        
        result = sanitize_for_bigquery(nested_data)
        
        # Nested datetime objects should remain as objects (not converted)
        # since this function only handles top-level keys
        assert isinstance(result["metadata"], dict)
        assert isinstance(result["timestamps"], list)
    
    def test_sanitize_mixed_data_types(self):
        """Test sanitization with mixed data types."""
        mixed_data = {
            "string_field": "normal string",
            "unicode_field": "émojis 🎉 and spëcial chars",
            "number_field": 42,
            "float_field": 3.14159,
            "boolean_field": True,
            "none_field": None,
            "datetime_field": datetime(2024, 6, 15, 12, 0, 0),
            "list_field": [1, 2, 3],
            "dict_field": {"nested": "value"}
        }
        
        result = sanitize_for_bigquery(mixed_data)
        
        assert result["string_field"] == "normal string"
        assert result["unicode_field"] == "émojis 🎉 and spëcial chars"
        assert result["number_field"] == 42
        assert result["float_field"] == 3.14159
        assert result["boolean_field"] is True
        assert result["none_field"] is None
        assert result["datetime_field"] == "2024-06-15T12:00:00"
        assert result["list_field"] == [1, 2, 3]
        assert result["dict_field"] == {"nested": "value"}
    
    def test_sanitize_invalid_utf8_strings(self):
        """Test sanitization of strings with invalid UTF-8 characters."""
        # Create a string with invalid UTF-8 bytes
        invalid_data = {
            "valid_string": "normal text",
            "invalid_string": "text with \udcff invalid chars"
        }
        
        result = sanitize_for_bigquery(invalid_data)
        
        assert result["valid_string"] == "normal text"
        # Invalid UTF-8 characters should be handled gracefully
        assert isinstance(result["invalid_string"], str)
    
    def test_sanitize_empty_and_whitespace_strings(self):
        """Test sanitization of empty and whitespace strings."""
        edge_case_data = {
            "empty_string": "",
            "whitespace_string": "   \n\t   ",
            "newline_string": "line1\nline2\rline3",
            "tab_string": "col1\tcol2\tcol3"
        }
        
        result = sanitize_for_bigquery(edge_case_data)
        
        assert result["empty_string"] == ""
        assert result["whitespace_string"] == "   \n\t   "
        assert result["newline_string"] == "line1\nline2\rline3"
        assert result["tab_string"] == "col1\tcol2\tcol3"


class TestRetryDecoratorAdvanced:
    """Test advanced retry decorator scenarios."""
    
    def test_retry_with_retryable_error(self):
        """Test retry with RetryableError."""
        attempt_count = [0]
        
        @retry_on_exception(max_retries=2, delay=0.01, exceptions=(RetryableError,))
        def retryable_function():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise RetryableError("Temporary failure")
            return "success"
        
        result = retryable_function()
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_retry_with_custom_exception_tuple(self):
        """Test retry with custom exception tuple."""
        attempt_count = [0]
        
        @retry_on_exception(max_retries=2, delay=0.01, exceptions=(ValueError, ConnectionError))
        def custom_exception_function():
            attempt_count[0] += 1
            if attempt_count[0] == 1:
                raise ValueError("First error")
            elif attempt_count[0] == 2:
                raise ConnectionError("Second error")
            return "success"
        
        result = custom_exception_function()
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_retry_with_backoff_multiplier(self):
        """Test retry with exponential backoff."""
        attempt_count = [0]
        delays = []
        
        @retry_on_exception(max_retries=3, delay=0.1, backoff=2.0)
        def backoff_function():
            attempt_count[0] += 1
            if attempt_count[0] < 4:
                raise Exception("Temporary failure")
            return "success"
        
        with patch('utils.utils.time.sleep') as mock_sleep:
            result = backoff_function()
        
        assert result == "success"
        assert attempt_count[0] == 4
        
        # Verify exponential backoff: 0.1, 0.2, 0.4
        expected_delays = [0.1, 0.2, 0.4]
        actual_delays = [call[0][0] for call in mock_sleep.call_args_list]
        assert actual_delays == expected_delays
    
    def test_retry_preserves_original_exception_on_final_failure(self):
        """Test that original exception is preserved on final failure."""
        @retry_on_exception(max_retries=2, delay=0.01)
        def always_fail_function():
            raise ValueError("Original error message")
        
        with pytest.raises(ValueError, match="Original error message"):
            always_fail_function()
    
    def test_retry_with_different_exception_types(self):
        """Test retry behavior with different exception types."""
        attempt_count = [0]
        
        @retry_on_exception(max_retries=3, delay=0.01, exceptions=(ValueError,))
        def mixed_exception_function():
            attempt_count[0] += 1
            if attempt_count[0] == 1:
                raise ValueError("Retryable error")
            elif attempt_count[0] == 2:
                raise TypeError("Non-retryable error")  # Not in exceptions tuple
            return "should not reach here"
        
        with pytest.raises(TypeError, match="Non-retryable error"):
            mixed_exception_function()
        
        assert attempt_count[0] == 2  # Should retry once for ValueError, then fail on TypeError


class TestUtilityFunctionEdgeCases:
    """Test edge cases for utility functions."""
    
    def test_validate_date_string_edge_cases(self):
        """Test date string validation with edge cases."""
        # Valid edge cases
        assert validate_date_string("2024-02-29") is True  # Leap year
        assert validate_date_string("2000-02-29") is True  # Century leap year
        assert validate_date_string("1900-02-28") is True  # Non-leap century year
        
        # Invalid edge cases
        assert validate_date_string("2023-02-29") is False  # Non-leap year
        assert validate_date_string("1900-02-29") is False  # Non-leap century year
        assert validate_date_string("2024-04-31") is False  # Invalid day for April
        assert validate_date_string("2024-13-01") is False  # Invalid month
        assert validate_date_string("2024-00-01") is False  # Invalid month
        assert validate_date_string("2024-01-00") is False  # Invalid day
        assert validate_date_string("2024-01-32") is False  # Invalid day
        assert validate_date_string("") is False  # Empty string
        assert validate_date_string("2024") is False  # Incomplete date
        assert validate_date_string("24-01-01") is False  # Wrong year format
    
    def test_get_yesterday_consistency(self):
        """Test get_yesterday function consistency."""
        # Call multiple times in quick succession
        yesterday1 = get_yesterday()
        yesterday2 = get_yesterday()
        
        # Should be the same date (though time might differ slightly)
        assert yesterday1.date() == yesterday2.date()
        
        # Should be exactly one day before today
        today = datetime.now()
        assert (today - yesterday1).days == 1
    
    def test_format_date_for_api_various_dates(self):
        """Test API date formatting with various dates."""
        test_cases = [
            (datetime(2024, 1, 1), "2024-01-01"),
            (datetime(2024, 12, 31), "2024-12-31"),
            (datetime(2000, 2, 29), "2000-02-29"),  # Leap year
            (datetime(1999, 12, 31, 23, 59, 59), "1999-12-31"),  # Time should be ignored
        ]
        
        for input_date, expected_output in test_cases:
            assert format_date_for_api(input_date) == expected_output
    
    def test_safe_get_attribute_with_complex_objects(self):
        """Test safe_get_attribute with complex objects."""
        class ComplexObject:
            def __init__(self):
                self.simple_attr = "simple"
                self.none_attr = None
                self.zero_attr = 0
                self.false_attr = False
                self.empty_list = []
                self.empty_dict = {}
        
        obj = ComplexObject()
        
        # Test existing attributes with falsy values
        assert safe_get_attribute(obj, "none_attr", "default") is None
        assert safe_get_attribute(obj, "zero_attr", "default") == 0
        assert safe_get_attribute(obj, "false_attr", "default") is False
        assert safe_get_attribute(obj, "empty_list", "default") == []
        assert safe_get_attribute(obj, "empty_dict", "default") == {}
        
        # Test non-existing attribute
        assert safe_get_attribute(obj, "missing_attr", "default") == "default"
        
        # Test with no default value
        assert safe_get_attribute(obj, "missing_attr") is None
    
    def test_create_directory_complex_paths(self):
        """Test directory creation with complex paths."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Test nested directory creation
            nested_path = os.path.join(temp_dir, "level1", "level2", "level3")
            result = create_directory_if_not_exists(nested_path)
            
            assert result is True
            assert os.path.exists(nested_path)
            assert os.path.isdir(nested_path)
            
            # Test creation of existing directory (should not fail)
            result2 = create_directory_if_not_exists(nested_path)
            assert result2 is True
    
    @patch('utils.utils.os.makedirs')
    def test_create_directory_permission_error(self, mock_makedirs):
        """Test directory creation with permission error."""
        mock_makedirs.side_effect = PermissionError("Permission denied")
        
        result = create_directory_if_not_exists("/invalid/path")
        
        assert result is False
        mock_makedirs.assert_called_once_with("/invalid/path", exist_ok=True)


class TestUtilityFunctionIntegration:
    """Test integration scenarios for utility functions."""
    
    def test_date_utilities_integration(self):
        """Test date utilities working together."""
        yesterday = get_yesterday()
        yesterday_str = format_date_for_api(yesterday)
        
        # Verify the formatted string is valid
        assert validate_date_string(yesterday_str) is True
        
        # Verify it's actually yesterday's date
        today = datetime.now()
        expected_yesterday = (today - timedelta(days=1)).strftime('%Y-%m-%d')
        assert yesterday_str == expected_yesterday
    
    def test_retry_with_logging_integration(self):
        """Test retry decorator with execution time logging."""
        attempt_count = [0]
        
        @log_execution_time
        @retry_on_exception(max_retries=2, delay=0.01)
        def logged_retry_function():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise Exception("Temporary failure")
            return "success"
        
        with patch('utils.utils.logger'):
            result = logged_retry_function()
        
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_sanitize_with_complex_bigquery_data(self):
        """Test sanitization with realistic BigQuery data structure."""
        complex_data = {
            "date": "2024-08-15",
            "object_type": "organization.costs.result",
            "start_time": 1692057600,
            "end_time": 1692144000,
            "amount": {
                "value": 12.50,
                "currency": "usd"
            },
            "line_item": "Chat models with émojis 🤖",
            "project_id": "proj_test123",
            "created_at": datetime(2024, 8, 15, 10, 30, 45),
            "metadata": None,
            "tags": []
        }
        
        result = sanitize_for_bigquery(complex_data)
        
        # Verify all fields are properly sanitized
        assert result["date"] == "2024-08-15"
        assert result["object_type"] == "organization.costs.result"
        assert result["start_time"] == 1692057600
        assert result["end_time"] == 1692144000
        assert result["amount"] == {"value": 12.50, "currency": "usd"}
        assert result["line_item"] == "Chat models with émojis 🤖"
        assert result["project_id"] == "proj_test123"
        assert result["created_at"] == "2024-08-15T10:30:45"
        assert result["metadata"] is None
        assert result["tags"] == []