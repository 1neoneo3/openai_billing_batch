"""
Tests for custom exceptions.
"""
import pytest

from core.exceptions import (
    OpenAIBillingError,
    OpenAIAPIError,
    BigQueryError,
    ConfigurationError,
    DataValidationError,
    RetryableError,
    NonRetryableError
)


class TestOpenAIBillingError:
    """Test base OpenAI billing error."""
    
    def test_base_exception_creation(self):
        """Test creating base exception."""
        error = OpenAIBillingError("Base error message")
        
        assert isinstance(error, Exception)
        assert str(error) == "Base error message"
    
    def test_base_exception_without_message(self):
        """Test creating base exception without message."""
        error = OpenAIBillingError()
        
        assert isinstance(error, Exception)
        assert str(error) == ""
    
    def test_base_exception_inheritance(self):
        """Test that base exception inherits from Exception."""
        error = OpenAIBillingError("Test")
        
        assert isinstance(error, Exception)
        assert isinstance(error, OpenAIBillingError)


class TestOpenAIAPIError:
    """Test OpenAI API error."""
    
    def test_api_error_creation(self):
        """Test creating API error."""
        error = OpenAIAPIError("API call failed")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "API call failed"
    
    def test_api_error_with_details(self):
        """Test API error with detailed message."""
        error_message = "OpenAI API returned 429: Rate limit exceeded"
        error = OpenAIAPIError(error_message)
        
        assert str(error) == error_message
    
    def test_api_error_inheritance_chain(self):
        """Test API error inheritance chain."""
        error = OpenAIAPIError("Test")
        
        assert isinstance(error, OpenAIAPIError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestBigQueryError:
    """Test BigQuery error."""
    
    def test_bigquery_error_creation(self):
        """Test creating BigQuery error."""
        error = BigQueryError("BigQuery operation failed")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "BigQuery operation failed"
    
    def test_bigquery_error_with_query_details(self):
        """Test BigQuery error with query details."""
        error_message = "INSERT operation failed: Invalid schema"
        error = BigQueryError(error_message)
        
        assert str(error) == error_message
    
    def test_bigquery_error_inheritance_chain(self):
        """Test BigQuery error inheritance chain."""
        error = BigQueryError("Test")
        
        assert isinstance(error, BigQueryError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestConfigurationError:
    """Test configuration error."""
    
    def test_configuration_error_creation(self):
        """Test creating configuration error."""
        error = ConfigurationError("Invalid configuration")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "Invalid configuration"
    
    def test_configuration_error_with_field_details(self):
        """Test configuration error with field details."""
        error_message = "Missing required field: OPENAI_API_KEY"
        error = ConfigurationError(error_message)
        
        assert str(error) == error_message
    
    def test_configuration_error_inheritance_chain(self):
        """Test configuration error inheritance chain."""
        error = ConfigurationError("Test")
        
        assert isinstance(error, ConfigurationError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestDataValidationError:
    """Test data validation error."""
    
    def test_data_validation_error_creation(self):
        """Test creating data validation error."""
        error = DataValidationError("Data validation failed")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "Data validation failed"
    
    def test_data_validation_error_with_field_details(self):
        """Test data validation error with field details."""
        error_message = "Invalid date format: expected YYYY-MM-DD, got 2024/08/15"
        error = DataValidationError(error_message)
        
        assert str(error) == error_message
    
    def test_data_validation_error_inheritance_chain(self):
        """Test data validation error inheritance chain."""
        error = DataValidationError("Test")
        
        assert isinstance(error, DataValidationError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestRetryableError:
    """Test retryable error."""
    
    def test_retryable_error_creation(self):
        """Test creating retryable error."""
        error = RetryableError("Temporary failure")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "Temporary failure"
    
    def test_retryable_error_usage_pattern(self):
        """Test retryable error usage pattern."""
        # Simulate a function that might raise retryable errors
        def flaky_operation():
            raise RetryableError("Network timeout - retry recommended")
        
        with pytest.raises(RetryableError) as exc_info:
            flaky_operation()
        
        assert "Network timeout - retry recommended" in str(exc_info.value)
        assert isinstance(exc_info.value, RetryableError)
        assert isinstance(exc_info.value, OpenAIBillingError)
    
    def test_retryable_error_inheritance_chain(self):
        """Test retryable error inheritance chain."""
        error = RetryableError("Test")
        
        assert isinstance(error, RetryableError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestNonRetryableError:
    """Test non-retryable error."""
    
    def test_non_retryable_error_creation(self):
        """Test creating non-retryable error."""
        error = NonRetryableError("Permanent failure")
        
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)
        assert str(error) == "Permanent failure"
    
    def test_non_retryable_error_usage_pattern(self):
        """Test non-retryable error usage pattern."""
        # Simulate a function that might raise non-retryable errors
        def failing_operation():
            raise NonRetryableError("Authentication failed - check API key")
        
        with pytest.raises(NonRetryableError) as exc_info:
            failing_operation()
        
        assert "Authentication failed - check API key" in str(exc_info.value)
        assert isinstance(exc_info.value, NonRetryableError)
        assert isinstance(exc_info.value, OpenAIBillingError)
    
    def test_non_retryable_error_inheritance_chain(self):
        """Test non-retryable error inheritance chain."""
        error = NonRetryableError("Test")
        
        assert isinstance(error, NonRetryableError)
        assert isinstance(error, OpenAIBillingError)
        assert isinstance(error, Exception)


class TestExceptionHierarchy:
    """Test exception hierarchy and relationships."""
    
    def test_all_exceptions_inherit_from_base(self):
        """Test that all custom exceptions inherit from OpenAIBillingError."""
        exceptions = [
            OpenAIAPIError("test"),
            BigQueryError("test"),
            ConfigurationError("test"),
            DataValidationError("test"),
            RetryableError("test"),
            NonRetryableError("test")
        ]
        
        for exception in exceptions:
            assert isinstance(exception, OpenAIBillingError)
            assert isinstance(exception, Exception)
    
    def test_exception_catching_patterns(self):
        """Test exception catching patterns."""
        # Test catching base exception catches all custom exceptions
        with pytest.raises(OpenAIBillingError):
            raise OpenAIAPIError("API error")
        
        with pytest.raises(OpenAIBillingError):
            raise BigQueryError("BigQuery error")
        
        with pytest.raises(OpenAIBillingError):
            raise ConfigurationError("Config error")
        
        with pytest.raises(OpenAIBillingError):
            raise DataValidationError("Validation error")
        
        with pytest.raises(OpenAIBillingError):
            raise RetryableError("Retryable error")
        
        with pytest.raises(OpenAIBillingError):
            raise NonRetryableError("Non-retryable error")
    
    def test_specific_exception_catching(self):
        """Test catching specific exception types."""
        # Test catching specific exceptions
        with pytest.raises(OpenAIAPIError):
            raise OpenAIAPIError("Specific API error")
        
        with pytest.raises(BigQueryError):
            raise BigQueryError("Specific BigQuery error")
        
        # Test that specific exceptions don't catch other types
        with pytest.raises(OpenAIAPIError):
            try:
                raise BigQueryError("BigQuery error")
            except OpenAIAPIError:
                pytest.fail("Should not catch OpenAIAPIError when BigQueryError is raised")
            except BigQueryError:
                raise OpenAIAPIError("API error")


class TestExceptionUsageScenarios:
    """Test realistic exception usage scenarios."""
    
    def test_api_error_scenario(self):
        """Test realistic API error scenario."""
        def simulate_api_call():
            # Simulate various API error conditions
            status_code = 429
            if status_code == 429:
                raise OpenAIAPIError(f"Rate limit exceeded (HTTP {status_code})")
            elif status_code == 401:
                raise OpenAIAPIError(f"Unauthorized (HTTP {status_code})")
            elif status_code >= 500:
                raise OpenAIAPIError(f"Server error (HTTP {status_code})")
        
        with pytest.raises(OpenAIAPIError) as exc_info:
            simulate_api_call()
        
        assert "Rate limit exceeded" in str(exc_info.value)
        assert "429" in str(exc_info.value)
    
    def test_bigquery_error_scenario(self):
        """Test realistic BigQuery error scenario."""
        def simulate_bigquery_operation():
            # Simulate BigQuery operation failure
            try:
                # Simulated BigQuery operation
                raise Exception("Table not found: dataset.table")
            except Exception as e:
                raise BigQueryError(f"BigQuery operation failed: {str(e)}")
        
        with pytest.raises(BigQueryError) as exc_info:
            simulate_bigquery_operation()
        
        assert "BigQuery operation failed" in str(exc_info.value)
        assert "Table not found" in str(exc_info.value)
    
    def test_configuration_error_scenario(self):
        """Test realistic configuration error scenario."""
        def validate_config():
            # Simulate configuration validation
            api_key = ""
            project_id = None
            
            if not api_key:
                raise ConfigurationError("OpenAI API key is required but not provided")
            if not project_id:
                raise ConfigurationError("BigQuery project ID is required but not provided")
        
        with pytest.raises(ConfigurationError) as exc_info:
            validate_config()
        
        assert "OpenAI API key is required" in str(exc_info.value)
    
    def test_data_validation_error_scenario(self):
        """Test realistic data validation error scenario."""
        def validate_data(date_string):
            # Simulate data validation
            if not date_string.match(r'^\d{4}-\d{2}-\d{2}$'):
                raise DataValidationError(f"Invalid date format: {date_string}. Expected YYYY-MM-DD format.")
        
        # Mock string object with match method
        class MockString:
            def __init__(self, value):
                self.value = value
            
            def match(self, pattern):
                import re
                return re.match(pattern, self.value)
            
            def __str__(self):
                return self.value
        
        invalid_date = MockString("2024/08/15")
        
        with pytest.raises(DataValidationError) as exc_info:
            validate_data(invalid_date)
        
        assert "Invalid date format" in str(exc_info.value)
        assert "2024/08/15" in str(exc_info.value)
    
    def test_retry_logic_with_exceptions(self):
        """Test retry logic with retryable and non-retryable exceptions."""
        attempt_count = [0]
        
        def operation_with_mixed_errors():
            attempt_count[0] += 1
            
            if attempt_count[0] == 1:
                # First attempt: retryable error
                raise RetryableError("Temporary network issue")
            elif attempt_count[0] == 2:
                # Second attempt: non-retryable error
                raise NonRetryableError("Invalid API key")
            else:
                # Should not reach here
                return "success"
        
        # First call should raise RetryableError
        with pytest.raises(RetryableError):
            operation_with_mixed_errors()
        
        # Second call should raise NonRetryableError
        with pytest.raises(NonRetryableError):
            operation_with_mixed_errors()
        
        assert attempt_count[0] == 2


class TestExceptionMessageFormatting:
    """Test exception message formatting and details."""
    
    def test_exception_with_formatted_message(self):
        """Test exception with formatted message."""
        project_id = "test-project"
        dataset_id = "test_dataset"
        table_id = "test_table"
        
        error = BigQueryError(
            f"Failed to insert data into {project_id}.{dataset_id}.{table_id}: "
            f"Table does not exist"
        )
        
        error_message = str(error)
        assert "test-project.test_dataset.test_table" in error_message
        assert "Failed to insert data" in error_message
        assert "Table does not exist" in error_message
    
    def test_exception_with_context_information(self):
        """Test exception with contextual information."""
        date = "2024-08-15"
        record_count = 150
        
        error = DataValidationError(
            f"Data validation failed for date {date}: "
            f"Expected exactly {record_count} records, but got 0"
        )
        
        error_message = str(error)
        assert "2024-08-15" in error_message
        assert "150 records" in error_message
        assert "got 0" in error_message
    
    def test_exception_chaining(self):
        """Test exception chaining (raise from)."""
        def inner_operation():
            raise ValueError("Original error")
        
        def outer_operation():
            try:
                inner_operation()
            except ValueError as e:
                raise OpenAIAPIError("API operation failed") from e
        
        with pytest.raises(OpenAIAPIError) as exc_info:
            outer_operation()
        
        assert str(exc_info.value) == "API operation failed"
        assert isinstance(exc_info.value.__cause__, ValueError)
        assert str(exc_info.value.__cause__) == "Original error"
    
    def test_exception_with_multiple_details(self):
        """Test exception with multiple detail fields."""
        error_details = {
            "endpoint": "/v1/organization/costs",
            "status_code": 500,
            "response": "Internal Server Error",
            "timestamp": "2024-08-15T10:30:45Z"
        }
        
        error = OpenAIAPIError(
            f"API call failed: {error_details['endpoint']} "
            f"returned {error_details['status_code']} "
            f"at {error_details['timestamp']}"
        )
        
        error_message = str(error)
        assert "/v1/organization/costs" in error_message
        assert "500" in error_message
        assert "2024-08-15T10:30:45Z" in error_message