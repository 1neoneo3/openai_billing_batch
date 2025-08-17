"""
Google Secret Manager client for retrieving API keys and secrets.
"""
import logging
from typing import Optional, Union
from google.cloud import secretmanager
from google.api_core import exceptions as gcp_exceptions

logger = logging.getLogger(__name__)


class SecretManagerClient:
    """Client for Google Secret Manager operations."""
    
    def __init__(self, project_id: str):
        """
        Initialize Secret Manager client.
        
        Args:
            project_id: GCP project ID
        """
        self.project_id = project_id
        self.client = secretmanager.SecretManagerServiceClient()
    
    def get_secret(self, secret_id: str, version: str = "latest") -> str:
        """
        Retrieve a secret from Google Secret Manager.
        
        Args:
            secret_id: Secret identifier
            version: Secret version (default: "latest")
            
        Returns:
            Secret value as string
            
        Raises:
            SecretManagerError: If secret retrieval fails
        """
        try:
            # Build the resource name
            name = f"projects/{self.project_id}/secrets/{secret_id}/versions/{version}"
            
            # Access the secret version
            response = self.client.access_secret_version(request={"name": name})
            
            # Decode the secret payload
            secret_value = response.payload.data.decode("UTF-8")
            
            logger.info(f"Successfully retrieved secret: {secret_id}")
            return secret_value
            
        except gcp_exceptions.NotFound:
            error_msg = f"Secret not found: {secret_id} in project {self.project_id}"
            logger.error(error_msg)
            raise SecretManagerError(error_msg)
            
        except gcp_exceptions.PermissionDenied:
            error_msg = f"Permission denied accessing secret: {secret_id}"
            logger.error(error_msg)
            raise SecretManagerError(error_msg)
            
        except Exception as e:
            error_msg = f"Failed to retrieve secret {secret_id}: {str(e)}"
            logger.error(error_msg)
            raise SecretManagerError(error_msg)
    
    def get_openai_api_key(self, secret_id: str = "open_ai_api_key", version: str = "latest") -> str:
        """
        Retrieve OpenAI API key from Secret Manager.
        
        Args:
            secret_id: Secret ID for OpenAI API key (default: "open_ai_api_key")
            
        Returns:
            OpenAI API key
            
        Raises:
            SecretManagerError: If API key retrieval fails
        """
        try:
            api_key = self.get_secret(secret_id, version)
            
            if not api_key or not api_key.strip():
                raise SecretManagerError(f"OpenAI API key is empty or invalid: {secret_id}")
            
            # Basic validation - OpenAI API keys start with 'sk-'
            if not api_key.startswith('sk-'):
                logger.warning(f"OpenAI API key format appears invalid: {secret_id}")
            
            return api_key.strip()
            
        except SecretManagerError:
            raise
        except Exception as e:
            error_msg = f"Failed to retrieve OpenAI API key: {str(e)}"
            logger.error(error_msg)
            raise SecretManagerError(error_msg)


class SecretManagerError(Exception):
    """Custom exception for Secret Manager operations."""
    pass


def get_secret_manager_client(project_id: Optional[str] = None) -> SecretManagerClient:
    """
    Factory function to create Secret Manager client.
    
    Args:
        project_id: GCP project ID. If None, uses default project.
        
    Returns:
        SecretManagerClient instance
        
    Raises:
        SecretManagerError: If client creation fails
    """
    try:
        if not project_id:
            # Try to get project ID from environment or metadata
            from google.auth import default
            _, project_id = default()
        
        if not project_id:
            raise SecretManagerError("Project ID is required for Secret Manager")
        
        return SecretManagerClient(project_id)
        
    except Exception as e:
        error_msg = f"Failed to create Secret Manager client: {str(e)}"
        logger.error(error_msg)
        raise SecretManagerError(error_msg)