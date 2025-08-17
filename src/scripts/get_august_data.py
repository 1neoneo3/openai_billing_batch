#!/usr/bin/env python3
"""
Script to fetch OpenAI billing data for all days in August 2024.
"""
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict
import json

# Add project root to path to allow imports
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.clients.openai_client import OpenAIUsageClient
from src.config.config import AppConfig


def get_august_2025_data() -> Dict[str, List[Dict]]:
    """
    Get OpenAI billing data for all days in August 2025.
    
    Returns:
        Dictionary with daily billing data
    """
    # Initialize configuration and client
    config = AppConfig.from_env()
    client = OpenAIUsageClient(config.openai)
    
    # August 2025 date range
    start_date = datetime(2025, 8, 1)
    end_date = datetime(2025, 8, 17)  # Up to today
    
    all_data = {}
    total_cost = 0.0
    
    print("Fetching OpenAI billing data for August 2025...")
    print("=" * 50)
    
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        
        try:
            print(f"Fetching data for {date_str}...")
            
            # Get costs data for this specific date
            costs_data = client.get_daily_costs(current_date)
            
            all_data[date_str] = {
                'date': date_str,
                'costs': costs_data,
                'total_records': len(costs_data)
            }
            
            # Calculate daily total
            daily_total = sum(
                record.get('amount', {}).get('value', 0) 
                for record in costs_data
            )
            
            all_data[date_str]['daily_total'] = daily_total
            total_cost += daily_total
            
            print(f"  - Found {len(costs_data)} cost records")
            print(f"  - Daily total: ${daily_total:.4f}")
            
        except Exception as e:
            print(f"  - Error fetching data for {date_str}: {e}")
            all_data[date_str] = {
                'date': date_str,
                'costs': [],
                'total_records': 0,
                'daily_total': 0.0,
                'error': str(e)
            }
        
        current_date += timedelta(days=1)
    
    print("=" * 50)
    print(f"August 2025 Summary:")
    print(f"Total cost: ${total_cost:.4f}")
    print(f"Total days processed: {len(all_data)}")
    
    # Calculate summary by line item
    line_item_totals = {}
    for day_data in all_data.values():
        for cost_record in day_data.get('costs', []):
            line_item = cost_record.get('line_item', 'Unknown')
            amount = cost_record.get('amount', {}).get('value', 0)
            
            if line_item not in line_item_totals:
                line_item_totals[line_item] = 0.0
            line_item_totals[line_item] += amount
    
    print("\nCosts by Line Item:")
    for line_item, amount in sorted(line_item_totals.items(), key=lambda x: x[1], reverse=True):
        print(f"  {line_item}: ${amount:.4f}")
    
    return {
        'august_2025_data': all_data,
        'summary': {
            'total_cost': total_cost,
            'total_days': len(all_data),
            'line_item_totals': line_item_totals
        }
    }


def save_data_to_file(data: Dict, filename: str = "august_2025_billing.json"):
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
        # Fetch August 2025 data
        august_data = get_august_2025_data()
        
        # Save to file
        save_data_to_file(august_data)
        
        # Display daily breakdown
        print("\n" + "=" * 60)
        print("DAILY BREAKDOWN")
        print("=" * 60)
        
        for date_str, day_data in sorted(august_data['august_2025_data'].items()):
            daily_total = day_data.get('daily_total', 0.0)
            record_count = day_data.get('total_records', 0)
            
            if 'error' in day_data:
                print(f"{date_str}: ERROR - {day_data['error']}")
            else:
                print(f"{date_str}: ${daily_total:.4f} ({record_count} records)")
                
                # Show line item breakdown for days with data
                if record_count > 0:
                    line_items = {}
                    for record in day_data.get('costs', []):
                        line_item = record.get('line_item', 'Unknown')
                        amount = record.get('amount', {}).get('value', 0)
                        
                        if line_item not in line_items:
                            line_items[line_item] = 0.0
                        line_items[line_item] += amount
                    
                    for line_item, amount in line_items.items():
                        print(f"  {line_item}: ${amount:.4f}")
        
        return True
        
    except Exception as e:
        print(f"Error in main execution: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)