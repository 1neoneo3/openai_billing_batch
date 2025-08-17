"""
Pytest configuration and fixtures for testing.
"""
import os
import sys
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from typing import Dict, List

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture
def mock_openai_config():
    """Mock OpenAI configuration."""
    return Mock(
        api_key="sk-test-api-key",
        organization_id="org-test123",
        use_secret_manager=False,
        secret_manager_project_id=None,
        api_key_secret_id="open_ai_api_key",
        admin_api_key="sk-admin-api-key",
        use_admin_key_for_usage=True
    )


@pytest.fixture
def mock_bigquery_config():
    """Mock BigQuery configuration."""
    return Mock(
        project_id="test-project",
        dataset_id="test_dataset",
        table_id="test_table",
        location="US"
    )


@pytest.fixture
def mock_logging_config():
    """Mock logging configuration."""
    return Mock(
        level="INFO",
        file_path="logs/test.log",
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


@pytest.fixture
def mock_schedule_config():
    """Mock schedule configuration."""
    return Mock(
        default_run_time="02:00",
        timezone="UTC"
    )


@pytest.fixture
def mock_app_config(mock_openai_config, mock_bigquery_config, mock_logging_config, mock_schedule_config):
    """Mock application configuration."""
    config = Mock()
    config.openai = mock_openai_config
    config.bigquery = mock_bigquery_config
    config.logging = mock_logging_config
    config.schedule = mock_schedule_config
    config.validate.return_value = True
    return config


@pytest.fixture
def sample_costs_response():
    """Sample OpenAI costs API response."""
    return {
        "object": "organization.costs",
        "data": [
            {
                "start_time": 1692057600,
                "end_time": 1692144000,
                "results": [
                    {
                        "object": "organization.costs.result",
                        "amount": {
                            "value": 12.50,
                            "currency": "usd"
                        },
                        "line_item": "Chat models",
                        "project_id": "proj_test123"
                    },
                    {
                        "object": "organization.costs.result",
                        "amount": {
                            "value": 5.75,
                            "currency": "usd"
                        },
                        "line_item": "Image models",
                        "project_id": "proj_test456"
                    }
                ]
            }
        ],
        "has_more": False,
        "next_page": None
    }


@pytest.fixture
def sample_completions_response():
    """Sample OpenAI completions usage API response."""
    return {
        "object": "organization.usage.completions",
        "data": [
            {
                "start_time": 1692057600,
                "end_time": 1692144000,
                "results": [
                    {
                        "object": "organization.usage.completions.result",
                        "input_tokens": 1000,
                        "output_tokens": 500,
                        "input_cached_tokens": 100,
                        "input_audio_tokens": 0,
                        "output_audio_tokens": 0,
                        "num_model_requests": 10,
                        "project_id": "proj_test123",
                        "user_id": "user_test123",
                        "api_key_id": "key_test123",
                        "model": "gpt-4",
                        "batch": None
                    }
                ]
            }
        ],
        "has_more": False,
        "next_page": None
    }


@pytest.fixture
def sample_usage_data():
    """Sample usage data for testing."""
    return {
        'costs': [
            {
                'date': '2024-08-15',
                'object_type': 'organization.costs.result',
                'start_time': 1692057600,
                'end_time': 1692144000,
                'amount': {'value': 12.50, 'currency': 'usd'},
                'amount_value': 12.50,
                'amount_currency': 'usd',
                'line_item': 'Chat models',
                'project_id': 'proj_test123',
                'created_at': '2024-08-15T10:00:00'
            }
        ],
        'completions': [],
        'images': []
    }


@pytest.fixture
def mock_secret_manager_client():
    """Mock Secret Manager client."""
    client = Mock()
    client.get_secret.return_value = "sk-mock-secret-key"
    client.get_openai_api_key.return_value = "sk-mock-openai-key"
    return client


@pytest.fixture
def mock_bigquery_client():
    """Mock BigQuery client."""
    client = Mock()
    client.create_dataset_if_not_exists.return_value = None
    client.create_table_if_not_exists.return_value = None
    client.insert_usage_data.return_value = True
    client.check_existing_data.return_value = False
    client.delete_existing_data.return_value = True
    return client


@pytest.fixture
def mock_requests_response():
    """Mock requests response."""
    response = Mock()
    response.status_code = 200
    response.json.return_value = {"test": "data"}
    response.raise_for_status.return_value = None
    return response


@pytest.fixture
def test_date():
    """Test date for consistent testing."""
    return datetime(2024, 8, 15)


@pytest.fixture
def yesterday_date():
    """Yesterday's date for testing."""
    return datetime.now() - timedelta(days=1)


@pytest.fixture
def mock_environment_variables():
    """Mock environment variables for testing."""
    return {
        'OPENAI_API_KEY': 'sk-test-key',
        'OPENAI_ORGANIZATION_ID': 'org-test123',
        'BIGQUERY_PROJECT_ID': 'test-project',
        'BIGQUERY_DATASET_ID': 'test_dataset',
        'BIGQUERY_TABLE_ID': 'test_table',
        'LOG_LEVEL': 'DEBUG',
        'USE_SECRET_MANAGER': 'false'
    }


@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """Setup test environment for each test."""
    # Mock logging to prevent test output pollution
    import logging
    logging.disable(logging.CRITICAL)
    
    # Ensure clean environment for each test
    monkeypatch.setenv('TESTING', 'true')
    
    yield
    
    # Re-enable logging after test
    logging.disable(logging.NOTSET)