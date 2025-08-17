"""
Tests for configuration module.
"""
import os
import pytest
from unittest.mock import patch

from config import AppConfig, OpenAIConfig, BigQueryConfig, ConfigurationError


class TestOpenAIConfig:
    """Test OpenAI configuration."""
    
    def test_valid_config(self):
        """Test valid OpenAI configuration."""
        config = OpenAIConfig(api_key="test-key", organization_id="test-org")
        assert config.api_key == "test-key"
        assert config.organization_id == "test-org"
    
    def test_missing_api_key(self):
        """Test missing API key raises error."""
        with pytest.raises(ValueError, match="OpenAI API key is required"):
            OpenAIConfig(api_key="")


class TestBigQueryConfig:
    """Test BigQuery configuration."""
    
    def test_valid_config(self):
        """Test valid BigQuery configuration."""
        config = BigQueryConfig(
            project_id="test-project",
            dataset_id="test-dataset",
            table_id="test-table"
        )
        assert config.project_id == "test-project"
        assert config.dataset_id == "test-dataset"
        assert config.table_id == "test-table"
        assert config.location == "US"
    
    def test_missing_required_fields(self):
        """Test missing required fields raises error."""
        with pytest.raises(ValueError, match="BigQuery project_id, dataset_id, and table_id are required"):
            BigQueryConfig(project_id="", dataset_id="test", table_id="test")


class TestAppConfig:
    """Test application configuration."""
    
    @patch.dict(os.environ, {
        'OPENAI_API_KEY': 'test-openai-key',
        'OPENAI_ORGANIZATION_ID': 'test-org',
        'BIGQUERY_PROJECT_ID': 'test-project',
        'BIGQUERY_DATASET_ID': 'test-dataset',
        'BIGQUERY_TABLE_ID': 'test-table',
        'LOG_LEVEL': 'DEBUG'
    })
    def test_from_env_valid(self):
        """Test loading valid configuration from environment."""
        config = AppConfig.from_env()
        
        assert config.openai.api_key == 'test-openai-key'
        assert config.openai.organization_id == 'test-org'
        assert config.bigquery.project_id == 'test-project'
        assert config.bigquery.dataset_id == 'test-dataset'
        assert config.bigquery.table_id == 'test-table'
        assert config.logging.level == 'DEBUG'
    
    @patch.dict(os.environ, {
        'OPENAI_API_KEY': '',
        'BIGQUERY_PROJECT_ID': 'test-project',
        'BIGQUERY_DATASET_ID': 'test-dataset',
        'BIGQUERY_TABLE_ID': 'test-table'
    })
    def test_from_env_invalid(self):
        """Test loading invalid configuration from environment."""
        config = AppConfig.from_env()
        assert not config.validate()
    
    @patch.dict(os.environ, {
        'OPENAI_API_KEY': 'test-key',
        'BIGQUERY_PROJECT_ID': 'test-project',
        'BIGQUERY_DATASET_ID': 'test-dataset',
        'BIGQUERY_TABLE_ID': 'test-table'
    })
    def test_validate_success(self):
        """Test successful validation."""
        config = AppConfig.from_env()
        assert config.validate() is True