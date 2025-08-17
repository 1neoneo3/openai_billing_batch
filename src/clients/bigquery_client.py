"""
BigQuery client for storing OpenAI usage data.
"""
import os
from typing import List, Dict
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
import logging

logger = logging.getLogger(__name__)


class BigQueryClient:
    """Client for interacting with BigQuery."""
    
    def __init__(self, project_id: str, dataset_id: str, table_id: str):
        """
        Initialize BigQuery client.
        
        Args:
            project_id: GCP project ID
            dataset_id: BigQuery dataset ID
            table_id: BigQuery table ID
        """
        self.client = bigquery.Client(project=project_id)
        self.project_id = project_id
        self.dataset_id = dataset_id
        self.table_id = table_id
        self.table_ref = f"{project_id}.{dataset_id}.{table_id}"
        
    def create_dataset_if_not_exists(self):
        """Create dataset if it doesn't exist."""
        try:
            dataset_ref = self.client.dataset(self.dataset_id)
            self.client.get_dataset(dataset_ref)
            logger.info(f"Dataset {self.dataset_id} already exists")
        except NotFound:
            dataset = bigquery.Dataset(dataset_ref)
            dataset.location = "US"
            dataset = self.client.create_dataset(dataset, timeout=30)
            logger.info(f"Created dataset {self.dataset_id}")
    
    def create_table_if_not_exists(self):
        """Create table if it doesn't exist."""
        try:
            table = self.client.get_table(self.table_ref)
            logger.info(f"Table {self.table_ref} already exists")
        except NotFound:
            schema = [
                bigquery.SchemaField("date", "DATE", mode="REQUIRED"),
                bigquery.SchemaField("object_type", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("aggregation_timestamp", "TIMESTAMP", mode="NULLABLE"),
                bigquery.SchemaField("n_requests", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("operation", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("snapshot_id", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("n_context_tokens_total", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("n_generated_tokens_total", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("cost_usd", "FLOAT", mode="NULLABLE"),
                bigquery.SchemaField("num_images", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("width", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("height", "INTEGER", mode="NULLABLE"),
                bigquery.SchemaField("created_at", "TIMESTAMP", mode="REQUIRED"),
                bigquery.SchemaField("data_type", "STRING", mode="REQUIRED"),  # 'completions' or 'images'
            ]
            
            table = bigquery.Table(self.table_ref, schema=schema)
            table.time_partitioning = bigquery.TimePartitioning(
                type_=bigquery.TimePartitioningType.DAY,
                field="date"
            )
            
            table = self.client.create_table(table)
            logger.info(f"Created table {self.table_ref}")
    
    def insert_usage_data(self, usage_data: Dict[str, List[Dict]]) -> bool:
        """
        Insert usage data into BigQuery.
        
        Args:
            usage_data: Dictionary containing 'completions' and 'images' data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure dataset and table exist
            self.create_dataset_if_not_exists()
            self.create_table_if_not_exists()
            
            rows_to_insert = []
            
            # Process completions data
            for record in usage_data.get('completions', []):
                row = {
                    'date': record['date'],
                    'object_type': record['object_type'],
                    'aggregation_timestamp': record.get('aggregation_timestamp'),
                    'n_requests': record.get('n_requests'),
                    'operation': record.get('operation'),
                    'snapshot_id': record.get('snapshot_id'),
                    'n_context_tokens_total': record.get('n_context_tokens_total'),
                    'n_generated_tokens_total': record.get('n_generated_tokens_total'),
                    'cost_usd': record.get('cost_usd'),
                    'num_images': None,
                    'width': None,
                    'height': None,
                    'created_at': record['created_at'],
                    'data_type': 'completions'
                }
                rows_to_insert.append(row)
            
            # Process images data
            for record in usage_data.get('images', []):
                row = {
                    'date': record['date'],
                    'object_type': record['object_type'],
                    'aggregation_timestamp': record.get('aggregation_timestamp'),
                    'n_requests': record.get('n_requests'),
                    'operation': record.get('operation'),
                    'snapshot_id': record.get('snapshot_id'),
                    'n_context_tokens_total': None,
                    'n_generated_tokens_total': None,
                    'cost_usd': None,
                    'num_images': record.get('num_images'),
                    'width': record.get('width'),
                    'height': record.get('height'),
                    'created_at': record['created_at'],
                    'data_type': 'images'
                }
                rows_to_insert.append(row)
            
            if not rows_to_insert:
                logger.warning("No data to insert")
                return True
            
            # Insert data
            table = self.client.get_table(self.table_ref)
            errors = self.client.insert_rows_json(table, rows_to_insert)
            
            if errors:
                logger.error(f"Error inserting rows: {errors}")
                return False
            
            logger.info(f"Successfully inserted {len(rows_to_insert)} rows")
            return True
            
        except Exception as e:
            logger.error(f"Error inserting data to BigQuery: {str(e)}")
            return False
    
    def check_existing_data(self, date: str) -> bool:
        """
        Check if data for a specific date already exists.
        
        Args:
            date: Date to check (YYYY-MM-DD format)
            
        Returns:
            True if data exists, False otherwise
        """
        try:
            query = f"""
            SELECT COUNT(*) as count
            FROM `{self.table_ref}`
            WHERE date = '{date}'
            """
            
            query_job = self.client.query(query)
            results = list(query_job.result())
            
            return results[0].count > 0
            
        except Exception as e:
            logger.error(f"Error checking existing data: {str(e)}")
            return False
    
    def delete_existing_data(self, date: str) -> bool:
        """
        Delete existing data for a specific date.
        
        Args:
            date: Date to delete (YYYY-MM-DD format)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            query = f"""
            DELETE FROM `{self.table_ref}`
            WHERE date = '{date}'
            """
            
            query_job = self.client.query(query)
            query_job.result()  # Wait for completion
            
            logger.info(f"Deleted existing data for date {date}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting existing data: {str(e)}")
            return False