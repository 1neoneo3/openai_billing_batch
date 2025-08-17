"""
Tests for configuration module.
"""
import os
import pytest
from unittest.mock import patch, Mock

from config.config import (
    AppConfig, OpenAIConfig, BigQueryConfig, LoggingConfig, ScheduleConfig
)
from clients.secret_manager import SecretManagerError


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


class TestOpenAIConfigGetAPIKey:
    """Test OpenAI configuration get_api_key method."""
    
    def test_get_api_key_direct(self):
        """Test getting API key directly from config."""
        config = OpenAIConfig(api_key="sk-direct-key", use_secret_manager=False)
        
        result = config.get_api_key()
        
        assert result == "sk-direct-key"
    
    def test_get_admin_api_key_when_available(self):
        """Test getting admin API key when available and requested."""
        config = OpenAIConfig(
            api_key="sk-regular-key",
            admin_api_key="sk-admin-key",
            use_admin_key_for_usage=True,
            use_secret_manager=False
        )
        
        result = config.get_api_key(use_admin=True)
        
        assert result == "sk-admin-key"
    
    def test_get_regular_key_when_admin_not_requested(self):
        """Test getting regular key when admin not requested."""
        config = OpenAIConfig(
            api_key="sk-regular-key",
            admin_api_key="sk-admin-key",
            use_admin_key_for_usage=True,
            use_secret_manager=False
        )
        
        result = config.get_api_key(use_admin=False)
        
        assert result == "sk-regular-key"
    
    @patch('config.config.get_secret_manager_client')
    def test_get_api_key_from_secret_manager(self, mock_get_client):
        """Test getting API key from Secret Manager."""
        mock_client = Mock()
        mock_client.get_openai_api_key.return_value = "sk-secret-key"
        mock_get_client.return_value = mock_client
        
        config = OpenAIConfig(
            api_key="",
            use_secret_manager=True,
            secret_manager_project_id="test-project",
            api_key_secret_id="openai_key"
        )
        
        result = config.get_api_key()
        
        assert result == "sk-secret-key"
        mock_get_client.assert_called_once_with("test-project")
        mock_client.get_openai_api_key.assert_called_once_with("openai_key")
    
    @patch('config.config.get_secret_manager_client')
    def test_get_api_key_secret_manager_error(self, mock_get_client):
        """Test handling Secret Manager error."""
        mock_get_client.side_effect = SecretManagerError("Secret not found")
        
        config = OpenAIConfig(
            api_key="",
            use_secret_manager=True,
            secret_manager_project_id="test-project"
        )
        
        with pytest.raises(ValueError, match="Failed to retrieve API key from Secret Manager"):
            config.get_api_key()
    
    def test_get_api_key_no_key_available(self):
        """Test error when no API key is available."""
        config = OpenAIConfig(
            api_key="",
            use_secret_manager=False
        )
        
        with pytest.raises(ValueError, match="OpenAI API key is required"):
            config.get_api_key()
    
    def test_secret_manager_enabled_but_no_direct_key(self):
        """Test that Secret Manager can be enabled without direct API key."""
        # This should not raise an error during initialization
        config = OpenAIConfig(
            api_key="",
            use_secret_manager=True,
            secret_manager_project_id="test-project"
        )
        
        assert config.use_secret_manager is True
        assert config.api_key == ""


class TestLoggingConfig:
    """Test logging configuration."""
    
    def test_default_values(self):
        """Test default logging configuration values."""
        config = LoggingConfig()
        
        assert config.level == "INFO"
        assert config.file_path == "logs/openai_billing.log"
        assert "%(asctime)s" in config.format
    
    def test_custom_values(self):
        """Test custom logging configuration values."""
        config = LoggingConfig(
            level="DEBUG",
            file_path="custom/log/path.log",
            format="Custom format"
        )
        
        assert config.level == "DEBUG"
        assert config.file_path == "custom/log/path.log"
        assert config.format == "Custom format"


class TestScheduleConfig:
    """Test schedule configuration."""
    
    def test_default_values(self):
        """Test default schedule configuration values."""
        config = ScheduleConfig()
        
        assert config.default_run_time == "02:00"
        assert config.timezone == "UTC"
    
    def test_custom_values(self):
        """Test custom schedule configuration values."""
        config = ScheduleConfig(
            default_run_time="06:30",
            timezone="America/New_York"
        )
        
        assert config.default_run_time == "06:30"
        assert config.timezone == "America/New_York"


class TestAppConfigFromEnv:
    """Test AppConfig from_env method."""
    
    @patch('config.config.load_dotenv')
    @patch.dict(os.environ, {
        'OPENAI_API_KEY': 'sk-env-key',
        'OPENAI_ORGANIZATION_ID': 'org-env123',
        'BIGQUERY_PROJECT_ID': 'env-project',
        'BIGQUERY_DATASET_ID': 'env_dataset',
        'BIGQUERY_TABLE_ID': 'env_table',
        'LOG_LEVEL': 'DEBUG',
        'LOG_FILE_PATH': 'custom/log.log',
        'DEFAULT_RUN_TIME': '03:30',
        'TIMEZONE': 'Asia/Tokyo',
        'USE_SECRET_MANAGER': 'true',
        'SECRET_MANAGER_PROJECT_ID': 'secret-project',
        'OPENAI_API_KEY_SECRET_ID': 'custom_key_id',
        'OPENAI_ADMIN_API_KEY': 'sk-admin-env-key',
        'USE_ADMIN_KEY_FOR_USAGE': 'false'
    })
    def test_from_env_all_values(self, mock_load_dotenv):
        """Test loading all configuration values from environment."""
        config = AppConfig.from_env()
        
        # Test OpenAI config
        assert config.openai.api_key == 'sk-env-key'
        assert config.openai.organization_id == 'org-env123'
        assert config.openai.use_secret_manager is True
        assert config.openai.secret_manager_project_id == 'secret-project'
        assert config.openai.api_key_secret_id == 'custom_key_id'
        assert config.openai.admin_api_key == 'sk-admin-env-key'
        assert config.openai.use_admin_key_for_usage is False
        
        # Test BigQuery config
        assert config.bigquery.project_id == 'env-project'
        assert config.bigquery.dataset_id == 'env_dataset'
        assert config.bigquery.table_id == 'env_table'
        
        # Test logging config
        assert config.logging.level == 'DEBUG'
        assert config.logging.file_path == 'custom/log.log'
        
        # Test schedule config
        assert config.schedule.default_run_time == '03:30'
        assert config.schedule.timezone == 'Asia/Tokyo'
        
        mock_load_dotenv.assert_called_once()
    
    @patch('config.config.load_dotenv')
    @patch.dict(os.environ, {}, clear=True)
    def test_from_env_defaults(self, mock_load_dotenv):
        """Test loading default values when environment variables are not set."""
        config = AppConfig.from_env()
        
        # Test defaults
        assert config.openai.api_key == ''
        assert config.openai.organization_id is None
        assert config.openai.use_secret_manager is False
        assert config.openai.secret_manager_project_id == 'capable-blend-244100'  # Default
        assert config.openai.api_key_secret_id == 'open_ai_api_key'
        assert config.openai.admin_api_key is None
        assert config.openai.use_admin_key_for_usage is True
        
        assert config.bigquery.project_id == ''
        assert config.bigquery.dataset_id == 'openai_billing'
        assert config.bigquery.table_id == 'daily_usage'
        assert config.bigquery.location == 'US'
        
        assert config.logging.level == 'INFO'
        assert config.logging.file_path == 'logs/openai_billing.log'
        
        assert config.schedule.default_run_time == '02:00'
        assert config.schedule.timezone == 'UTC'


class TestAppConfigValidation:
    """Test AppConfig validation method."""
    
    def test_validation_success_direct_api_key(self):
        """Test successful validation with direct API key."""
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="sk-valid-key",
                use_secret_manager=False
            ),
            bigquery=BigQueryConfig(
                project_id="test-project",
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        assert config.validate() is True
    
    @patch('config.config.get_secret_manager_client')
    def test_validation_success_secret_manager(self, mock_get_client):
        """Test successful validation with Secret Manager."""
        mock_client = Mock()
        mock_client.get_openai_api_key.return_value = "sk-secret-key"
        mock_get_client.return_value = mock_client
        
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="",
                use_secret_manager=True,
                secret_manager_project_id="test-project"
            ),
            bigquery=BigQueryConfig(
                project_id="test-project",
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        assert config.validate() is True
    
    def test_validation_failure_missing_api_key(self):
        """Test validation failure with missing API key."""
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="",
                use_secret_manager=False
            ),
            bigquery=BigQueryConfig(
                project_id="test-project",
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        assert config.validate() is False
    
    def test_validation_failure_missing_bigquery_config(self):
        """Test validation failure with missing BigQuery config."""
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="sk-valid-key",
                use_secret_manager=False
            ),
            bigquery=BigQueryConfig(
                project_id="",  # Missing required field
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        assert config.validate() is False
    
    @patch('config.config.get_secret_manager_client')
    def test_validation_failure_secret_manager_error(self, mock_get_client):
        """Test validation failure with Secret Manager error."""
        mock_get_client.side_effect = SecretManagerError("Access denied")
        
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="",
                use_secret_manager=True,
                secret_manager_project_id="test-project"
            ),
            bigquery=BigQueryConfig(
                project_id="test-project",
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        assert config.validate() is False
    
    def test_validation_exception_handling(self):
        """Test validation exception handling."""
        # Create config with invalid post_init that will raise exception
        config = AppConfig(
            openai=OpenAIConfig(
                api_key="sk-valid-key",
                use_secret_manager=False
            ),
            bigquery=BigQueryConfig(
                project_id="test-project",
                dataset_id="test_dataset",
                table_id="test_table"
            ),
            logging=LoggingConfig(),
            schedule=ScheduleConfig()
        )
        
        # Mock the post_init to raise an exception
        with patch.object(config.openai, '__post_init__', side_effect=ValueError("Test error")):
            assert config.validate() is False


class TestConfigurationEdgeCases:
    """Test configuration edge cases and error scenarios."""
    
    def test_openai_config_with_whitespace_api_key(self):
        """Test OpenAI config with whitespace-only API key."""
        with pytest.raises(ValueError):
            OpenAIConfig(api_key="   \n\t   ", use_secret_manager=False)
    
    def test_bigquery_config_with_special_characters(self):
        """Test BigQuery config with special characters in IDs."""
        config = BigQueryConfig(
            project_id="test-project-123",
            dataset_id="test_dataset_2024",
            table_id="daily_usage_v2",
            location="EU"
        )
        
        assert config.project_id == "test-project-123"
        assert config.dataset_id == "test_dataset_2024"
        assert config.table_id == "daily_usage_v2"
        assert config.location == "EU"
    
    def test_app_config_partial_environment(self):
        """Test AppConfig with partially set environment variables."""
        with patch.dict(os.environ, {
            'OPENAI_API_KEY': 'sk-partial-key',
            'BIGQUERY_PROJECT_ID': 'partial-project'
            # Missing other required variables
        }, clear=True):
            config = AppConfig.from_env()
            
            # Should use provided values and defaults
            assert config.openai.api_key == 'sk-partial-key'
            assert config.bigquery.project_id == 'partial-project'
            assert config.bigquery.dataset_id == 'openai_billing'  # Default
            assert config.bigquery.table_id == 'daily_usage'  # Default