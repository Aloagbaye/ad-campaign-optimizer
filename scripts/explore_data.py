"""
Explore Campaign Data
Visualize and analyze the generated campaign data
"""

import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from src.database import CampaignDatabase

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)


def load_data():
    """Load data from database or CSV"""
    # Try database first
    try:
        db = CampaignDatabase('data/campaigns.db')
        data = db.get_campaign_data('2023-01-01', '2024-03-31')
        db.close()
        if not data.empty:
            print("✅ Loaded data from database")
            return data
    except:
        pass
    
    # Fallback to CSV
    csv_path = 'data/sample_campaign_data.csv'
    if os.path.exists(csv_path):
        data = pd.read_csv(csv_path)
        data['date'] = pd.to_datetime(data['date'])
        print("✅ Loaded data from CSV")
        return data
    
    print("❌ No data found. Run scripts/generate_sample_data.py first")
    return None


def plot_timeseries(data):
    """Plot time series of spend by channel"""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    
    # 1. Spend over time
    ax = axes[0, 0]
    for channel in data['channel'].unique():
        channel_data = data[data['channel'] == channel]
        ax.plot(channel_data['date'], channel_data['spend'], 
               label=channel, marker='o', markersize=2, alpha=0.7)
    ax.set_title('Daily Spend by Channel')
    ax.set_xlabel('Date')
    ax.set_ylabel('Spend ($)')
    ax.legend()
    ax.tick_params(axis='x', rotation=45)
    
    # 2. Revenue over time
    ax = axes[0, 1]
    for channel in data['channel'].unique():
        channel_data = data[data['channel'] == channel]
        ax.plot(channel_data['date'], channel_data['revenue'], 
               label=channel, marker='o', markersize=2, alpha=0.7)
    ax.set_title('Daily Revenue by Channel')
    ax.set_xlabel('Date')
    ax.set_ylabel('Revenue ($)')
    ax.legend()
    ax.tick_params(axis='x', rotation=45)
    
    # 3. ROAS comparison
    ax = axes[1, 0]
    sns.boxplot(data=data, x='channel', y='roas', ax=ax)
    ax.set_title('ROAS Distribution by Channel')
    ax.set_ylabel('ROAS')
    
    # 4. Conversions over time
    ax = axes[1, 1]
    for channel in data['channel'].unique():
        channel_data = data[data['channel'] == channel]
        ax.plot(channel_data['date'], channel_data['conversions'], 
               label=channel, marker='o', markersize=2, alpha=0.7)
    ax.set_title('Daily Conversions by Channel')
    ax.set_xlabel('Date')
    ax.set_ylabel('Conversions')
    ax.legend()
    ax.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    os.makedirs('data', exist_ok=True)
    plt.savefig('data/timeseries_analysis.png', dpi=300, bbox_inches='tight')
    print("💾 Saved timeseries_analysis.png")
    plt.show()


def plot_diminishing_returns(data):
    """Visualize diminishing returns"""
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    
    # Spend vs Revenue
    ax = axes[0]
    for channel in data['channel'].unique():
        channel_data = data[data['channel'] == channel]
        ax.scatter(channel_data['spend'], channel_data['revenue'], 
                  label=channel, alpha=0.6, s=20)
    ax.set_xlabel('Spend ($)')
    ax.set_ylabel('Revenue ($)')
    ax.set_title('Spend vs Revenue (Diminishing Returns)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Efficiency (Revenue/Spend) vs Spend
    ax = axes[1]
    for channel in data['channel'].unique():
        channel_data = data[data['channel'] == channel]
        efficiency = channel_data['revenue'] / channel_data['spend']
        ax.scatter(channel_data['spend'], efficiency, 
                  label=channel, alpha=0.6, s=20)
    ax.set_xlabel('Spend ($)')
    ax.set_ylabel('Efficiency (Revenue/Spend)')
    ax.set_title('Spend Efficiency by Channel')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('data/diminishing_returns.png', dpi=300, bbox_inches='tight')
    print("💾 Saved diminishing_returns.png")
    plt.show()


def print_statistics(data):
    """Print detailed statistics"""
    print("\n" + "=" * 60)
    print("Detailed Statistics by Channel")
    print("=" * 60)
    
    stats = data.groupby('channel').agg({
        'spend': ['sum', 'mean', 'std'],
        'revenue': ['sum', 'mean', 'std'],
        'conversions': ['sum', 'mean'],
        'roas': ['mean', 'std'],
        'ctr': ['mean', 'std'],
        'cvr': ['mean', 'std']
    }).round(2)
    
    print(stats)
    
    print("\n" + "=" * 60)
    print("Overall Metrics")
    print("=" * 60)
    print(f"Total Records: {len(data):,}")
    print(f"Date Range: {data['date'].min()} to {data['date'].max()}")
    print(f"Total Spend: ${data['spend'].sum():,.2f}")
    print(f"Total Revenue: ${data['revenue'].sum():,.2f}")
    print(f"Total Conversions: {data['conversions'].sum():,.2f}")
    print(f"Overall ROAS: {data['revenue'].sum() / data['spend'].sum():.2f}")


def main():
    """Main exploration function"""
    print("=" * 60)
    print("Campaign Data Exploration")
    print("=" * 60)
    
    # Load data
    data = load_data()
    if data is None:
        return
    
    # Print statistics
    print_statistics(data)
    
    # Create visualizations
    print("\n📊 Creating visualizations...")
    plot_timeseries(data)
    plot_diminishing_returns(data)
    
    print("\n✅ Exploration complete!")
    print("\nCheck the 'data' folder for saved visualizations.")


if __name__ == "__main__":
    main()

