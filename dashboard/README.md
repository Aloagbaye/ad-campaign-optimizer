# Ad Campaign Budget Optimizer - Dashboard

Interactive Streamlit dashboard for visualizing forecasts, optimization results, and performance metrics.

## Quick Start

```bash
# From project root
streamlit run dashboard/app.py
```

The dashboard will open in your browser at `http://localhost:8501`

## Features

- **Overview**: High-level campaign metrics and trends
- **Forecasts**: Generate and visualize time-series forecasts
- **Optimization**: Interactive budget allocation optimization
- **Performance Metrics**: Detailed channel performance analysis

## Requirements

- Python 3.8+
- Streamlit
- Plotly
- Pandas
- NumPy

See `requirements.txt` for full dependency list.

## Usage

1. **Load Data**: Ensure you have campaign data in the database (run Phase 1 scripts)
2. **Navigate**: Use the sidebar to switch between pages
3. **Generate Forecasts**: Select model and period, then click "Generate Forecasts"
4. **Optimize Budget**: Set parameters and click "Optimize Budget Allocation"
5. **Explore Metrics**: Select date range and channels to analyze performance

## Pages

### 🏠 Overview
- Key metrics summary
- Channel performance table
- Time series visualizations

### 📈 Forecasts
- Interactive forecast generation
- Model selection (Prophet/ETS/LightGBM)
- Confidence intervals
- CSV download

### 💰 Optimization
- Budget allocation optimization
- Current vs optimized comparison
- Interactive parameter controls
- Visual allocation charts

### 📊 Performance Metrics
- Channel performance comparison
- ROAS trends
- Conversion funnel
- Budget efficiency metrics

