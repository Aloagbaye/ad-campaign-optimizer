# Phase 1: Project Setup & Data Generation

## 🎯 Learning Objectives

By the end of this phase, you will:
- Set up a complete Python development environment
- Understand how to generate realistic synthetic data for ML projects
- Learn to structure time-series data for forecasting
- Implement SQL database operations for campaign data
- Create a foundation for the entire project

## ⏱ Estimated Time: 3-5 hours

---

## Step 1.1: Environment Setup

### Prerequisites

Before starting, ensure you have:
- Python 3.9+ installed
- Git installed
- A code editor (VS Code, PyCharm, etc.)

### 1.1.1 Create Virtual Environment

**Why?** Isolating dependencies prevents conflicts with other projects.

```bash
# Navigate to project directory
cd ad-campaign-optimizer

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

**Verify activation**: Your terminal prompt should show `(venv)`.

### 1.1.2 Install Dependencies

```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

**Expected output**: All packages should install without errors. This may take 2-3 minutes.

**Troubleshooting**:
- If `prophet` fails: You may need to install C++ build tools (Windows) or Xcode Command Line Tools (macOS)
- If `cvxpy` fails: Try installing `cvxopt` separately first

### 1.1.3 Verify Installation

Create a test script to verify everything works:

```python
# test_setup.py
import pandas as pd
import numpy as np
from prophet import Prophet
import cvxpy as cp
import streamlit as st
import yaml

print("✅ All imports successful!")
print(f"Pandas version: {pd.__version__}")
print(f"NumPy version: {np.__version__}")
```

Run it:
```bash
python test_setup.py
```

### 1.1.4 Project Structure

Your project should now have this structure:

```
ad-campaign-optimizer/
├── src/
│   ├── __init__.py
│   └── data_simulator.py
├── docs/
│   └── PHASE_1.md
├── config.yaml
├── requirements.txt
├── .gitignore
└── README.md
```

**✅ Checkpoint**: You should have a working Python environment with all dependencies installed.

---

## Step 1.2: Data Simulation Module

### 1.2.1 Understanding the Data Simulator

The `CampaignDataSimulator` class generates realistic ad campaign data with:
- **Multi-channel campaigns**: YouTube, Meta (Facebook/Instagram), Display ads
- **Time-series patterns**: Day-of-week effects, trends, seasonality
- **Business metrics**: Spend, impressions, clicks, conversions, revenue, ROAS
- **Realistic relationships**: Diminishing returns, channel-specific characteristics

### 1.2.2 Explore the Data Simulator Code

Open `src/data_simulator.py` and review the key components:

**Key Concepts**:

1. **Channel Configuration**: Each channel has different characteristics
   - YouTube: Higher CTR, good for video content
   - Meta: Highest CTR/CVR, great for social engagement
   - Display: Lower efficiency, but broad reach

2. **Day-of-Week Effects**: 
   - Weekends typically have lower engagement
   - Implemented via spend multipliers

3. **Diminishing Returns**:
   - As spend increases, efficiency decreases
   - Modeled with: `efficiency_factor = 1 / (1 + spend / 1000)`

4. **ROAS Calculation**:
   - Return on Ad Spend = Revenue / Spend
   - Each channel has a base ROAS with volatility

### 1.2.3 Generate Your First Dataset

Create a script to test the data simulator:

```python
# scripts/generate_sample_data.py
import sys
sys.path.append('..')

from src.data_simulator import CampaignDataSimulator
import pandas as pd

# Initialize simulator
simulator = CampaignDataSimulator()

# Generate 90 days of data
print("Generating campaign data...")
data = simulator.generate_campaign_data(
    start_date="2024-01-01",
    end_date="2024-03-31"
)

print(f"\n✅ Generated {len(data)} records")
print(f"Date range: {data['date'].min()} to {data['date'].max()}")
print(f"Channels: {data['channel'].unique().tolist()}")

# Display summary statistics
print("\n📊 Summary by Channel:")
summary = data.groupby('channel').agg({
    'spend': ['sum', 'mean'],
    'revenue': ['sum', 'mean'],
    'conversions': 'sum',
    'roas': 'mean'
}).round(2)
print(summary)

# Display sample data
print("\n📋 Sample Data (first 10 rows):")
print(data.head(10))

# Save to CSV for exploration
data.to_csv('data/sample_campaign_data.csv', index=False)
print("\n💾 Data saved to data/sample_campaign_data.csv")
```

**Run the script**:
```bash
python scripts/generate_sample_data.py
```

**Expected output**: 
- ~270 records (90 days × 3 channels)
- Summary statistics showing differences between channels
- CSV file saved for exploration

### 1.2.4 Explore the Generated Data

Use a Jupyter notebook or Python script to explore:

```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Load data
df = pd.read_csv('data/sample_campaign_data.csv')
df['date'] = pd.to_datetime(df['date'])

# 1. Time series plot of spend by channel
plt.figure(figsize=(12, 6))
for channel in df['channel'].unique():
    channel_data = df[df['channel'] == channel]
    plt.plot(channel_data['date'], channel_data['spend'], 
             label=channel, marker='o', markersize=3)
plt.title('Daily Spend by Channel')
plt.xlabel('Date')
plt.ylabel('Spend ($)')
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('data/spend_timeseries.png')
plt.show()

# 2. ROAS comparison
plt.figure(figsize=(10, 6))
sns.boxplot(data=df, x='channel', y='roas')
plt.title('ROAS Distribution by Channel')
plt.ylabel('ROAS')
plt.savefig('data/roas_comparison.png')
plt.show()

# 3. Diminishing returns visualization
plt.figure(figsize=(10, 6))
for channel in df['channel'].unique():
    channel_data = df[df['channel'] == channel]
    plt.scatter(channel_data['spend'], channel_data['revenue'], 
               label=channel, alpha=0.6)
plt.xlabel('Spend ($)')
plt.ylabel('Revenue ($)')
plt.title('Spend vs Revenue (Diminishing Returns)')
plt.legend()
plt.savefig('data/diminishing_returns.png')
plt.show()
```

**Key Observations**:
- Different channels show different spend patterns
- ROAS varies by channel (Meta typically highest)
- Diminishing returns curve visible in spend vs revenue plot

### 1.2.5 Customize Data Generation

Experiment with different parameters:

```python
# Generate data with more volatility
simulator = CampaignDataSimulator()
data = simulator.generate_campaign_data(
    start_date="2024-01-01",
    end_date="2024-06-30"  # 6 months
)

# Add noise to make it more realistic
data_noisy = simulator.add_noise(data, noise_level=0.15)
```

**✅ Checkpoint**: You should understand how the data simulator works and be able to generate datasets of any size.

---

## Step 1.3: Data Storage

### 1.3.1 Database Schema Design

We'll use SQLite for simplicity (can switch to PostgreSQL later). Design schema:

**Tables**:

1. **campaigns** - Daily campaign metrics
   - id (PRIMARY KEY)
   - date (DATE)
   - channel (TEXT)
   - spend (REAL)
   - impressions (INTEGER)
   - clicks (INTEGER)
   - conversions (REAL)
   - revenue (REAL)
   - roas (REAL)
   - ctr (REAL)
   - cvr (REAL)

2. **forecasts** - Model predictions
   - id (PRIMARY KEY)
   - date (DATE)
   - channel (TEXT)
   - forecast_date (DATE)
   - metric_type (TEXT) - 'conversions', 'revenue', etc.
   - predicted_value (REAL)
   - lower_bound (REAL)
   - upper_bound (REAL)
   - model_name (TEXT)
   - created_at (TIMESTAMP)

3. **optimizations** - Budget allocation recommendations
   - id (PRIMARY KEY)
   - date (DATE)
   - channel (TEXT)
   - recommended_spend (REAL)
   - expected_revenue (REAL)
   - expected_roas (REAL)
   - created_at (TIMESTAMP)

### 1.3.2 Implement Database Module

The `src/database.py` module will handle:
- Database initialization
- Data insertion
- Data queries
- Connection management

**Key Functions**:

```python
# Pseudo-code structure
class CampaignDatabase:
    def __init__(self, db_path)
    def initialize_database()  # Create tables
    def insert_campaign_data(df)  # Bulk insert
    def get_campaign_data(start_date, end_date, channel=None)
    def insert_forecast(forecast_data)
    def insert_optimization(optimization_data)
    def get_latest_forecasts(channel=None)
```

### 1.3.3 Initialize Database

Create and run initialization script:

```python
# scripts/initialize_database.py
from src.database import CampaignDatabase
from src.data_simulator import CampaignDataSimulator

# Initialize database
db = CampaignDatabase('data/campaigns.db')
db.initialize_database()
print("✅ Database initialized")

# Generate and insert historical data
simulator = CampaignDataSimulator()
data = simulator.generate_campaign_data(
    start_date="2023-01-01",  # 1 year of history
    end_date="2024-03-31"
)

# Insert data
db.insert_campaign_data(data)
print(f"✅ Inserted {len(data)} campaign records")

# Verify data
sample = db.get_campaign_data('2024-01-01', '2024-01-07')
print(f"\n📊 Sample query returned {len(sample)} records")
print(sample.head())
```

### 1.3.4 Test Database Queries

Practice SQL queries:

```python
# Example queries
# 1. Total spend by channel for last 30 days
query = """
SELECT channel, SUM(spend) as total_spend
FROM campaigns
WHERE date >= date('now', '-30 days')
GROUP BY channel
"""

# 2. Average ROAS by channel and month
query = """
SELECT 
    channel,
    strftime('%Y-%m', date) as month,
    AVG(roas) as avg_roas
FROM campaigns
GROUP BY channel, month
ORDER BY month, channel
"""

# 3. Daily conversions trend
query = """
SELECT 
    date,
    SUM(conversions) as total_conversions
FROM campaigns
GROUP BY date
ORDER BY date
"""
```

**✅ Checkpoint**: You should have a working database with historical data ready for forecasting.

---

## 🧪 Exercises & Practice

### Exercise 1: Modify Data Simulator
- Add a new channel (e.g., "TikTok") to the simulator
- Adjust its characteristics in `config.yaml`
- Generate data and compare performance metrics

### Exercise 2: Data Quality Checks
- Write functions to detect anomalies in generated data
- Check for negative values, unrealistic spikes, missing data
- Create a data quality report

### Exercise 3: Database Queries
- Write SQL queries to find:
  - Best performing channel by ROAS
  - Days with highest total conversions
  - Channel with most consistent performance (lowest variance)

### Exercise 4: Data Export
- Create a function to export data to different formats (CSV, JSON, Parquet)
- Add data validation before export

---

## 📊 Phase 1 Deliverables Checklist

- [ ] Virtual environment created and activated
- [ ] All dependencies installed successfully
- [ ] `src/data_simulator.py` working and tested
- [ ] Generated sample dataset (90+ days)
- [ ] Explored data with visualizations
- [ ] `src/database.py` implemented
- [ ] Database initialized with schema
- [ ] Historical data (1 year) loaded into database
- [ ] Tested database queries

---

## 🐛 Troubleshooting

### Issue: Prophet installation fails
**Solution**: 
- Windows: Install Visual C++ Build Tools
- macOS: `xcode-select --install`
- Linux: `sudo apt-get install build-essential`

### Issue: Database locked error
**Solution**: 
- Ensure all database connections are closed
- Check if another process is using the database
- Use connection pooling properly

### Issue: Generated data looks unrealistic
**Solution**:
- Adjust parameters in `config.yaml`
- Check random seed consistency
- Review diminishing returns formula

---

## 📚 Additional Resources

- **Pandas Documentation**: https://pandas.pydata.org/docs/
- **SQLite Tutorial**: https://www.sqlitetutorial.net/
- **Data Simulation Best Practices**: Consider real-world patterns when generating synthetic data

---

## ✅ Phase 1 Complete!

Once you've completed all steps and exercises, you're ready for **Phase 2: Time-Series Forecasting**.

**Next Steps**:
1. Review your code and ensure it's well-documented
2. Commit your work to Git
3. Move on to `docs/PHASE_2.md` (coming next)

---

## 💡 Key Takeaways

1. **Synthetic Data**: Realistic synthetic data is crucial for ML projects when real data isn't available
2. **Data Structure**: Proper time-series structure (date, channel, metrics) is essential for forecasting
3. **Database Design**: Well-designed schema makes queries efficient and data management easier
4. **Reproducibility**: Using seeds and configuration files ensures reproducible results

**Great job completing Phase 1! 🎉**

