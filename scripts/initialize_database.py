"""
Initialize Database and Load Historical Data
Run this script to set up the database and populate it with historical campaign data
"""

import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.database import CampaignDatabase
from src.data_simulator import CampaignDataSimulator


def main():
    """Initialize database and load historical data"""
    
    print("=" * 60)
    print("Database Initialization Script")
    print("=" * 60)
    
    # Initialize database
    print("\n1. Initializing database...")
    db = CampaignDatabase('data/campaigns.db')
    db.initialize_database()
    
    # Generate historical data
    print("\n2. Generating historical campaign data...")
    print("   This may take a moment...")
    
    simulator = CampaignDataSimulator()
    
    # Generate 1 year of historical data
    data = simulator.generate_campaign_data(
        start_date="2023-01-01",
        end_date="2024-03-31"
    )
    
    print(f"   Generated {len(data)} records")
    print(f"   Date range: {data['date'].min()} to {data['date'].max()}")
    print(f"   Channels: {', '.join(data['channel'].unique())}")
    
    # Insert data into database
    print("\n3. Inserting data into database...")
    db.insert_campaign_data(data, replace=True)
    
    # Verify data
    print("\n4. Verifying data...")
    sample = db.get_campaign_data('2024-01-01', '2024-01-07')
    print(f"   Sample query returned {len(sample)} records")
    
    # Get summary statistics
    print("\n5. Summary Statistics:")
    stats = db.get_summary_stats('2023-01-01', '2024-03-31')
    print(stats.to_string(index=False))
    
    # Close database
    db.close()
    
    print("\n" + "=" * 60)
    print("✅ Database initialization complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  - Explore data: python scripts/explore_data.py")
    print("  - Move to Phase 2: Time-Series Forecasting")


if __name__ == "__main__":
    main()

