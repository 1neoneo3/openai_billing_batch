"""
Configuration management for OpenAI billing batch processor.
"""
import os
import logging
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv
from src.clients.secret_manager import get_secret_manager_client, SecretManagerError

logger = logging.getLogger(__name__)


@dataclass
class OpenAIConfig:
    """OpenAI API configuration."""
    api_key: str
    organization_id: Optional[str] = None
    use_secret_manager: bool = False
    secret_manager_project_id: Optional[str] = None
    api_key_secret_id: str = "open_ai_api_key"
    admin_api_key: Optional[str] = None
    use_admin_key_for_usage: bool = True
    
    def __post_init__(self):
        if not self.api_key and not self.use_secret_manager:
            raise ValueError("OpenAI API key is required or Secret Manager must be enabled")
    
    def get_api_key(self, use_admin: bool = False) -> str:
        """
        Get the OpenAI API key from either direct value or Secret Manager.
        
        Args:
            use_admin: If True, try to get admin API key for Usage API
        
        Returns:
            OpenAI API key
            
        Raises:
            ValueError: If API key cannot be retrieved
        """
        # For Usage API, prefer admin key if available and requested
        if use_admin and self.use_admin_key_for_usage and self.admin_api_key:
            return self.admin_api_key
            
        if self.use_secret_manager:
            try:
                secret_client = get_secret_manager_client(self.secret_manager_project_id)
                return secret_client.get_openai_api_key(self.api_key_secret_id)
            except SecretManagerError as e:
                logger.error(f"Failed to retrieve API key from Secret Manager: {e}")
                raise ValueError(f"Failed to retrieve API key from Secret Manager: {e}")
        else:
            if not self.api_key:
                raise ValueError("OpenAI API key is required")
            return self.api_key


@dataclass
class BigQueryConfig:
    """BigQuery configuration."""
    project_id: str
    dataset_id: str
    table_id: str
    location: str = "US"
    
    def __post_init__(self):
        if not all([self.project_id, self.dataset_id, self.table_id]):
            raise ValueError("BigQuery project_id, dataset_id, and table_id are required")


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    file_path: str = "logs/openai_billing.log"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


@dataclass
class ScheduleConfig:
    """Schedule configuration."""
    default_run_time: str = "02:00"
    timezone: str = "UTC"


@dataclass
class AppConfig:
    """Application configuration."""
    openai: OpenAIConfig
    bigquery: BigQueryConfig
    logging: LoggingConfig
    schedule: ScheduleConfig
    
    @classmethod
    def from_env(cls) -> 'AppConfig':
        """Create configuration from environment variables."""
        load_dotenv()
        
        # Determine if Secret Manager should be used
        use_secret_manager = os.getenv('USE_SECRET_MANAGER', 'false').lower() == 'true'
        secret_manager_project_id = os.getenv('SECRET_MANAGER_PROJECT_ID', 'capable-blend-244100')
        
        return cls(
            openai=OpenAIConfig(
                api_key=os.getenv('OPENAI_API_KEY', ''),
                organization_id=os.getenv('OPENAI_ORGANIZATION_ID'),
                use_secret_manager=use_secret_manager,
                secret_manager_project_id=secret_manager_project_id,
                api_key_secret_id=os.getenv('OPENAI_API_KEY_SECRET_ID', 'open_ai_api_key'),
                admin_api_key=os.getenv('OPENAI_ADMIN_API_KEY'),
                use_admin_key_for_usage=os.getenv('USE_ADMIN_KEY_FOR_USAGE', 'true').lower() == 'true'
            ),
            bigquery=BigQueryConfig(
                project_id=os.getenv('BIGQUERY_PROJECT_ID', ''),
                dataset_id=os.getenv('BIGQUERY_DATASET_ID', 'openai_billing'),
                table_id=os.getenv('BIGQUERY_TABLE_ID', 'daily_usage'),
                location=os.getenv('BIGQUERY_LOCATION', 'US')
            ),
            logging=LoggingConfig(
                level=os.getenv('LOG_LEVEL', 'INFO'),
                file_path=os.getenv('LOG_FILE_PATH', 'logs/openai_billing.log')
            ),
            schedule=ScheduleConfig(
                default_run_time=os.getenv('DEFAULT_RUN_TIME', '02:00'),
                timezone=os.getenv('TIMEZONE', 'UTC')
            )
        )
    
    def validate(self) -> bool:
        """
        Validate the configuration.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        try:
            # This will raise ValueError if any required fields are missing
            self.openai.__post_init__()
            self.bigquery.__post_init__()
            
            # Validate that we can actually get the API key
            if self.openai.use_secret_manager:
                try:
                    self.openai.get_api_key()
                except ValueError as e:
                    logger.error(f"Secret Manager API key validation failed: {e}")
                    print(f"Configuration validation error: {e}")
                    return False
            
            return True
        except ValueError as e:
            print(f"Configuration validation error: {e}")
            return False