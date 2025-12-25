# Phase 2: Time-Series Forecasting - Complete ✅

## Overview

Phase 2 implements comprehensive time-series forecasting capabilities for the ad campaign optimizer. This phase includes data exploration, preprocessing, and three different forecasting models (Prophet, ETS, and LightGBM) with model comparison and selection.

## Deliverables

### 1. Forecasting Module (`src/forecasting.py`)

A unified forecasting interface with three model implementations:

#### **ProphetForecaster**
- Facebook's Prophet model for time-series forecasting
- Handles weekly seasonality automatically
- Provides confidence intervals
- Best for data with strong seasonal patterns

#### **ETSForecaster**
- Exponential Smoothing (Holt-Winters) model
- Configurable trend and seasonality
- Simpler model, faster training
- Good for simpler time-series patterns

#### **LightGBMForecaster**
- Gradient boosting model with time-series feature engineering
- Creates lag features, rolling statistics, and date features
- Can capture complex non-linear patterns
- Requires historical data for feature engineering

#### **UnifiedForecaster**
- Unified interface for all three models
- Easy switching between models
- Consistent API for training, prediction, and evaluation

### 2. Data Exploration Notebook (`notebooks/01_data_exploration.ipynb`)

Comprehensive data exploration including:
- Data loading and quality checks
- Missing value and outlier detection
- Time-series visualizations
- Seasonality analysis (day-of-week patterns)
- Channel comparison visualizations
- Correlation analysis
- Feature engineering for time-series (lag features, rolling statistics, EMAs)

### 3. Forecasting Models Notebook (`notebooks/02_forecasting_models.ipynb`)

Complete model development workflow:
- Prophet model training and evaluation
- ETS model training and evaluation
- LightGBM model training and evaluation
- Model comparison and visualization
- Best model selection per channel
- Model saving for production use

## Key Features

### Model Evaluation Metrics
- **MAE** (Mean Absolute Error): Average prediction error
- **RMSE** (Root Mean Squared Error): Penalizes larger errors more
- **MAPE** (Mean Absolute Percentage Error): Percentage-based error metric

### Model Selection Strategy
- Evaluates all three models per channel
- Selects best model based on MAPE (lower is better)
- Saves best models for production use

### Forecast Output
- 7-day forecasts per channel
- Confidence intervals (lower and upper bounds)
- Model metadata (which model was used)

## Usage Example

```python
from src.forecasting import UnifiedForecaster
from src.database import CampaignDatabase

# Load data
db = CampaignDatabase("data/campaigns.db")
df = db.get_campaign_data("2024-01-01", "2024-03-31")
db.close()

# Train Prophet model
forecaster = UnifiedForecaster('prophet')
forecaster.fit(df, target_col='conversions')

# Generate 7-day forecast
forecasts = forecaster.predict(periods=7)

# Evaluate model
metrics = forecaster.evaluate(df, target_col='conversions')
```

## File Structure

```
ad-campaign-optimizer/
├── src/
│   └── forecasting.py          # Forecasting module
├── notebooks/
│   ├── 01_data_exploration.ipynb    # Data exploration
│   └── 02_forecasting_models.ipynb  # Model development
├── models/                     # Saved models (created when saving)
└── data/
    └── final_forecasts.csv     # Forecast outputs
```

## Next Steps

Phase 2 is complete! The forecasting models are ready for Phase 3: Budget Optimization.

In Phase 3, you will:
1. Use the forecasts to predict expected ROAS
2. Build an optimization function to allocate budget
3. Implement constraints (min/max spend per channel)
4. Model diminishing returns

## Notes

- All models handle missing data gracefully
- Models are trained per channel (separate model for each channel)
- Evaluation uses a train/test split (last 7 days for testing)
- Models can be saved and loaded for production use
- LightGBM requires historical data parameter for predictions (needs features)

## Dependencies

Make sure you have installed:
- `prophet` - For Prophet forecasting
- `statsmodels` - For ETS model
- `lightgbm` - For LightGBM model
- `scikit-learn` - For evaluation metrics

All are included in `requirements.txt`.

