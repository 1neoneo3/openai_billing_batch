"""
Custom exceptions for OpenAI billing batch processor.
"""


class OpenAIBillingError(Exception):
    """Base exception for OpenAI billing batch processor."""
    pass


class OpenAIAPIError(OpenAIBillingError):
    """Exception raised when OpenAI API call fails."""
    pass


class BigQueryError(OpenAIBillingError):
    """Exception raised when BigQuery operation fails."""
    pass


class ConfigurationError(OpenAIBillingError):
    """Exception raised when configuration is invalid."""
    pass


class DataValidationError(OpenAIBillingError):
    """Exception raised when data validation fails."""
    pass


class RetryableError(OpenAIBillingError):
    """Exception that indicates the operation can be retried."""
    pass


class NonRetryableError(OpenAIBillingError):
    """Exception that indicates the operation should not be retried."""
    pass