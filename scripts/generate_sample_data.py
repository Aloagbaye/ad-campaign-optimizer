"""
Generate Sample Campaign Data
Quick script to generate and explore sample campaign data
"""

import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.data_simulator import CampaignDataSimulator
import pandas as pd


def main():
    """Generate and display sample campaign data"""
    
    print("=" * 60)
    print("Campaign Data Generator")
    print("=" * 60)
    
    # Initialize simulator
    simulator = CampaignDataSimulator()
    
    # Generate 90 days of data
    print("\nGenerating 90 days of campaign data...")
    data = simulator.generate_campaign_data(
        start_date="2024-01-01",
        end_date="2024-03-31"
    )
    
    print(f"\n✅ Generated {len(data)} records")
    print(f"Date range: {data['date'].min()} to {data['date'].max()}")
    print(f"Channels: {data['channel'].unique().tolist()}")
    
    # Display summary statistics
    print("\n" + "=" * 60)
    print("Summary by Channel:")
    print("=" * 60)
    summary = data.groupby('channel').agg({
        'spend': ['sum', 'mean'],
        'revenue': ['sum', 'mean'],
        'conversions': 'sum',
        'roas': 'mean',
        'ctr': 'mean',
        'cvr': 'mean'
    }).round(2)
    print(summary)
    
    # Display sample data
    print("\n" + "=" * 60)
    print("Sample Data (first 15 rows):")
    print("=" * 60)
    print(data.head(15).to_string(index=False))
    
    # Save to CSV
    os.makedirs('data', exist_ok=True)
    csv_path = 'data/sample_campaign_data.csv'
    data.to_csv(csv_path, index=False)
    print(f"\n💾 Data saved to {csv_path}")
    
    # Basic statistics
    print("\n" + "=" * 60)
    print("Overall Statistics:")
    print("=" * 60)
    print(f"Total Spend: ${data['spend'].sum():,.2f}")
    print(f"Total Revenue: ${data['revenue'].sum():,.2f}")
    print(f"Total Conversions: {data['conversions'].sum():,.2f}")
    print(f"Average ROAS: {data['roas'].mean():.2f}")
    print(f"Average CTR: {data['ctr'].mean():.4f}")
    print(f"Average CVR: {data['cvr'].mean():.4f}")


if __name__ == "__main__":
    main()

