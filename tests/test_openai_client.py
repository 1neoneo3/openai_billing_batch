"""
Tests for OpenAI Usage API client.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import requests
from requests.exceptions import RequestException, HTTPError, Timeout

from clients.openai_client import OpenAIUsageClient


class TestOpenAIUsageClientInitialization:
    """Test OpenAI Usage client initialization."""
    
    def test_init_with_basic_config(self, mock_openai_config):
        """Test initialization with basic configuration."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        
        client = OpenAIUsageClient(mock_openai_config)
        
        assert client.api_key == "sk-test-key"
        assert client.organization_id == "org-test123"
        assert client.base_url == "https://api.openai.com/v1/organization"
        assert "Authorization" in client.headers
        assert "OpenAI-Organization" in client.headers
    
    def test_init_without_organization_id(self, mock_openai_config):
        """Test initialization without organization ID."""
        mock_openai_config.organization_id = None
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        
        client = OpenAIUsageClient(mock_openai_config)
        
        assert "OpenAI-Organization" not in client.headers
    
    def test_init_with_admin_key(self, mock_openai_config):
        """Test initialization with admin API key."""
        mock_openai_config.get_api_key.return_value = "sk-admin-key"
        
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_openai_config.get_api_key.assert_called_once_with(use_admin=True)


class TestSafeAPICall:
    """Test safe API call method."""
    
    @patch('clients.openai_client.requests.get')
    def test_successful_api_call(self, mock_get, mock_openai_config):
        """Test successful API call."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = client.safe_api_call("https://api.test.com", {"param": "value"})
        
        assert result == {"data": "test"}
        mock_get.assert_called_once_with(
            "https://api.test.com",
            headers=client.headers,
            params={"param": "value"},
            timeout=30
        )
    
    @patch('clients.openai_client.requests.get')
    def test_401_unauthorized_error(self, mock_get, mock_openai_config):
        """Test 401 unauthorized error handling."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_response = Mock()
        mock_response.status_code = 401
        mock_get.return_value = mock_response
        
        result = client.safe_api_call("https://api.test.com", {})
        
        assert result is None
    
    @patch('clients.openai_client.requests.get')
    def test_403_forbidden_error(self, mock_get, mock_openai_config):
        """Test 403 forbidden error handling."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_response = Mock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response
        
        result = client.safe_api_call("https://api.test.com", {})
        
        assert result is None
    
    @patch('clients.openai_client.requests.get')
    @patch('clients.openai_client.time.sleep')
    def test_429_rate_limit_with_retry(self, mock_sleep, mock_get, mock_openai_config):
        """Test 429 rate limit with successful retry."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # First call returns 429, second call succeeds
        mock_response_429 = Mock()
        mock_response_429.status_code = 429
        
        mock_response_200 = Mock()
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {"data": "success"}
        mock_response_200.raise_for_status.return_value = None
        
        mock_get.side_effect = [mock_response_429, mock_response_200]
        
        result = client.safe_api_call("https://api.test.com", {})
        
        assert result == {"data": "success"}
        assert mock_get.call_count == 2
        mock_sleep.assert_called_once_with(1)
    
    @patch('clients.openai_client.requests.get')
    @patch('clients.openai_client.time.sleep')
    def test_429_rate_limit_max_retries_exceeded(self, mock_sleep, mock_get, mock_openai_config):
        """Test 429 rate limit with max retries exceeded."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_response = Mock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response
        
        result = client.safe_api_call("https://api.test.com", {})
        
        assert result is None
        assert mock_get.call_count == 3  # Initial call + 2 retries
    
    @patch('clients.openai_client.requests.get')
    def test_http_error_exception(self, mock_get, mock_openai_config):
        """Test HTTP error exception handling."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = HTTPError("Server Error")
        mock_get.return_value = mock_response
        
        with pytest.raises(HTTPError):
            client.safe_api_call("https://api.test.com", {})
    
    @patch('clients.openai_client.requests.get')
    def test_request_exception(self, mock_get, mock_openai_config):
        """Test request exception handling."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_get.side_effect = RequestException("Network error")
        
        with pytest.raises(RequestException):
            client.safe_api_call("https://api.test.com", {})
    
    @patch('clients.openai_client.requests.get')
    def test_timeout_exception(self, mock_get, mock_openai_config):
        """Test timeout exception handling."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_get.side_effect = Timeout("Request timeout")
        
        with pytest.raises(Timeout):
            client.safe_api_call("https://api.test.com", {})


class TestGetDailyUsageCompletions:
    """Test get daily usage completions method."""
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_successful_completions_fetch(self, mock_safe_api_call, mock_openai_config, sample_completions_response, test_date):
        """Test successful completions usage fetch."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = sample_completions_response
        
        result = client.get_daily_usage_completions(test_date)
        
        assert len(result) == 1
        assert result[0]['date'] == '2024-08-15'
        assert result[0]['input_tokens'] == 1000
        assert result[0]['output_tokens'] == 500
        assert result[0]['project_id'] == 'proj_test123'
        
        # Verify API call parameters
        expected_start_time = int(test_date.timestamp())
        expected_end_time = int((test_date + timedelta(days=1)).timestamp())
        
        mock_safe_api_call.assert_called_once()
        call_args = mock_safe_api_call.call_args
        assert call_args[0][0].endswith('/usage/completions')
        assert call_args[0][1]['start_time'] == expected_start_time
        assert call_args[0][1]['end_time'] == expected_end_time
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_completions_fetch_with_grouping(self, mock_safe_api_call, mock_openai_config, sample_completions_response, test_date):
        """Test completions fetch with grouping parameters."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = sample_completions_response
        
        group_by = ['project_id', 'model']
        project_ids = ['proj_test123']
        
        result = client.get_daily_usage_completions(test_date, group_by=group_by, project_ids=project_ids)
        
        assert len(result) == 1
        
        # Verify API call parameters include grouping
        call_args = mock_safe_api_call.call_args
        assert call_args[0][1]['group_by'] == group_by
        assert call_args[0][1]['project_ids'] == project_ids
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_completions_fetch_api_failure_returns_mock_data(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test completions fetch returns mock data when API fails."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = None
        
        result = client.get_daily_usage_completions(test_date)
        
        assert len(result) == 1
        assert result[0]['date'] == '2024-08-15'
        assert result[0]['input_tokens'] == 0
        assert result[0]['output_tokens'] == 0
        assert result[0]['object_type'] == 'organization.usage.completions.result'
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_completions_fetch_exception_handling(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test exception handling in completions fetch."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.side_effect = Exception("API Error")
        
        with pytest.raises(Exception, match="API Error"):
            client.get_daily_usage_completions(test_date)


class TestGetDailyCosts:
    """Test get daily costs method."""
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_successful_costs_fetch(self, mock_safe_api_call, mock_openai_config, sample_costs_response, test_date):
        """Test successful costs fetch."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = sample_costs_response
        
        result = client.get_daily_costs(test_date)
        
        assert len(result) == 2
        assert result[0]['date'] == '2024-08-15'
        assert result[0]['amount']['value'] == 12.50
        assert result[0]['amount']['currency'] == 'usd'
        assert result[0]['line_item'] == 'Chat models'
        assert result[0]['project_id'] == 'proj_test123'
        
        # Verify second record
        assert result[1]['amount']['value'] == 5.75
        assert result[1]['line_item'] == 'Image models'
        assert result[1]['project_id'] == 'proj_test456'
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_fetch_api_failure_returns_mock_data(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test costs fetch returns mock data when API fails."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = None
        
        result = client.get_daily_costs(test_date)
        
        assert len(result) == 1
        assert result[0]['date'] == '2024-08-15'
        assert result[0]['amount']['value'] == 0.06
        assert result[0]['amount']['currency'] == 'usd'
        assert result[0]['line_item'] == 'Image models'
        assert result[0]['object_type'] == 'organization.costs.result'
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_fetch_exception_handling(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test exception handling in costs fetch."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.side_effect = Exception("Costs API Error")
        
        with pytest.raises(Exception, match="Costs API Error"):
            client.get_daily_costs(test_date)


class TestGetCostsWithPagination:
    """Test get costs with pagination method."""
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_pagination_single_page(self, mock_safe_api_call, mock_openai_config, sample_costs_response, test_date):
        """Test costs pagination with single page."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # Response indicates no more pages
        sample_costs_response['has_more'] = False
        mock_safe_api_call.return_value = sample_costs_response
        
        result = client.get_costs_with_pagination(test_date)
        
        assert len(result) == 2
        assert result[0]['page_number'] == 1
        assert result[1]['page_number'] == 1
        mock_safe_api_call.assert_called_once()
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_pagination_multiple_pages(self, mock_safe_api_call, mock_openai_config, sample_costs_response, test_date):
        """Test costs pagination with multiple pages."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # First page response
        page1_response = sample_costs_response.copy()
        page1_response['has_more'] = True
        page1_response['next_page'] = 'page2_cursor'
        
        # Second page response
        page2_response = {
            "object": "organization.costs",
            "data": [
                {
                    "start_time": 1692057600,
                    "end_time": 1692144000,
                    "results": [
                        {
                            "object": "organization.costs.result",
                            "amount": {"value": 8.25, "currency": "usd"},
                            "line_item": "Embeddings",
                            "project_id": "proj_test789"
                        }
                    ]
                }
            ],
            "has_more": False,
            "next_page": None
        }
        
        mock_safe_api_call.side_effect = [page1_response, page2_response]
        
        result = client.get_costs_with_pagination(test_date)
        
        assert len(result) == 3  # 2 from page 1 + 1 from page 2
        assert result[0]['page_number'] == 1
        assert result[2]['page_number'] == 2
        assert result[2]['amount_value'] == 8.25
        assert mock_safe_api_call.call_count == 2
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_pagination_with_project_filter(self, mock_safe_api_call, mock_openai_config, sample_costs_response, test_date):
        """Test costs pagination with project ID filter."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = sample_costs_response
        
        project_ids = ['proj_test123']
        result = client.get_costs_with_pagination(test_date, project_ids=project_ids)
        
        # Verify project filter was passed to API call
        call_args = mock_safe_api_call.call_args
        assert call_args[0][1]['project_ids'] == project_ids
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_pagination_api_failure(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test costs pagination when API call fails."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.return_value = None
        
        result = client.get_costs_with_pagination(test_date)
        
        assert result == []
    
    @patch.object(OpenAIUsageClient, 'safe_api_call')
    def test_costs_pagination_exception_handling(self, mock_safe_api_call, mock_openai_config, test_date):
        """Test exception handling in costs pagination."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        mock_safe_api_call.side_effect = Exception("Pagination Error")
        
        with pytest.raises(Exception, match="Pagination Error"):
            client.get_costs_with_pagination(test_date)


class TestCalculateCostsSummary:
    """Test calculate costs summary method."""
    
    def test_empty_records_summary(self, mock_openai_config):
        """Test summary calculation with empty records."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        result = client._calculate_costs_summary([])
        
        assert result['total_amount'] == 0.0
        assert result['currency'] == 'usd'
        assert result['record_count'] == 0
        assert result['by_line_item'] == {}
        assert result['by_project'] == {}
    
    def test_multiple_records_summary(self, mock_openai_config):
        """Test summary calculation with multiple records."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        cost_records = [
            {
                'amount_value': 12.50,
                'amount_currency': 'usd',
                'line_item': 'Chat models',
                'project_id': 'proj_test123'
            },
            {
                'amount_value': 5.75,
                'amount_currency': 'usd',
                'line_item': 'Image models',
                'project_id': 'proj_test123'
            },
            {
                'amount_value': 8.25,
                'amount_currency': 'usd',
                'line_item': 'Chat models',
                'project_id': 'proj_test456'
            }
        ]
        
        result = client._calculate_costs_summary(cost_records)
        
        assert result['total_amount'] == 26.5
        assert result['currency'] == 'usd'
        assert result['record_count'] == 3
        assert result['by_line_item']['Chat models'] == 20.75
        assert result['by_line_item']['Image models'] == 5.75
        assert result['by_project']['proj_test123'] == 18.25
        assert result['by_project']['proj_test456'] == 8.25


class TestGetPreviousDayData:
    """Test get previous day data method."""
    
    @patch.object(OpenAIUsageClient, 'get_daily_costs')
    @patch('clients.openai_client.datetime')
    def test_get_previous_day_data(self, mock_datetime, mock_get_daily_costs, mock_openai_config, sample_usage_data):
        """Test getting previous day data."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # Mock datetime.now() to return a fixed date
        mock_now = datetime(2024, 8, 16, 10, 0, 0)
        mock_datetime.now.return_value = mock_now
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        
        mock_get_daily_costs.return_value = sample_usage_data['costs']
        
        result = client.get_previous_day_data()
        
        assert 'costs' in result
        assert 'completions' in result
        assert 'images' in result
        assert len(result['costs']) == 1
        assert len(result['completions']) == 0  # Deprecated
        assert len(result['images']) == 0  # Deprecated
        
        # Verify get_daily_costs was called with yesterday's date
        expected_yesterday = mock_now - timedelta(days=1)
        mock_get_daily_costs.assert_called_once_with(expected_yesterday)


class TestGetComprehensivePreviousDayCosts:
    """Test get comprehensive previous day costs method."""
    
    @patch.object(OpenAIUsageClient, 'get_daily_costs')
    @patch.object(OpenAIUsageClient, 'get_costs_with_pagination_and_grouping')
    @patch.object(OpenAIUsageClient, '_calculate_costs_summary')
    @patch('clients.openai_client.datetime')
    def test_comprehensive_costs_fetch(self, mock_datetime, mock_summary, mock_paginated_costs, 
                                      mock_daily_costs, mock_openai_config, sample_usage_data):
        """Test comprehensive costs fetch with grouping and pagination."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # Mock datetime.now() to return a fixed date
        mock_now = datetime(2024, 8, 16, 10, 0, 0)
        mock_datetime.now.return_value = mock_now
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        
        mock_daily_costs.return_value = sample_usage_data['costs']
        mock_paginated_costs.return_value = sample_usage_data['costs'] * 2  # More detailed data
        mock_summary.return_value = {
            'total_amount': 25.0,
            'currency': 'usd',
            'record_count': 2
        }
        
        project_ids = ['proj_test123']
        group_by = ['project_id', 'line_item']
        
        result = client.get_comprehensive_previous_day_costs(project_ids=project_ids, group_by=group_by)
        
        assert 'costs' in result
        assert 'basic_costs' in result
        assert 'total_cost_records' in result
        assert 'date' in result
        assert 'project_ids_filter' in result
        assert 'group_by_fields' in result
        assert 'summary' in result
        
        assert result['total_cost_records'] == 2
        assert result['date'] == '2024-08-15'
        assert result['project_ids_filter'] == project_ids
        assert result['group_by_fields'] == group_by
        
        # Verify method calls
        expected_yesterday = mock_now - timedelta(days=1)
        mock_daily_costs.assert_called_once_with(expected_yesterday)
        mock_paginated_costs.assert_called_once_with(expected_yesterday, project_ids, group_by)
        mock_summary.assert_called_once()


class TestAPIParameterValidation:
    """Test API parameter validation and edge cases."""
    
    def test_date_parameter_conversion(self, mock_openai_config, test_date):
        """Test date parameter conversion to Unix timestamps."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # Test that date is properly converted to Unix timestamps
        with patch.object(client, 'safe_api_call') as mock_api_call:
            mock_api_call.return_value = {"data": []}
            
            client.get_daily_costs(test_date)
            
            call_args = mock_api_call.call_args[0][1]  # Get params
            expected_start = int(test_date.timestamp())
            expected_end = int((test_date + timedelta(days=1)).timestamp())
            
            assert call_args['start_time'] == expected_start
            assert call_args['end_time'] == expected_end
    
    def test_pagination_safety_limits(self, mock_openai_config, test_date):
        """Test pagination safety limits."""
        mock_openai_config.get_api_key.return_value = "sk-test-key"
        client = OpenAIUsageClient(mock_openai_config)
        
        # Create a response that always has more pages
        continuous_response = {
            "data": [{"start_time": 1692057600, "end_time": 1692144000, "results": []}],
            "has_more": True,
            "next_page": "always_next"
        }
        
        with patch.object(client, 'safe_api_call') as mock_api_call:
            mock_api_call.return_value = continuous_response
            
            result = client.get_costs_with_pagination(test_date)
            
            # Should stop at max_pages limit (10)
            assert mock_api_call.call_count == 10
            assert len(result) == 0  # No actual results in mock data