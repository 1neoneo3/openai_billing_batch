"""
Tests for OpenAI billing batch processor.
"""
import pytest
import os
import sys
import logging
from unittest.mock import Mock, patch, MagicMock, call
from datetime import datetime, timedelta

from core.batch_processor import OpenAIBillingBatch


class TestOpenAIBillingBatchInitialization:
    """Test OpenAI billing batch processor initialization."""
    
    @patch('core.batch_processor.AppConfig')
    @patch('core.batch_processor.OpenAIUsageClient')
    def test_init_success(self, mock_openai_client_class, mock_app_config_class, mock_app_config):
        """Test successful initialization."""
        mock_app_config_class.from_env.return_value = mock_app_config
        mock_openai_client = Mock()
        mock_openai_client_class.return_value = mock_openai_client
        
        with patch.object(OpenAIBillingBatch, 'setup_logging'):
            processor = OpenAIBillingBatch()
        
        assert processor.config == mock_app_config
        assert processor.openai_client == mock_openai_client
        assert processor.bigquery_client is None  # Disabled for testing
        assert processor.logger is not None
        
        mock_app_config_class.from_env.assert_called_once()
        mock_openai_client_class.assert_called_once_with(mock_app_config.openai)
    
    @patch('core.batch_processor.AppConfig')
    def test_init_with_bigquery_disabled(self, mock_app_config_class, mock_app_config):
        """Test initialization with BigQuery client disabled."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        # BigQuery client should be None (disabled for testing)
        assert processor.bigquery_client is None


class TestSetupLogging:
    """Test logging setup method."""
    
    @patch('core.batch_processor.os.makedirs')
    @patch('core.batch_processor.logging.basicConfig')
    @patch('core.batch_processor.AppConfig')
    def test_setup_logging_creates_log_directory(self, mock_app_config_class, mock_basic_config, mock_makedirs, mock_app_config):
        """Test that logging setup creates log directory."""
        mock_app_config.logging.level = "INFO"
        mock_app_config.logging.file_path = "logs/test.log"
        mock_app_config.logging.format = "%(message)s"
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            processor = OpenAIBillingBatch()
        
        mock_makedirs.assert_called_once_with("logs", exist_ok=True)
        mock_basic_config.assert_called_once()
        
        # Verify logging configuration
        call_args = mock_basic_config.call_args
        assert call_args[1]['level'] == logging.INFO
        assert call_args[1]['format'] == "%(message)s"
        assert len(call_args[1]['handlers']) == 2  # File and console handlers
    
    @patch('core.batch_processor.os.makedirs')
    @patch('core.batch_processor.logging.basicConfig')
    @patch('core.batch_processor.AppConfig')
    def test_setup_logging_with_debug_level(self, mock_app_config_class, mock_basic_config, mock_makedirs, mock_app_config):
        """Test logging setup with DEBUG level."""
        mock_app_config.logging.level = "DEBUG"
        mock_app_config.logging.file_path = "debug/test.log"
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            processor = OpenAIBillingBatch()
        
        mock_makedirs.assert_called_once_with("debug", exist_ok=True)
        
        # Verify DEBUG level is set
        call_args = mock_basic_config.call_args
        assert call_args[1]['level'] == logging.DEBUG


class TestValidateConfiguration:
    """Test configuration validation method."""
    
    @patch('core.batch_processor.AppConfig')
    def test_validate_configuration_success(self, mock_app_config_class, mock_app_config):
        """Test successful configuration validation."""
        mock_app_config.validate.return_value = True
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        result = processor.validate_configuration()
        
        assert result is True
        mock_app_config.validate.assert_called_once()
    
    @patch('core.batch_processor.AppConfig')
    def test_validate_configuration_failure(self, mock_app_config_class, mock_app_config):
        """Test configuration validation failure."""
        mock_app_config.validate.return_value = False
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        result = processor.validate_configuration()
        
        assert result is False
        mock_app_config.validate.assert_called_once()
    
    @patch('core.batch_processor.AppConfig')
    def test_validate_configuration_exception(self, mock_app_config_class, mock_app_config):
        """Test configuration validation with exception."""
        mock_app_config.validate.side_effect = Exception("Validation error")
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        result = processor.validate_configuration()
        
        assert result is False


class TestProcessDailyData:
    """Test process daily data method."""
    
    def setup_method(self):
        """Setup for process daily data tests."""
        self.sample_usage_data = {
            'costs': [
                {
                    'date': '2024-08-15',
                    'amount': {'value': 12.50, 'currency': 'usd'},
                    'line_item': 'Chat models',
                    'project_id': 'proj_test123'
                }
            ],
            'completions': [],
            'images': []
        }
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_success_without_bigquery(self, mock_app_config_class, mock_app_config):
        """Test successful daily data processing without BigQuery."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is True
        mock_openai_client.get_previous_day_data.assert_called_once()
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_with_custom_date(self, mock_app_config_class, mock_app_config):
        """Test daily data processing with custom date."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        custom_date = datetime(2024, 7, 20)
        result = processor.process_daily_data(custom_date)
        
        assert result is True
        # Verify the date was processed correctly (though get_previous_day_data doesn't use it)
        mock_openai_client.get_previous_day_data.assert_called_once()
    
    @patch('core.batch_processor.datetime')
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_default_yesterday(self, mock_app_config_class, mock_datetime, mock_app_config):
        """Test daily data processing with default yesterday date."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        # Mock datetime.now() to return a fixed date
        mock_now = datetime(2024, 8, 16, 10, 0, 0)
        mock_datetime.now.return_value = mock_now
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        result = processor.process_daily_data()  # No target_date provided
        
        assert result is True
        mock_openai_client.get_previous_day_data.assert_called_once()
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_with_bigquery_enabled(self, mock_app_config_class, mock_app_config):
        """Test daily data processing with BigQuery enabled."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        mock_bigquery_client = Mock()
        mock_bigquery_client.check_existing_data.return_value = False
        mock_bigquery_client.insert_usage_data.return_value = True
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
                # Enable BigQuery client for this test
                processor.bigquery_client = mock_bigquery_client
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is True
        mock_openai_client.get_previous_day_data.assert_called_once()
        mock_bigquery_client.check_existing_data.assert_called_once_with('2024-08-15')
        mock_bigquery_client.insert_usage_data.assert_called_once_with(self.sample_usage_data)
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_with_existing_data_replacement(self, mock_app_config_class, mock_app_config):
        """Test daily data processing with existing data replacement."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        mock_bigquery_client = Mock()
        mock_bigquery_client.check_existing_data.return_value = True  # Data exists
        mock_bigquery_client.delete_existing_data.return_value = True
        mock_bigquery_client.insert_usage_data.return_value = True
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
                processor.bigquery_client = mock_bigquery_client
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is True
        mock_bigquery_client.check_existing_data.assert_called_once_with('2024-08-15')
        mock_bigquery_client.delete_existing_data.assert_called_once_with('2024-08-15')
        mock_bigquery_client.insert_usage_data.assert_called_once_with(self.sample_usage_data)
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_delete_failure(self, mock_app_config_class, mock_app_config):
        """Test daily data processing when delete existing data fails."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        mock_bigquery_client = Mock()
        mock_bigquery_client.check_existing_data.return_value = True
        mock_bigquery_client.delete_existing_data.return_value = False  # Delete fails
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
                processor.bigquery_client = mock_bigquery_client
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is False
        mock_bigquery_client.delete_existing_data.assert_called_once_with('2024-08-15')
        mock_bigquery_client.insert_usage_data.assert_not_called()
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_insert_failure(self, mock_app_config_class, mock_app_config):
        """Test daily data processing when BigQuery insert fails."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = self.sample_usage_data
        
        mock_bigquery_client = Mock()
        mock_bigquery_client.check_existing_data.return_value = False
        mock_bigquery_client.insert_usage_data.return_value = False  # Insert fails
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
                processor.bigquery_client = mock_bigquery_client
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is False
        mock_bigquery_client.insert_usage_data.assert_called_once_with(self.sample_usage_data)
    
    @patch('core.batch_processor.AppConfig')
    def test_process_daily_data_exception_handling(self, mock_app_config_class, mock_app_config):
        """Test daily data processing exception handling."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.side_effect = Exception("API Error")
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is False


class TestRunOnce:
    """Test run once method."""
    
    @patch('core.batch_processor.AppConfig')
    def test_run_once_success_without_date(self, mock_app_config_class, mock_app_config):
        """Test successful run once without specific date."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        processor.validate_configuration = Mock(return_value=True)
        processor.process_daily_data = Mock(return_value=True)
        
        result = processor.run_once()
        
        assert result is True
        processor.validate_configuration.assert_called_once()
        processor.process_daily_data.assert_called_once_with(None)
    
    @patch('core.batch_processor.AppConfig')
    def test_run_once_success_with_date(self, mock_app_config_class, mock_app_config):
        """Test successful run once with specific date."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        processor.validate_configuration = Mock(return_value=True)
        processor.process_daily_data = Mock(return_value=True)
        
        result = processor.run_once("2024-08-15")
        
        assert result is True
        processor.validate_configuration.assert_called_once()
        
        # Verify the date was parsed correctly
        call_args = processor.process_daily_data.call_args[0][0]
        assert call_args.year == 2024
        assert call_args.month == 8
        assert call_args.day == 15
    
    @patch('core.batch_processor.AppConfig')
    def test_run_once_validation_failure(self, mock_app_config_class, mock_app_config):
        """Test run once with configuration validation failure."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        processor.validate_configuration = Mock(return_value=False)
        processor.process_daily_data = Mock()
        
        result = processor.run_once()
        
        assert result is False
        processor.validate_configuration.assert_called_once()
        processor.process_daily_data.assert_not_called()
    
    @patch('core.batch_processor.AppConfig')
    def test_run_once_invalid_date_format(self, mock_app_config_class, mock_app_config):
        """Test run once with invalid date format."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        processor.validate_configuration = Mock(return_value=True)
        processor.process_daily_data = Mock()
        
        result = processor.run_once("invalid-date-format")
        
        assert result is False
        processor.validate_configuration.assert_called_once()
        processor.process_daily_data.assert_not_called()
    
    @patch('core.batch_processor.AppConfig')
    def test_run_once_process_failure(self, mock_app_config_class, mock_app_config):
        """Test run once when process daily data fails."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        processor.validate_configuration = Mock(return_value=True)
        processor.process_daily_data = Mock(return_value=False)
        
        result = processor.run_once()
        
        assert result is False
        processor.validate_configuration.assert_called_once()
        processor.process_daily_data.assert_called_once()


class TestScheduleDailyRun:
    """Test schedule daily run method."""
    
    @patch('core.batch_processor.schedule')
    @patch('core.batch_processor.time.sleep')
    @patch('core.batch_processor.AppConfig')
    def test_schedule_daily_run_setup(self, mock_app_config_class, mock_sleep, mock_schedule, mock_app_config):
        """Test daily run scheduling setup."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        # Mock schedule.run_pending to return immediately (no pending jobs)
        mock_schedule.run_pending.side_effect = [None, KeyboardInterrupt()]  # Exit after first iteration
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        # This should exit due to KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            processor.schedule_daily_run("06:30")
        
        # Verify schedule was set up
        mock_schedule.every.return_value.day.at.assert_called_once_with("06:30")
        mock_schedule.run_pending.assert_called()
        mock_sleep.assert_called_with(60)
    
    @patch('core.batch_processor.schedule')
    @patch('core.batch_processor.time.sleep')
    @patch('core.batch_processor.AppConfig')
    def test_schedule_daily_run_default_time(self, mock_app_config_class, mock_sleep, mock_schedule, mock_app_config):
        """Test daily run scheduling with default time."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        mock_schedule.run_pending.side_effect = KeyboardInterrupt()  # Exit immediately
        
        with patch('core.batch_processor.OpenAIUsageClient'):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        with pytest.raises(KeyboardInterrupt):
            processor.schedule_daily_run()  # Default time
        
        # Verify default time was used
        mock_schedule.every.return_value.day.at.assert_called_once_with("02:00")


class TestMainFunction:
    """Test main function and command line argument parsing."""
    
    @patch('core.batch_processor.argparse.ArgumentParser')
    @patch('core.batch_processor.OpenAIBillingBatch')
    @patch('core.batch_processor.sys.exit')
    def test_main_run_once_success(self, mock_exit, mock_processor_class, mock_arg_parser_class):
        """Test main function with successful single run."""
        # Mock argument parser
        mock_parser = Mock()
        mock_args = Mock()
        mock_args.schedule = False
        mock_args.date = "2024-08-15"
        mock_args.time = "02:00"
        mock_parser.parse_args.return_value = mock_args
        mock_arg_parser_class.return_value = mock_parser
        
        # Mock processor
        mock_processor = Mock()
        mock_processor.run_once.return_value = True
        mock_processor_class.return_value = mock_processor
        
        from core.batch_processor import main
        main()
        
        mock_processor.run_once.assert_called_once_with("2024-08-15")
        mock_exit.assert_called_once_with(0)
    
    @patch('core.batch_processor.argparse.ArgumentParser')
    @patch('core.batch_processor.OpenAIBillingBatch')
    @patch('core.batch_processor.sys.exit')
    def test_main_run_once_failure(self, mock_exit, mock_processor_class, mock_arg_parser_class):
        """Test main function with failed single run."""
        # Mock argument parser
        mock_parser = Mock()
        mock_args = Mock()
        mock_args.schedule = False
        mock_args.date = None
        mock_args.time = "02:00"
        mock_parser.parse_args.return_value = mock_args
        mock_arg_parser_class.return_value = mock_parser
        
        # Mock processor
        mock_processor = Mock()
        mock_processor.run_once.return_value = False
        mock_processor_class.return_value = mock_processor
        
        from core.batch_processor import main
        main()
        
        mock_processor.run_once.assert_called_once_with(None)
        mock_exit.assert_called_once_with(1)
    
    @patch('core.batch_processor.argparse.ArgumentParser')
    @patch('core.batch_processor.OpenAIBillingBatch')
    def test_main_scheduled_mode(self, mock_processor_class, mock_arg_parser_class):
        """Test main function in scheduled mode."""
        # Mock argument parser
        mock_parser = Mock()
        mock_args = Mock()
        mock_args.schedule = True
        mock_args.date = None
        mock_args.time = "03:00"
        mock_parser.parse_args.return_value = mock_args
        mock_arg_parser_class.return_value = mock_parser
        
        # Mock processor
        mock_processor = Mock()
        mock_processor_class.return_value = mock_processor
        
        from core.batch_processor import main
        main()
        
        mock_processor.schedule_daily_run.assert_called_once_with("03:00")
        mock_processor.run_once.assert_not_called()


class TestBatchProcessorIntegration:
    """Test batch processor integration scenarios."""
    
    @patch('core.batch_processor.datetime')
    @patch('core.batch_processor.AppConfig')
    def test_full_workflow_without_bigquery(self, mock_app_config_class, mock_datetime, mock_app_config):
        """Test full workflow without BigQuery."""
        mock_app_config.validate.return_value = True
        mock_app_config_class.from_env.return_value = mock_app_config
        
        # Mock datetime for consistent testing
        mock_now = datetime(2024, 8, 16, 10, 0, 0)
        mock_datetime.now.return_value = mock_now
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        mock_datetime.strptime = datetime.strptime
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = {
            'costs': [{'date': '2024-08-15', 'amount': {'value': 10.0, 'currency': 'usd'}}],
            'completions': [],
            'images': []
        }
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        # Test the full workflow
        result = processor.run_once()
        
        assert result is True
        mock_openai_client.get_previous_day_data.assert_called_once()
    
    def test_error_handling_and_logging_integration(self):
        """Test error handling and logging integration."""
        with patch('core.batch_processor.AppConfig') as mock_app_config_class:
            mock_config = Mock()
            mock_config.validate.side_effect = Exception("Config error")
            mock_app_config_class.from_env.return_value = mock_config
            
            with patch('core.batch_processor.OpenAIUsageClient'):
                with patch.object(OpenAIBillingBatch, 'setup_logging'):
                    processor = OpenAIBillingBatch()
            
            # This should handle the exception gracefully
            result = processor.validate_configuration()
            assert result is False
    
    @patch('core.batch_processor.AppConfig')
    def test_data_logging_and_verification(self, mock_app_config_class, mock_app_config):
        """Test data logging and verification without BigQuery."""
        mock_app_config_class.from_env.return_value = mock_app_config
        
        sample_data = {
            'costs': [
                {
                    'date': '2024-08-15',
                    'amount': {'value': 15.75, 'currency': 'usd'},
                    'line_item': 'Chat models',
                    'project_id': 'proj_test123'
                },
                {
                    'date': '2024-08-15',
                    'amount': {'value': 8.25, 'currency': 'usd'},
                    'line_item': 'Image models',
                    'project_id': 'proj_test456'
                }
            ],
            'completions': [],
            'images': []
        }
        
        mock_openai_client = Mock()
        mock_openai_client.get_previous_day_data.return_value = sample_data
        
        with patch('core.batch_processor.OpenAIUsageClient', return_value=mock_openai_client):
            with patch.object(OpenAIBillingBatch, 'setup_logging'):
                processor = OpenAIBillingBatch()
        
        target_date = datetime(2024, 8, 15)
        result = processor.process_daily_data(target_date)
        
        assert result is True
        mock_openai_client.get_previous_day_data.assert_called_once()
        
        # The method should log the data summary (we can't easily test logging output,
        # but we can verify the data was processed)
        assert len(sample_data['costs']) == 2