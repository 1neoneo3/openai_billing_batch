#!/usr/bin/env python3
"""
Script to fetch OpenAI billing data for Default project only in August 2025.
"""
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json

# Add project root to path to allow imports
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.clients.openai_client import OpenAIUsageClient
from src.config.config import AppConfig


def get_august_2025_default_project_data() -> Dict[str, List[Dict]]:
    """
    Get OpenAI billing data for Default project only in August 2025.
    
    Returns:
        Dictionary with daily billing data filtered by Default project
    """
    # Initialize configuration and client
    config = AppConfig.from_env()
    client = OpenAIUsageClient(config.openai)
    
    # August 2025 date range
    start_date = datetime(2025, 8, 1)
    end_date = datetime(2025, 8, 17)  # Up to today
    
    all_data = {}
    total_cost = 0.0
    
    print("Fetching OpenAI billing data for August 2025 (Default project only)...")
    print("=" * 60)
    
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        
        try:
            print(f"Fetching data for {date_str}...")
            
            # Get costs data with project filtering and grouping
            costs_data = client.get_costs_with_pagination_and_grouping(
                current_date, 
                project_ids=None,  # Get all projects first, then filter
                group_by=["project_id", "line_item"]
            )
            
            # Filter for Default project only
            default_project_id = "proj_nW3AKkNbsPZc5QYcqVlgSUmq"
            default_project_costs = []
            for record in costs_data:
                project_id = record.get('project_id')
                # Check for Default project (specific project ID)
                if project_id == default_project_id:
                    default_project_costs.append(record)
            
            all_data[date_str] = {
                'date': date_str,
                'costs': default_project_costs,
                'total_records': len(default_project_costs),
                'all_projects_count': len(costs_data)
            }
            
            # Calculate daily total for Default project only
            daily_total = sum(
                record.get('amount', {}).get('value', 0) 
                for record in default_project_costs
            )
            
            all_data[date_str]['daily_total'] = daily_total
            total_cost += daily_total
            
            print(f"  - Found {len(costs_data)} total cost records")
            print(f"  - Default project records: {len(default_project_costs)}")
            print(f"  - Default project daily total: ${daily_total:.4f}")
            
            # Show project breakdown if multiple projects exist
            if len(costs_data) > len(default_project_costs):
                project_summary = {}
                for record in costs_data:
                    pid = record.get('project_id') or 'No Project'
                    amount = record.get('amount', {}).get('value', 0)
                    if pid not in project_summary:
                        project_summary[pid] = 0.0
                    project_summary[pid] += amount
                
                print(f"  - All projects breakdown:")
                for pid, amount in sorted(project_summary.items(), key=lambda x: x[1], reverse=True):
                    print(f"    {pid}: ${amount:.4f}")
            
        except Exception as e:
            print(f"  - Error fetching data for {date_str}: {e}")
            all_data[date_str] = {
                'date': date_str,
                'costs': [],
                'total_records': 0,
                'daily_total': 0.0,
                'all_projects_count': 0,
                'error': str(e)
            }
        
        current_date += timedelta(days=1)
    
    print("=" * 60)
    print(f"August 2025 Summary (Default project only):")
    print(f"Total cost: ${total_cost:.4f}")
    print(f"Total days processed: {len(all_data)}")
    
    # Calculate summary by line item for Default project
    line_item_totals = {}
    project_totals = {}
    
    for day_data in all_data.values():
        for cost_record in day_data.get('costs', []):
            line_item = cost_record.get('line_item') or 'Unknown'
            project_id = cost_record.get('project_id') or 'No Project'
            amount = cost_record.get('amount', {}).get('value', 0)
            
            if line_item not in line_item_totals:
                line_item_totals[line_item] = 0.0
            line_item_totals[line_item] += amount
            
            if project_id not in project_totals:
                project_totals[project_id] = 0.0
            project_totals[project_id] += amount
    
    print("\nDefault Project Costs by Line Item:")
    for line_item, amount in sorted(line_item_totals.items(), key=lambda x: x[1], reverse=True):
        print(f"  {line_item}: ${amount:.4f}")
    
    print("\nDefault Project IDs found:")
    for project_id, amount in sorted(project_totals.items(), key=lambda x: x[1], reverse=True):
        print(f"  {project_id}: ${amount:.4f}")
    
    return {
        'august_2025_default_project_data': all_data,
        'summary': {
            'total_cost': total_cost,
            'total_days': len(all_data),
            'line_item_totals': line_item_totals,
            'project_totals': project_totals
        }
    }


def save_data_to_file(data: Dict, filename: str = "august_2025_default_project_billing.json"):
    """Save the billing data to a JSON file."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\nData saved to {filename}")
    except Exception as e:
        print(f"Error saving data to file: {e}")


def main():
    """Main entry point."""
    try:
        # Fetch August 2025 data for Default project
        august_data = get_august_2025_default_project_data()
        
        # Save to file
        save_data_to_file(august_data)
        
        # Display daily breakdown
        print("\n" + "=" * 70)
        print("DAILY BREAKDOWN (DEFAULT PROJECT ONLY)")
        print("=" * 70)
        
        for date_str, day_data in sorted(august_data['august_2025_default_project_data'].items()):
            daily_total = day_data.get('daily_total', 0.0)
            record_count = day_data.get('total_records', 0)
            all_projects_count = day_data.get('all_projects_count', 0)
            
            if 'error' in day_data:
                print(f"{date_str}: ERROR - {day_data['error']}")
            else:
                print(f"{date_str}: ${daily_total:.4f} ({record_count}/{all_projects_count} records)")
                
                # Show line item and project breakdown for days with data
                if record_count > 0:
                    line_items = {}
                    projects = {}
                    
                    for record in day_data.get('costs', []):
                        line_item = record.get('line_item') or 'Unknown'
                        project_id = record.get('project_id') or 'No Project'
                        amount = record.get('amount', {}).get('value', 0)
                        
                        if line_item not in line_items:
                            line_items[line_item] = 0.0
                        line_items[line_item] += amount
                        
                        if project_id not in projects:
                            projects[project_id] = 0.0
                        projects[project_id] += amount
                    
                    for line_item, amount in line_items.items():
                        print(f"  Line Item - {line_item}: ${amount:.4f}")
                    
                    for project_id, amount in projects.items():
                        print(f"  Project - {project_id}: ${amount:.4f}")
        
        return True
        
    except Exception as e:
        print(f"Error in main execution: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)