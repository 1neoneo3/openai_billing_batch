"""
Tests for Google Secret Manager client.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from google.api_core import exceptions as gcp_exceptions

from clients.secret_manager import SecretManagerClient, SecretManagerError, get_secret_manager_client


class TestSecretManagerClientInitialization:
    """Test Secret Manager client initialization."""
    
    def test_init_with_project_id(self):
        """Test initialization with project ID."""
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            
            client = SecretManagerClient("test-project")
            
            assert client.project_id == "test-project"
            assert client.client == mock_client
            mock_client_class.assert_called_once()


class TestGetSecret:
    """Test get secret method."""
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_successful_secret_retrieval(self, mock_client_class):
        """Test successful secret retrieval."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock response
        mock_response = Mock()
        mock_response.payload.data = b"secret-value"
        mock_client.access_secret_version.return_value = mock_response
        
        client = SecretManagerClient("test-project")
        result = client.get_secret("test-secret")
        
        assert result == "secret-value"
        
        # Verify correct API call
        expected_name = "projects/test-project/secrets/test-secret/versions/latest"
        mock_client.access_secret_version.assert_called_once_with(request={"name": expected_name})
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_secret_retrieval_with_version(self, mock_client_class):
        """Test secret retrieval with specific version."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock response
        mock_response = Mock()
        mock_response.payload.data = b"versioned-secret"
        mock_client.access_secret_version.return_value = mock_response
        
        client = SecretManagerClient("test-project")
        result = client.get_secret("test-secret", version="2")
        
        assert result == "versioned-secret"
        
        # Verify correct API call with version
        expected_name = "projects/test-project/secrets/test-secret/versions/2"
        mock_client.access_secret_version.assert_called_once_with(request={"name": expected_name})
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_secret_not_found_error(self, mock_client_class):
        """Test secret not found error."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.access_secret_version.side_effect = gcp_exceptions.NotFound("Secret not found")
        
        client = SecretManagerClient("test-project")
        
        with pytest.raises(SecretManagerError, match="Secret not found: test-secret in project test-project"):
            client.get_secret("test-secret")
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_permission_denied_error(self, mock_client_class):
        """Test permission denied error."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.access_secret_version.side_effect = gcp_exceptions.PermissionDenied("Access denied")
        
        client = SecretManagerClient("test-project")
        
        with pytest.raises(SecretManagerError, match="Permission denied accessing secret: test-secret"):
            client.get_secret("test-secret")
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_generic_exception_handling(self, mock_client_class):
        """Test generic exception handling."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.access_secret_version.side_effect = Exception("Generic error")
        
        client = SecretManagerClient("test-project")
        
        with pytest.raises(SecretManagerError, match="Failed to retrieve secret test-secret: Generic error"):
            client.get_secret("test-secret")
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_unicode_secret_handling(self, mock_client_class):
        """Test handling of unicode secrets."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock response with unicode data
        mock_response = Mock()
        mock_response.payload.data = "unicode-秘密-🔐".encode('utf-8')
        mock_client.access_secret_version.return_value = mock_response
        
        client = SecretManagerClient("test-project")
        result = client.get_secret("unicode-secret")
        
        assert result == "unicode-秘密-🔐"


class TestGetOpenAIAPIKey:
    """Test get OpenAI API key method."""
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_successful_api_key_retrieval(self, mock_get_secret):
        """Test successful OpenAI API key retrieval."""
        mock_get_secret.return_value = "sk-test-api-key-123"
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            result = client.get_openai_api_key()
        
        assert result == "sk-test-api-key-123"
        mock_get_secret.assert_called_once_with("open_ai_api_key", "latest")
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_api_key_retrieval_with_custom_secret_id(self, mock_get_secret):
        """Test API key retrieval with custom secret ID."""
        mock_get_secret.return_value = "sk-custom-api-key"
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            result = client.get_openai_api_key("custom_openai_key")
        
        assert result == "sk-custom-api-key"
        mock_get_secret.assert_called_once_with("custom_openai_key", "latest")
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_api_key_retrieval_with_version(self, mock_get_secret):
        """Test API key retrieval with specific version."""
        mock_get_secret.return_value = "sk-versioned-api-key"
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            result = client.get_openai_api_key("openai_key", "3")
        
        assert result == "sk-versioned-api-key"
        mock_get_secret.assert_called_once_with("openai_key", "3")
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_empty_api_key_error(self, mock_get_secret):
        """Test error when API key is empty."""
        mock_get_secret.return_value = ""
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            
            with pytest.raises(SecretManagerError, match="OpenAI API key is empty or invalid"):
                client.get_openai_api_key()
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_whitespace_only_api_key_error(self, mock_get_secret):
        """Test error when API key contains only whitespace."""
        mock_get_secret.return_value = "   \n\t   "
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            
            with pytest.raises(SecretManagerError, match="OpenAI API key is empty or invalid"):
                client.get_openai_api_key()
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_invalid_api_key_format_warning(self, mock_get_secret):
        """Test warning for invalid API key format."""
        mock_get_secret.return_value = "invalid-key-format"
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            
            with patch('clients.secret_manager.logger.warning') as mock_warning:
                result = client.get_openai_api_key()
                
                assert result == "invalid-key-format"
                mock_warning.assert_called_once()
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_api_key_stripped_of_whitespace(self, mock_get_secret):
        """Test that API key is stripped of leading/trailing whitespace."""
        mock_get_secret.return_value = "  sk-test-api-key  \n"
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            result = client.get_openai_api_key()
        
        assert result == "sk-test-api-key"
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_secret_manager_error_propagation(self, mock_get_secret):
        """Test that SecretManagerError from get_secret is propagated."""
        mock_get_secret.side_effect = SecretManagerError("Secret not found")
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            
            with pytest.raises(SecretManagerError, match="Secret not found"):
                client.get_openai_api_key()
    
    @patch.object(SecretManagerClient, 'get_secret')
    def test_generic_exception_in_api_key_retrieval(self, mock_get_secret):
        """Test generic exception handling in API key retrieval."""
        mock_get_secret.side_effect = Exception("Generic error")
        
        with patch('clients.secret_manager.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient("test-project")
            
            with pytest.raises(SecretManagerError, match="Failed to retrieve OpenAI API key: Generic error"):
                client.get_openai_api_key()


class TestGetSecretManagerClient:
    """Test get_secret_manager_client factory function."""
    
    @patch('clients.secret_manager.SecretManagerClient')
    def test_create_client_with_project_id(self, mock_client_class):
        """Test creating client with explicit project ID."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        result = get_secret_manager_client("test-project")
        
        assert result == mock_client
        mock_client_class.assert_called_once_with("test-project")
    
    @patch('clients.secret_manager.default')
    @patch('clients.secret_manager.SecretManagerClient')
    def test_create_client_with_default_project(self, mock_client_class, mock_default):
        """Test creating client with default project ID."""
        mock_default.return_value = (None, "default-project")
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        result = get_secret_manager_client()
        
        assert result == mock_client
        mock_client_class.assert_called_once_with("default-project")
    
    @patch('clients.secret_manager.default')
    def test_create_client_no_project_id_error(self, mock_default):
        """Test error when no project ID can be determined."""
        mock_default.return_value = (None, None)
        
        with pytest.raises(SecretManagerError, match="Project ID is required for Secret Manager"):
            get_secret_manager_client()
    
    @patch('clients.secret_manager.default')
    def test_create_client_auth_exception(self, mock_default):
        """Test exception handling during client creation."""
        mock_default.side_effect = Exception("Auth error")
        
        with pytest.raises(SecretManagerError, match="Failed to create Secret Manager client: Auth error"):
            get_secret_manager_client()
    
    @patch('clients.secret_manager.SecretManagerClient')
    def test_create_client_exception_in_constructor(self, mock_client_class):
        """Test exception handling during client constructor."""
        mock_client_class.side_effect = Exception("Constructor error")
        
        with pytest.raises(SecretManagerError, match="Failed to create Secret Manager client: Constructor error"):
            get_secret_manager_client("test-project")


class TestSecretManagerErrorException:
    """Test SecretManagerError custom exception."""
    
    def test_secret_manager_error_inheritance(self):
        """Test that SecretManagerError inherits from Exception."""
        error = SecretManagerError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_secret_manager_error_with_message(self):
        """Test SecretManagerError with custom message."""
        message = "Custom error message"
        error = SecretManagerError(message)
        assert str(error) == message
    
    def test_secret_manager_error_reraise(self):
        """Test re-raising SecretManagerError."""
        try:
            raise SecretManagerError("Original error")
        except SecretManagerError as e:
            # Re-raise with additional context
            with pytest.raises(SecretManagerError, match="Original error"):
                raise e


class TestSecretManagerIntegration:
    """Test Secret Manager integration scenarios."""
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_multiple_secret_retrieval(self, mock_client_class):
        """Test retrieving multiple secrets."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock different responses for different secrets
        def mock_access_secret_version(request):
            name = request["name"]
            if "secret1" in name:
                response = Mock()
                response.payload.data = b"value1"
                return response
            elif "secret2" in name:
                response = Mock()
                response.payload.data = b"value2"
                return response
            else:
                raise gcp_exceptions.NotFound("Not found")
        
        mock_client.access_secret_version.side_effect = mock_access_secret_version
        
        client = SecretManagerClient("test-project")
        
        # Test multiple retrievals
        result1 = client.get_secret("secret1")
        result2 = client.get_secret("secret2")
        
        assert result1 == "value1"
        assert result2 == "value2"
        assert mock_client.access_secret_version.call_count == 2
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_concurrent_api_key_operations(self, mock_client_class):
        """Test concurrent API key operations."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock response for OpenAI API key
        mock_response = Mock()
        mock_response.payload.data = b"sk-concurrent-key"
        mock_client.access_secret_version.return_value = mock_response
        
        client = SecretManagerClient("test-project")
        
        # Simulate concurrent calls
        key1 = client.get_openai_api_key()
        key2 = client.get_openai_api_key("backup_key")
        
        assert key1 == "sk-concurrent-key"
        assert key2 == "sk-concurrent-key"
        assert mock_client.access_secret_version.call_count == 2
    
    @patch('clients.secret_manager.secretmanager.SecretManagerServiceClient')
    def test_error_recovery_scenario(self, mock_client_class):
        """Test error recovery in practical scenario."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # First call fails, second succeeds
        mock_response = Mock()
        mock_response.payload.data = b"sk-recovered-key"
        
        mock_client.access_secret_version.side_effect = [
            gcp_exceptions.DeadlineExceeded("Timeout"),
            mock_response
        ]
        
        client = SecretManagerClient("test-project")
        
        # First call should fail
        with pytest.raises(SecretManagerError):
            client.get_secret("flaky-secret")
        
        # Second call should succeed (simulating retry logic at higher level)
        result = client.get_secret("flaky-secret")
        assert result == "sk-recovered-key"