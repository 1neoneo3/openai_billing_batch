"""
Tests for BigQuery client.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from google.cloud import bigquery
from google.cloud.exceptions import NotFound

from clients.bigquery_client import BigQueryClient


class TestBigQueryClientInitialization:
    """Test BigQuery client initialization."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_init_with_valid_parameters(self, mock_client_class):
        """Test initialization with valid parameters."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        assert client.project_id == "test-project"
        assert client.dataset_id == "test_dataset"
        assert client.table_id == "test_table"
        assert client.table_ref == "test-project.test_dataset.test_table"
        assert client.client == mock_client
        
        mock_client_class.assert_called_once_with(project="test-project")


class TestCreateDatasetIfNotExists:
    """Test create dataset if not exists method."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_dataset_already_exists(self, mock_client_class):
        """Test when dataset already exists."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock dataset exists
        mock_dataset = Mock()
        mock_client.get_dataset.return_value = mock_dataset
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_dataset_if_not_exists()
        
        mock_client.dataset.assert_called_once_with("test_dataset")
        mock_client.get_dataset.assert_called_once()
        mock_client.create_dataset.assert_not_called()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_dataset_does_not_exist_create_new(self, mock_client_class):
        """Test creating new dataset when it doesn't exist."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock dataset doesn't exist
        mock_client.get_dataset.side_effect = NotFound("Dataset not found")
        
        # Mock dataset creation
        mock_dataset = Mock()
        mock_client.create_dataset.return_value = mock_dataset
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_dataset_if_not_exists()
        
        mock_client.get_dataset.assert_called_once()
        mock_client.create_dataset.assert_called_once()
        
        # Verify dataset configuration
        call_args = mock_client.create_dataset.call_args[0][0]
        assert call_args.location == "US"


class TestCreateTableIfNotExists:
    """Test create table if not exists method."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_table_already_exists(self, mock_client_class):
        """Test when table already exists."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock table exists
        mock_table = Mock()
        mock_client.get_table.return_value = mock_table
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_table_if_not_exists()
        
        mock_client.get_table.assert_called_once_with("test-project.test_dataset.test_table")
        mock_client.create_table.assert_not_called()
    
    @patch('clients.bigquery_client.bigquery.Client')
    @patch('clients.bigquery_client.bigquery.SchemaField')
    @patch('clients.bigquery_client.bigquery.Table')
    @patch('clients.bigquery_client.bigquery.TimePartitioning')
    def test_table_does_not_exist_create_new(self, mock_time_partitioning, mock_table_class, 
                                            mock_schema_field, mock_client_class):
        """Test creating new table when it doesn't exist."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock table doesn't exist
        mock_client.get_table.side_effect = NotFound("Table not found")
        
        # Mock table creation components
        mock_schema_field.return_value = Mock()
        mock_table = Mock()
        mock_table_class.return_value = mock_table
        mock_partitioning = Mock()
        mock_time_partitioning.return_value = mock_partitioning
        
        # Mock successful table creation
        mock_client.create_table.return_value = mock_table
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_table_if_not_exists()
        
        mock_client.get_table.assert_called_once_with("test-project.test_dataset.test_table")
        mock_client.create_table.assert_called_once_with(mock_table)
        
        # Verify schema fields were created
        assert mock_schema_field.call_count > 0
        
        # Verify table partitioning was set
        assert mock_table.time_partitioning == mock_partitioning
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_schema_field_configuration(self, mock_client_class):
        """Test that schema fields are configured correctly."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.get_table.side_effect = NotFound("Table not found")
        mock_client.create_table.return_value = Mock()
        
        with patch('clients.bigquery_client.bigquery.SchemaField') as mock_schema_field:
            with patch('clients.bigquery_client.bigquery.Table') as mock_table_class:
                mock_table = Mock()
                mock_table_class.return_value = mock_table
                
                client = BigQueryClient("test-project", "test_dataset", "test_table")
                client.create_table_if_not_exists()
                
                # Verify essential schema fields are present
                schema_calls = [call[0] for call in mock_schema_field.call_args_list]
                field_names = [call[0] for call in schema_calls]
                
                expected_fields = ["date", "object_type", "created_at", "data_type"]
                for field in expected_fields:
                    assert field in field_names


class TestInsertUsageData:
    """Test insert usage data method."""
    
    def setup_method(self):
        """Setup for insert usage data tests."""
        self.sample_usage_data = {
            'completions': [
                {
                    'date': '2024-08-15',
                    'object_type': 'completion',
                    'aggregation_timestamp': '2024-08-15T10:00:00Z',
                    'n_requests': 10,
                    'operation': 'completion',
                    'snapshot_id': 'snap123',
                    'n_context_tokens_total': 1000,
                    'n_generated_tokens_total': 500,
                    'cost_usd': 0.05,
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ],
            'images': [
                {
                    'date': '2024-08-15',
                    'object_type': 'image',
                    'aggregation_timestamp': '2024-08-15T10:00:00Z',
                    'n_requests': 5,
                    'operation': 'image_generation',
                    'snapshot_id': 'snap456',
                    'num_images': 5,
                    'width': 1024,
                    'height': 1024,
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ]
        }
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_successful_data_insertion(self, mock_client_class):
        """Test successful data insertion."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock table and successful insertion
        mock_table = Mock()
        mock_client.get_table.return_value = mock_table
        mock_client.insert_rows_json.return_value = []  # No errors
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Mock the create methods
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        result = client.insert_usage_data(self.sample_usage_data)
        
        assert result is True
        
        # Verify create methods were called
        client.create_dataset_if_not_exists.assert_called_once()
        client.create_table_if_not_exists.assert_called_once()
        
        # Verify data insertion
        mock_client.insert_rows_json.assert_called_once()
        inserted_rows = mock_client.insert_rows_json.call_args[0][1]
        
        # Should have 2 rows (1 completion + 1 image)
        assert len(inserted_rows) == 2
        
        # Verify completion row
        completion_row = next(row for row in inserted_rows if row['data_type'] == 'completions')
        assert completion_row['date'] == '2024-08-15'
        assert completion_row['n_context_tokens_total'] == 1000
        assert completion_row['n_generated_tokens_total'] == 500
        assert completion_row['num_images'] is None
        
        # Verify image row
        image_row = next(row for row in inserted_rows if row['data_type'] == 'images')
        assert image_row['date'] == '2024-08-15'
        assert image_row['num_images'] == 5
        assert image_row['width'] == 1024
        assert image_row['height'] == 1024
        assert image_row['n_context_tokens_total'] is None
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_insertion_with_errors(self, mock_client_class):
        """Test data insertion with BigQuery errors."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock table and insertion errors
        mock_table = Mock()
        mock_client.get_table.return_value = mock_table
        mock_client.insert_rows_json.return_value = [{"error": "Invalid data"}]
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Mock the create methods
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        result = client.insert_usage_data(self.sample_usage_data)
        
        assert result is False
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_insertion_with_empty_data(self, mock_client_class):
        """Test data insertion with empty data."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Mock the create methods
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        empty_data = {'completions': [], 'images': []}
        result = client.insert_usage_data(empty_data)
        
        assert result is True
        mock_client.insert_rows_json.assert_not_called()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_insertion_with_missing_keys(self, mock_client_class):
        """Test data insertion with missing data keys."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Mock the create methods
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        incomplete_data = {}  # Missing completions and images keys
        result = client.insert_usage_data(incomplete_data)
        
        assert result is True
        mock_client.insert_rows_json.assert_not_called()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_insertion_exception_handling(self, mock_client_class):
        """Test exception handling during data insertion."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock exception during insertion
        mock_client.insert_rows_json.side_effect = Exception("BigQuery error")
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Mock the create methods
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        result = client.insert_usage_data(self.sample_usage_data)
        
        assert result is False


class TestCheckExistingData:
    """Test check existing data method."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_data_exists(self, mock_client_class):
        """Test when data exists for the date."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock query result with existing data
        mock_job = Mock()
        mock_result = Mock()
        mock_result.count = 5
        mock_job.result.return_value = [mock_result]
        mock_client.query.return_value = mock_job
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        result = client.check_existing_data("2024-08-15")
        
        assert result is True
        
        # Verify query was called with correct SQL
        mock_client.query.assert_called_once()
        query_sql = mock_client.query.call_args[0][0]
        assert "test-project.test_dataset.test_table" in query_sql
        assert "date = '2024-08-15'" in query_sql
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_data_does_not_exist(self, mock_client_class):
        """Test when no data exists for the date."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock query result with no existing data
        mock_job = Mock()
        mock_result = Mock()
        mock_result.count = 0
        mock_job.result.return_value = [mock_result]
        mock_client.query.return_value = mock_job
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        result = client.check_existing_data("2024-08-15")
        
        assert result is False
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_check_existing_data_exception(self, mock_client_class):
        """Test exception handling in check existing data."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock query exception
        mock_client.query.side_effect = Exception("Query error")
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        result = client.check_existing_data("2024-08-15")
        
        assert result is False


class TestDeleteExistingData:
    """Test delete existing data method."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_successful_data_deletion(self, mock_client_class):
        """Test successful data deletion."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock successful query execution
        mock_job = Mock()
        mock_job.result.return_value = None
        mock_client.query.return_value = mock_job
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        result = client.delete_existing_data("2024-08-15")
        
        assert result is True
        
        # Verify query was called with correct DELETE SQL
        mock_client.query.assert_called_once()
        query_sql = mock_client.query.call_args[0][0]
        assert "DELETE FROM" in query_sql
        assert "test-project.test_dataset.test_table" in query_sql
        assert "date = '2024-08-15'" in query_sql
        
        # Verify result was awaited
        mock_job.result.assert_called_once()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_delete_data_exception(self, mock_client_class):
        """Test exception handling in delete existing data."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock query exception
        mock_client.query.side_effect = Exception("Delete error")
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        result = client.delete_existing_data("2024-08-15")
        
        assert result is False


class TestBigQueryClientIntegration:
    """Test BigQuery client integration scenarios."""
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_full_workflow_new_data(self, mock_client_class):
        """Test full workflow with new data."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Setup mocks for full workflow
        # Dataset and table don't exist
        mock_client.get_dataset.side_effect = NotFound("Dataset not found")
        mock_client.get_table.side_effect = NotFound("Table not found")
        
        # Creation succeeds
        mock_client.create_dataset.return_value = Mock()
        mock_client.create_table.return_value = Mock()
        
        # No existing data
        mock_job_check = Mock()
        mock_result_check = Mock()
        mock_result_check.count = 0
        mock_job_check.result.return_value = [mock_result_check]
        
        # Successful insertion
        mock_client.insert_rows_json.return_value = []
        
        mock_client.query.return_value = mock_job_check
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        # Test data
        test_data = {
            'completions': [
                {
                    'date': '2024-08-15',
                    'object_type': 'completion',
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ],
            'images': []
        }
        
        # Check existing data (should be False)
        exists = client.check_existing_data("2024-08-15")
        assert exists is False
        
        # Insert data (should succeed)
        success = client.insert_usage_data(test_data)
        assert success is True
        
        # Verify all components were called
        mock_client.create_dataset.assert_called_once()
        mock_client.create_table.assert_called_once()
        mock_client.insert_rows_json.assert_called_once()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_full_workflow_replace_existing_data(self, mock_client_class):
        """Test full workflow replacing existing data."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Dataset and table exist
        mock_client.get_dataset.return_value = Mock()
        mock_client.get_table.return_value = Mock()
        
        # Existing data found
        mock_job_check = Mock()
        mock_result_check = Mock()
        mock_result_check.count = 5
        mock_job_check.result.return_value = [mock_result_check]
        
        # Successful deletion
        mock_job_delete = Mock()
        mock_job_delete.result.return_value = None
        
        # Successful insertion
        mock_client.insert_rows_json.return_value = []
        
        # Mock query calls for check and delete
        mock_client.query.side_effect = [mock_job_check, mock_job_delete]
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        
        test_data = {
            'completions': [
                {
                    'date': '2024-08-15',
                    'object_type': 'completion',
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ],
            'images': []
        }
        
        # Check existing data (should be True)
        exists = client.check_existing_data("2024-08-15")
        assert exists is True
        
        # Delete existing data (should succeed)
        deleted = client.delete_existing_data("2024-08-15")
        assert deleted is True
        
        # Insert new data (should succeed)
        success = client.insert_usage_data(test_data)
        assert success is True
        
        # Verify create methods were not called (resources exist)
        mock_client.create_dataset.assert_not_called()
        mock_client.create_table.assert_not_called()
        
        # Verify operations were called
        assert mock_client.query.call_count == 2  # check + delete
        mock_client.insert_rows_json.assert_called_once()
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_data_transformation_completions(self, mock_client_class):
        """Test data transformation for completions records."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.get_table.return_value = Mock()
        mock_client.insert_rows_json.return_value = []
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        test_data = {
            'completions': [
                {
                    'date': '2024-08-15',
                    'object_type': 'completion',
                    'aggregation_timestamp': '2024-08-15T10:00:00Z',
                    'n_requests': 100,
                    'operation': 'chat_completion',
                    'snapshot_id': 'snap123',
                    'n_context_tokens_total': 5000,
                    'n_generated_tokens_total': 2000,
                    'cost_usd': 0.75,
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ],
            'images': []
        }
        
        client.insert_usage_data(test_data)
        
        # Get the transformed row
        inserted_rows = mock_client.insert_rows_json.call_args[0][1]
        completion_row = inserted_rows[0]
        
        # Verify completion-specific fields
        assert completion_row['data_type'] == 'completions'
        assert completion_row['n_context_tokens_total'] == 5000
        assert completion_row['n_generated_tokens_total'] == 2000
        assert completion_row['cost_usd'] == 0.75
        
        # Verify image fields are None
        assert completion_row['num_images'] is None
        assert completion_row['width'] is None
        assert completion_row['height'] is None
    
    @patch('clients.bigquery_client.bigquery.Client')
    def test_data_transformation_images(self, mock_client_class):
        """Test data transformation for images records."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_client.get_table.return_value = Mock()
        mock_client.insert_rows_json.return_value = []
        
        client = BigQueryClient("test-project", "test_dataset", "test_table")
        client.create_dataset_if_not_exists = Mock()
        client.create_table_if_not_exists = Mock()
        
        test_data = {
            'completions': [],
            'images': [
                {
                    'date': '2024-08-15',
                    'object_type': 'image',
                    'aggregation_timestamp': '2024-08-15T10:00:00Z',
                    'n_requests': 20,
                    'operation': 'image_generation',
                    'snapshot_id': 'snap456',
                    'num_images': 20,
                    'width': 1024,
                    'height': 1024,
                    'created_at': '2024-08-15T10:00:00Z'
                }
            ]
        }
        
        client.insert_usage_data(test_data)
        
        # Get the transformed row
        inserted_rows = mock_client.insert_rows_json.call_args[0][1]
        image_row = inserted_rows[0]
        
        # Verify image-specific fields
        assert image_row['data_type'] == 'images'
        assert image_row['num_images'] == 20
        assert image_row['width'] == 1024
        assert image_row['height'] == 1024
        
        # Verify completion fields are None
        assert image_row['n_context_tokens_total'] is None
        assert image_row['n_generated_tokens_total'] is None
        assert image_row['cost_usd'] is None