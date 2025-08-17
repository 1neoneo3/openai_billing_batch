"""
Main batch processor for OpenAI billing data collection.
"""
import os
import sys
import logging
from datetime import datetime, timedelta
from typing import Optional
import schedule
import time
from dotenv import load_dotenv

from src.clients.openai_client import OpenAIUsageClient
from src.clients.bigquery_client import BigQueryClient
from src.config.config import AppConfig


class OpenAIBillingBatch:
    """Main batch processor for OpenAI billing data."""
    
    def __init__(self):
        """Initialize the batch processor."""
        # Load configuration
        self.config = AppConfig.from_env()
        
        # Setup logging
        self.setup_logging()
        
        # Initialize clients
        self.openai_client = OpenAIUsageClient(self.config.openai)
        
        # BigQuery client initialization disabled for testing
        self.bigquery_client = None
        # self.bigquery_client = BigQueryClient(
        #     project_id=self.config.bigquery.project_id,
        #     dataset_id=self.config.bigquery.dataset_id,
        #     table_id=self.config.bigquery.table_id
        # )
        
        self.logger = logging.getLogger(__name__)
    
    def setup_logging(self):
        """Setup logging configuration."""
        log_level = self.config.logging.level.upper()
        log_file = self.config.logging.file_path
        
        # Create logs directory if it doesn't exist
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, log_level),
            format=self.config.logging.format,
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def validate_configuration(self) -> bool:
        """
        Validate the application configuration.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        try:
            is_valid = self.config.validate()
            if not is_valid:
                self.logger.error("Configuration validation failed")
            return is_valid
        except Exception as e:
            self.logger.error(f"Configuration validation error: {e}")
            return False
    
    def process_daily_data(self, target_date: Optional[datetime] = None) -> bool:
        """
        Process billing data for a specific date.
        
        Args:
            target_date: Date to process (defaults to yesterday)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if target_date is None:
                target_date = datetime.now() - timedelta(days=1)
            
            date_str = target_date.strftime('%Y-%m-%d')
            self.logger.info(f"Starting data processing for {date_str}")
            
            # Fetch data from OpenAI
            self.logger.info("Fetching data from OpenAI API")
            usage_data = self.openai_client.get_previous_day_data()
            
            # Display fetched data (BigQuery insertion disabled for testing)
            self.logger.info(f"Fetched billing costs data summary:")
            self.logger.info(f"- Costs records: {len(usage_data.get('costs', []))}")
            self.logger.info(f"- Completions records (deprecated): {len(usage_data.get('completions', []))}")
            self.logger.info(f"- Images records (deprecated): {len(usage_data.get('images', []))}")
            
            # Print sample data for verification
            if usage_data.get('costs'):
                cost_record = usage_data['costs'][0]
                self.logger.info(f"Sample costs record:")
                self.logger.info(f"  Amount: {cost_record.get('amount', {}).get('value', 0)} {cost_record.get('amount', {}).get('currency', 'USD')}")
                self.logger.info(f"  Line Item: {cost_record.get('line_item', 'N/A')}")
                self.logger.info(f"  Project ID: {cost_record.get('project_id', 'N/A')}")
                self.logger.info(f"  Date: {cost_record.get('date', 'N/A')}")
            
            if usage_data.get('completions'):
                self.logger.info(f"Sample completion record (deprecated): {usage_data['completions'][0] if usage_data['completions'] else 'None'}")
            if usage_data.get('images'):
                self.logger.info(f"Sample image record (deprecated): {usage_data['images'][0] if usage_data['images'] else 'None'}")
            
            # BigQuery insertion disabled for testing
            if self.bigquery_client:
                # Check if data already exists
                if self.bigquery_client.check_existing_data(date_str):
                    self.logger.info(f"Data for {date_str} already exists. Deleting existing data.")
                    if not self.bigquery_client.delete_existing_data(date_str):
                        self.logger.error(f"Failed to delete existing data for {date_str}")
                        return False
                
                # Insert data into BigQuery
                self.logger.info("Inserting data into BigQuery")
                success = self.bigquery_client.insert_usage_data(usage_data)
                
                if success:
                    self.logger.info(f"Successfully processed data for {date_str}")
                    return True
                else:
                    self.logger.error(f"Failed to insert data for {date_str}")
                    return False
            else:
                self.logger.info("BigQuery insertion disabled - data fetch test completed successfully")
                return True
                
        except Exception as e:
            self.logger.error(f"Error processing daily data: {str(e)}")
            return False
    
    def run_once(self, target_date: Optional[str] = None) -> bool:
        """
        Run the batch process once.
        
        Args:
            target_date: Target date in YYYY-MM-DD format (optional)
            
        Returns:
            True if successful, False otherwise
        """
        self.logger.info("Starting OpenAI billing batch process")
        
        # Validate configuration
        if not self.validate_configuration():
            return False
        
        # Parse target date if provided
        date_obj = None
        if target_date:
            try:
                date_obj = datetime.strptime(target_date, '%Y-%m-%d')
            except ValueError:
                self.logger.error(f"Invalid date format: {target_date}. Use YYYY-MM-DD")
                return False
        
        # Process data
        success = self.process_daily_data(date_obj)
        
        if success:
            self.logger.info("Batch process completed successfully")
        else:
            self.logger.error("Batch process failed")
        
        return success
    
    def schedule_daily_run(self, run_time: str = "02:00"):
        """
        Schedule daily batch runs.
        
        Args:
            run_time: Time to run in HH:MM format (default: 02:00)
        """
        self.logger.info(f"Scheduling daily runs at {run_time}")
        schedule.every().day.at(run_time).do(self.run_once)
        
        while True:
            schedule.run_pending()
            time.sleep(60)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='OpenAI Billing Data Batch Processor')
    parser.add_argument('--date', help='Target date (YYYY-MM-DD format)', type=str)
    parser.add_argument('--schedule', action='store_true', help='Run in scheduled mode')
    parser.add_argument('--time', default='02:00', help='Scheduled run time (HH:MM format)')
    
    args = parser.parse_args()
    
    processor = OpenAIBillingBatch()
    
    if args.schedule:
        # Run in scheduled mode
        processor.schedule_daily_run(args.time)
    else:
        # Run once
        success = processor.run_once(args.date)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()