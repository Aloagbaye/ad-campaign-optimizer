"""
Time-Series Forecasting Module
Implements Prophet, ETS, and LightGBM models for forecasting campaign metrics
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Prophet
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("Warning: Prophet not available. Install with: pip install prophet")

# ETS (Exponential Smoothing)
try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    ETS_AVAILABLE = True
except ImportError:
    ETS_AVAILABLE = False
    print("Warning: statsmodels not available. Install with: pip install statsmodels")

# LightGBM
try:
    import lightgbm as lgb
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    print("Warning: LightGBM not available. Install with: pip install lightgbm")

import pickle
import os


def calculate_smape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """
    Calculate Symmetric Mean Absolute Percentage Error (SMAPE)
    
    SMAPE = (100/n) * Σ(|actual - predicted| / ((|actual| + |predicted|) / 2))
    
    Args:
        actual: Array of actual values
        predicted: Array of predicted values
    
    Returns:
        SMAPE value as percentage
    """
    numerator = np.abs(actual - predicted)
    denominator = (np.abs(actual) + np.abs(predicted)) / 2
    # Avoid division by zero
    denominator = np.where(denominator == 0, 1e-8, denominator)
    smape = np.mean(numerator / denominator) * 100
    return smape


def calculate_wape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """
    Calculate Weighted Absolute Percentage Error (WAPE)
    
    WAPE = (Σ|actual - predicted| / Σ|actual|) * 100
    
    Args:
        actual: Array of actual values
        predicted: Array of predicted values
    
    Returns:
        WAPE value as percentage
    """
    numerator = np.sum(np.abs(actual - predicted))
    denominator = np.sum(np.abs(actual))
    # Avoid division by zero
    if denominator == 0:
        return 0.0
    wape = (numerator / denominator) * 100
    return wape


class BaseForecaster:
    """Base class for all forecasters"""
    
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.models: Dict[str, any] = {}  # Store models per channel
        self.is_fitted = False
    
    def fit(self, df: pd.DataFrame, target_col: str = 'conversions', 
            channel_col: str = 'channel', date_col: str = 'date'):
        """
        Fit models for each channel
        
        Args:
            df: DataFrame with time-series data
            target_col: Column to forecast
            channel_col: Column with channel names
            date_col: Column with dates
        """
        raise NotImplementedError
    
    def predict(self, periods: int, channels: Optional[List[str]] = None,
                start_date: Optional[str] = None) -> pd.DataFrame:
        """
        Generate forecasts
        
        Args:
            periods: Number of periods to forecast
            channels: List of channels to forecast (default: all fitted)
            start_date: Start date for forecast (default: day after last training date)
        
        Returns:
            DataFrame with forecasts
        """
        raise NotImplementedError
    
    def evaluate(self, df: pd.DataFrame, target_col: str = 'conversions',
                 channel_col: str = 'channel', date_col: str = 'date') -> Dict:
        """
        Evaluate model performance
        
        Args:
            df: DataFrame with actual values
            target_col: Column with actual values
            channel_col: Column with channel names
            date_col: Column with dates
        
        Returns:
            Dictionary with evaluation metrics
        """
        raise NotImplementedError
    
    def save(self, filepath: str):
        """Save model to disk"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
    
    @classmethod
    def load(cls, filepath: str):
        """Load model from disk"""
        with open(filepath, 'rb') as f:
            return pickle.load(f)


class ProphetForecaster(BaseForecaster):
    """
    Prophet-based forecaster for time-series forecasting
    Good for data with strong seasonality and holidays
    """
    
    def __init__(self, **prophet_params):
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet is not installed. Install with: pip install prophet")
        super().__init__("prophet")
        self.prophet_params = prophet_params
        self.last_dates: Dict[str, datetime] = {}
    
    def fit(self, df: pd.DataFrame, target_col: str = 'conversions',
            channel_col: str = 'channel', date_col: str = 'date'):
        """Fit Prophet models for each channel"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        self.models = {}
        channels = df[channel_col].unique()
        
        for channel in channels:
            channel_data = df[df[channel_col] == channel].copy()
            channel_data = channel_data.sort_values(date_col)
            
            # Prepare data for Prophet (requires 'ds' and 'y' columns)
            prophet_df = pd.DataFrame({
                'ds': channel_data[date_col],
                'y': channel_data[target_col]
            })
            
            # Remove any NaN or infinite values
            prophet_df = prophet_df.replace([np.inf, -np.inf], np.nan)
            prophet_df = prophet_df.dropna()
            
            if len(prophet_df) < 2:
                print(f"Warning: Not enough data for {channel}, skipping")
                continue
            
            # Create and fit Prophet model
            model = Prophet(
                weekly_seasonality=True,
                daily_seasonality=False,
                yearly_seasonality=False,
                **self.prophet_params
            )
            
            try:
                model.fit(prophet_df)
                self.models[channel] = model
                self.last_dates[channel] = channel_data[date_col].max()
            except Exception as e:
                print(f"Error fitting Prophet model for {channel}: {e}")
                continue
        
        self.is_fitted = True
        print(f"✅ Fitted Prophet models for {len(self.models)} channels")
    
    def predict(self, periods: int, channels: Optional[List[str]] = None,
                start_date: Optional[str] = None, historical_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate forecasts using Prophet"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        if channels is None:
            channels = list(self.models.keys())
        
        forecasts = []
        
        for channel in channels:
            if channel not in self.models:
                print(f"Warning: No model found for {channel}, skipping")
                continue
            
            model = self.models[channel]
            
            # Create future dataframe
            if start_date:
                future_start = pd.to_datetime(start_date)
            else:
                future_start = self.last_dates[channel] + timedelta(days=1)
            
            future = pd.date_range(start=future_start, periods=periods, freq='D')
            future_df = pd.DataFrame({'ds': future})
            
            # Generate forecast
            forecast = model.predict(future_df)
            
            # Extract predictions and confidence intervals
            forecast_df = pd.DataFrame({
                'date': forecast['ds'],
                'channel': channel,
                'predicted_value': forecast['yhat'],
                'lower_bound': forecast['yhat_lower'],
                'upper_bound': forecast['yhat_upper']
            })
            
            forecasts.append(forecast_df)
        
        if not forecasts:
            return pd.DataFrame()
        
        result = pd.concat(forecasts, ignore_index=True)
        return result
    
    def evaluate(self, df: pd.DataFrame, target_col: str = 'conversions',
                 channel_col: str = 'channel', date_col: str = 'date') -> Dict:
        """Evaluate Prophet model performance"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Split data: use last 7 days for testing
        test_days = 7
        max_date = df[date_col].max()
        test_start = max_date - timedelta(days=test_days - 1)
        
        train_df = df[df[date_col] < test_start].copy()
        test_df = df[df[date_col] >= test_start].copy()
        
        # Fit on training data
        self.fit(train_df, target_col, channel_col, date_col)
        
        # Predict on test period
        predictions = self.predict(periods=test_days)
        
        # Merge predictions with actuals
        test_df = test_df.merge(
            predictions[['date', 'channel', 'predicted_value']],
            on=['date', 'channel'],
            how='left'
        )
        
        # Calculate metrics per channel
        metrics = {}
        for channel in test_df[channel_col].unique():
            channel_test = test_df[test_df[channel_col] == channel].copy()
            channel_test = channel_test.dropna(subset=['predicted_value'])
            
            if len(channel_test) == 0:
                continue
            
            actual = channel_test[target_col].values
            pred = channel_test['predicted_value'].values
            
            mae = mean_absolute_error(actual, pred)
            rmse = np.sqrt(mean_squared_error(actual, pred))
            mape = np.mean(np.abs((actual - pred) / (actual + 1e-8))) * 100
            smape = calculate_smape(actual, pred)
            wape = calculate_wape(actual, pred)
            
            metrics[channel] = {
                'mae': mae,
                'rmse': rmse,
                'mape': mape,
                'smape': smape,
                'wape': wape,
                'n_samples': len(channel_test)
            }
        
        # Overall metrics
        all_actual = test_df[target_col].dropna().values
        all_pred = test_df['predicted_value'].dropna().values
        
        if len(all_actual) > 0 and len(all_pred) > 0:
            min_len = min(len(all_actual), len(all_pred))
            all_actual = all_actual[:min_len]
            all_pred = all_pred[:min_len]
            
            metrics['overall'] = {
                'mae': mean_absolute_error(all_actual, all_pred),
                'rmse': np.sqrt(mean_squared_error(all_actual, all_pred)),
                'mape': np.mean(np.abs((all_actual - all_pred) / (all_actual + 1e-8))) * 100,
                'smape': calculate_smape(all_actual, all_pred),
                'wape': calculate_wape(all_actual, all_pred),
                'n_samples': min_len
            }
        
        return metrics


class ETSForecaster(BaseForecaster):
    """
    Exponential Smoothing (ETS) forecaster
    Good for simpler time-series patterns without strong seasonality
    """
    
    def __init__(self, trend: str = 'add', seasonal: Optional[str] = None, 
                 seasonal_periods: Optional[int] = None):
        if not ETS_AVAILABLE:
            raise ImportError("statsmodels is not installed. Install with: pip install statsmodels")
        super().__init__("ets")
        self.trend = trend
        self.seasonal = seasonal
        self.seasonal_periods = seasonal_periods
        self.last_dates: Dict[str, datetime] = {}
    
    def fit(self, df: pd.DataFrame, target_col: str = 'conversions',
            channel_col: str = 'channel', date_col: str = 'date'):
        """Fit ETS models for each channel"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        self.models = {}
        channels = df[channel_col].unique()
        
        for channel in channels:
            channel_data = df[df[channel_col] == channel].copy()
            channel_data = channel_data.sort_values(date_col)
            
            # Prepare time series
            ts = channel_data.set_index(date_col)[target_col]
            ts = ts.replace([np.inf, -np.inf], np.nan)
            ts = ts.dropna()
            
            if len(ts) < 2:
                print(f"Warning: Not enough data for {channel}, skipping")
                continue
            
            # Fit ETS model
            try:
                model = ExponentialSmoothing(
                    ts,
                    trend=self.trend,
                    seasonal=self.seasonal,
                    seasonal_periods=self.seasonal_periods
                )
                fitted_model = model.fit()
                self.models[channel] = fitted_model
                self.last_dates[channel] = channel_data[date_col].max()
            except Exception as e:
                print(f"Error fitting ETS model for {channel}: {e}")
                continue
        
        self.is_fitted = True
        print(f"✅ Fitted ETS models for {len(self.models)} channels")
    
    def predict(self, periods: int, channels: Optional[List[str]] = None,
                start_date: Optional[str] = None, historical_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate forecasts using ETS"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        if channels is None:
            channels = list(self.models.keys())
        
        forecasts = []
        
        for channel in channels:
            if channel not in self.models:
                print(f"Warning: No model found for {channel}, skipping")
                continue
            
            model = self.models[channel]
            
            # Generate forecast
            forecast_result = model.forecast(steps=periods)
            forecast_ci = model.forecast(steps=periods)
            
            # Create date range
            if start_date:
                future_start = pd.to_datetime(start_date)
            else:
                future_start = self.last_dates[channel] + timedelta(days=1)
            
            future = pd.date_range(start=future_start, periods=periods, freq='D')
            
            # ETS doesn't provide confidence intervals easily, so we estimate them
            # using the forecast standard error
            forecast_std = np.std(forecast_result) if len(forecast_result) > 1 else abs(forecast_result[0]) * 0.1
            
            forecast_df = pd.DataFrame({
                'date': future,
                'channel': channel,
                'predicted_value': forecast_result,
                'lower_bound': forecast_result - 1.96 * forecast_std,
                'upper_bound': forecast_result + 1.96 * forecast_std
            })
            
            # Ensure lower bound is non-negative for conversions
            forecast_df['lower_bound'] = forecast_df['lower_bound'].clip(lower=0)
            
            forecasts.append(forecast_df)
        
        if not forecasts:
            return pd.DataFrame()
        
        result = pd.concat(forecasts, ignore_index=True)
        return result
    
    def evaluate(self, df: pd.DataFrame, target_col: str = 'conversions',
                 channel_col: str = 'channel', date_col: str = 'date') -> Dict:
        """Evaluate ETS model performance"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Split data: use last 7 days for testing
        test_days = 7
        max_date = df[date_col].max()
        test_start = max_date - timedelta(days=test_days - 1)
        
        train_df = df[df[date_col] < test_start].copy()
        test_df = df[df[date_col] >= test_start].copy()
        
        # Fit on training data
        self.fit(train_df, target_col, channel_col, date_col)
        
        # Predict on test period
        predictions = self.predict(periods=test_days)
        
        # Merge predictions with actuals
        test_df = test_df.merge(
            predictions[['date', 'channel', 'predicted_value']],
            on=['date', 'channel'],
            how='left'
        )
        
        # Calculate metrics per channel
        metrics = {}
        for channel in test_df[channel_col].unique():
            channel_test = test_df[test_df[channel_col] == channel].copy()
            channel_test = channel_test.dropna(subset=['predicted_value'])
            
            if len(channel_test) == 0:
                continue
            
            actual = channel_test[target_col].values
            pred = channel_test['predicted_value'].values
            
            mae = mean_absolute_error(actual, pred)
            rmse = np.sqrt(mean_squared_error(actual, pred))
            mape = np.mean(np.abs((actual - pred) / (actual + 1e-8))) * 100
            smape = calculate_smape(actual, pred)
            wape = calculate_wape(actual, pred)
            
            metrics[channel] = {
                'mae': mae,
                'rmse': rmse,
                'mape': mape,
                'smape': smape,
                'wape': wape,
                'n_samples': len(channel_test)
            }
        
        # Overall metrics
        all_actual = test_df[target_col].dropna().values
        all_pred = test_df['predicted_value'].dropna().values
        
        if len(all_actual) > 0 and len(all_pred) > 0:
            min_len = min(len(all_actual), len(all_pred))
            all_actual = all_actual[:min_len]
            all_pred = all_pred[:min_len]
            
            metrics['overall'] = {
                'mae': mean_absolute_error(all_actual, all_pred),
                'rmse': np.sqrt(mean_squared_error(all_actual, all_pred)),
                'mape': np.mean(np.abs((all_actual - all_pred) / (all_actual + 1e-8))) * 100,
                'smape': calculate_smape(all_actual, all_pred),
                'wape': calculate_wape(all_actual, all_pred),
                'n_samples': min_len
            }
        
        return metrics


class LightGBMForecaster(BaseForecaster):
    """
    LightGBM-based forecaster with time-series feature engineering
    Good for complex patterns and when you have additional features
    """
    
    def __init__(self, n_lags: int = 7, n_leads: int = 0, **lgb_params):
        if not LIGHTGBM_AVAILABLE:
            raise ImportError("LightGBM is not installed. Install with: pip install lightgbm")
        super().__init__("lightgbm")
        self.n_lags = n_lags
        self.n_leads = n_leads
        self.lgb_params = {
            'objective': 'regression',
            'metric': 'rmse',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.9,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1,
            **lgb_params
        }
        self.last_dates: Dict[str, datetime] = {}
        self.feature_cols: Dict[str, List[str]] = {}
    
    def _create_features(self, df: pd.DataFrame, target_col: str, 
                        date_col: str) -> pd.DataFrame:
        """Create time-series features"""
        df = df.copy()
        df = df.sort_values(date_col)
        
        # Date features
        df['year'] = df[date_col].dt.year
        df['month'] = df[date_col].dt.month
        df['day'] = df[date_col].dt.day
        df['day_of_week'] = df[date_col].dt.dayofweek
        df['day_of_year'] = df[date_col].dt.dayofyear
        df['week_of_year'] = df[date_col].dt.isocalendar().week
        df['is_weekend'] = (df[date_col].dt.dayofweek >= 5).astype(int)
        
        # Lag features
        for lag in range(1, self.n_lags + 1):
            df[f'lag_{lag}'] = df[target_col].shift(lag)
        
        # Rolling statistics
        for window in [3, 7, 14]:
            df[f'rolling_mean_{window}'] = df[target_col].rolling(window=window, min_periods=1).mean()
            df[f'rolling_std_{window}'] = df[target_col].rolling(window=window, min_periods=1).std()
            df[f'rolling_max_{window}'] = df[target_col].rolling(window=window, min_periods=1).max()
            df[f'rolling_min_{window}'] = df[target_col].rolling(window=window, min_periods=1).min()
        
        # Exponential moving averages
        for alpha in [0.3, 0.5, 0.7]:
            df[f'ema_{alpha}'] = df[target_col].ewm(alpha=alpha, adjust=False).mean()
        
        return df
    
    def fit(self, df: pd.DataFrame, target_col: str = 'conversions',
            channel_col: str = 'channel', date_col: str = 'date'):
        """Fit LightGBM models for each channel"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        self.models = {}
        channels = df[channel_col].unique()
        
        for channel in channels:
            channel_data = df[df[channel_col] == channel].copy()
            channel_data = channel_data.sort_values(date_col)
            
            # Create features
            channel_data = self._create_features(channel_data, target_col, date_col)
            
            # Remove rows with NaN (from lag features)
            channel_data = channel_data.dropna()
            
            if len(channel_data) < self.n_lags + 5:
                print(f"Warning: Not enough data for {channel}, skipping")
                continue
            
            # Prepare features and target
            feature_cols = [col for col in channel_data.columns 
                          if col not in [date_col, channel_col, target_col]]
            
            X = channel_data[feature_cols].values
            y = channel_data[target_col].values
            
            # Train LightGBM model
            try:
                train_data = lgb.Dataset(X, label=y)
                model = lgb.train(
                    self.lgb_params,
                    train_data,
                    num_boost_round=100,
                    valid_sets=[train_data],
                    callbacks=[lgb.early_stopping(stopping_rounds=10, verbose=False)]
                )
                self.models[channel] = model
                self.feature_cols[channel] = feature_cols
                self.last_dates[channel] = channel_data[date_col].max()
            except Exception as e:
                print(f"Error fitting LightGBM model for {channel}: {e}")
                continue
        
        self.is_fitted = True
        print(f"✅ Fitted LightGBM models for {len(self.models)} channels")
    
    def predict(self, periods: int, channels: Optional[List[str]] = None,
                start_date: Optional[str] = None, 
                historical_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate forecasts using LightGBM"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        if channels is None:
            channels = list(self.models.keys())
        
        if historical_data is None:
            raise ValueError("LightGBM requires historical_data for feature engineering")
        
        forecasts = []
        
        for channel in channels:
            if channel not in self.models:
                print(f"Warning: No model found for {channel}, skipping")
                continue
            
            model = self.models[channel]
            feature_cols = self.feature_cols[channel]
            
            # Get historical data for this channel
            hist_data = historical_data[historical_data['channel'] == channel].copy()
            hist_data = hist_data.sort_values('date')
            
            # Create date range for forecast
            if start_date:
                future_start = pd.to_datetime(start_date)
            else:
                future_start = self.last_dates[channel] + timedelta(days=1)
            
            future = pd.date_range(start=future_start, periods=periods, freq='D')
            
            # Generate forecasts iteratively (each forecast depends on previous ones)
            predictions = []
            lower_bounds = []
            upper_bounds = []
            
            # Use last known values for initial features
            current_data = hist_data.copy()
            
            for i, date in enumerate(future):
                # Create features for this date
                temp_df = pd.DataFrame({
                    'date': [date],
                    'channel': [channel]
                })
                
                # Add the last known target value (will be updated iteratively)
                if i == 0:
                    last_value = current_data['conversions'].iloc[-1]
                else:
                    last_value = predictions[-1]
                
                temp_df['conversions'] = [last_value]
                
                # Create features
                combined_data = pd.concat([current_data, temp_df], ignore_index=True)
                combined_data = self._create_features(combined_data, 'conversions', 'date')
                
                # Get features for prediction
                features = combined_data.iloc[-1][feature_cols].values.reshape(1, -1)
                
                # Predict
                pred = model.predict(features)[0]
                predictions.append(max(0, pred))  # Ensure non-negative
                
                # Estimate confidence intervals (simplified)
                pred_std = abs(pred) * 0.15  # Assume 15% uncertainty
                lower_bounds.append(max(0, pred - 1.96 * pred_std))
                upper_bounds.append(pred + 1.96 * pred_std)
                
                # Update current_data for next iteration
                temp_df['conversions'] = [pred]
                current_data = pd.concat([current_data, temp_df], ignore_index=True)
            
            forecast_df = pd.DataFrame({
                'date': future,
                'channel': channel,
                'predicted_value': predictions,
                'lower_bound': lower_bounds,
                'upper_bound': upper_bounds
            })
            
            forecasts.append(forecast_df)
        
        if not forecasts:
            return pd.DataFrame()
        
        result = pd.concat(forecasts, ignore_index=True)
        return result
    
    def evaluate(self, df: pd.DataFrame, target_col: str = 'conversions',
                 channel_col: str = 'channel', date_col: str = 'date') -> Dict:
        """Evaluate LightGBM model performance"""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Split data: use last 7 days for testing
        test_days = 7
        max_date = df[date_col].max()
        test_start = max_date - timedelta(days=test_days - 1)
        
        train_df = df[df[date_col] < test_start].copy()
        test_df = df[df[date_col] >= test_start].copy()
        
        # Fit on training data
        self.fit(train_df, target_col, channel_col, date_col)
        
        # Predict on test period (need historical data for features)
        predictions = self.predict(periods=test_days, historical_data=train_df)
        
        # Merge predictions with actuals
        test_df = test_df.merge(
            predictions[['date', 'channel', 'predicted_value']],
            on=['date', 'channel'],
            how='left'
        )
        
        # Calculate metrics per channel
        metrics = {}
        for channel in test_df[channel_col].unique():
            channel_test = test_df[test_df[channel_col] == channel].copy()
            channel_test = channel_test.dropna(subset=['predicted_value'])
            
            if len(channel_test) == 0:
                continue
            
            actual = channel_test[target_col].values
            pred = channel_test['predicted_value'].values
            
            mae = mean_absolute_error(actual, pred)
            rmse = np.sqrt(mean_squared_error(actual, pred))
            mape = np.mean(np.abs((actual - pred) / (actual + 1e-8))) * 100
            smape = calculate_smape(actual, pred)
            wape = calculate_wape(actual, pred)
            
            metrics[channel] = {
                'mae': mae,
                'rmse': rmse,
                'mape': mape,
                'smape': smape,
                'wape': wape,
                'n_samples': len(channel_test)
            }
        
        # Overall metrics
        all_actual = test_df[target_col].dropna().values
        all_pred = test_df['predicted_value'].dropna().values
        
        if len(all_actual) > 0 and len(all_pred) > 0:
            min_len = min(len(all_actual), len(all_pred))
            all_actual = all_actual[:min_len]
            all_pred = all_pred[:min_len]
            
            metrics['overall'] = {
                'mae': mean_absolute_error(all_actual, all_pred),
                'rmse': np.sqrt(mean_squared_error(all_actual, all_pred)),
                'mape': np.mean(np.abs((all_actual - all_pred) / (all_actual + 1e-8))) * 100,
                'smape': calculate_smape(all_actual, all_pred),
                'wape': calculate_wape(all_actual, all_pred),
                'n_samples': min_len
            }
        
        return metrics


class UnifiedForecaster:
    """
    Unified interface for all forecasting models
    Allows easy switching between models and ensemble forecasting
    """
    
    def __init__(self, model_type: str = 'prophet', **model_params):
        """
        Initialize forecaster
        
        Args:
            model_type: 'prophet', 'ets', or 'lightgbm'
            **model_params: Parameters to pass to the specific model
        """
        self.model_type = model_type.lower()
        
        if self.model_type == 'prophet':
            self.forecaster = ProphetForecaster(**model_params)
        elif self.model_type == 'ets':
            self.forecaster = ETSForecaster(**model_params)
        elif self.model_type == 'lightgbm':
            self.forecaster = LightGBMForecaster(**model_params)
        else:
            raise ValueError(f"Unknown model_type: {model_type}. Choose from 'prophet', 'ets', 'lightgbm'")
    
    def fit(self, df: pd.DataFrame, target_col: str = 'conversions',
            channel_col: str = 'channel', date_col: str = 'date'):
        """Fit the forecasting model"""
        return self.forecaster.fit(df, target_col, channel_col, date_col)
    
    def predict(self, periods: int, channels: Optional[List[str]] = None,
                start_date: Optional[str] = None,
                historical_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate forecasts"""
        if self.model_type == 'lightgbm' and historical_data is None:
            raise ValueError("LightGBM requires historical_data parameter")
        
        return self.forecaster.predict(periods, channels, start_date, historical_data)
    
    def evaluate(self, df: pd.DataFrame, target_col: str = 'conversions',
                 channel_col: str = 'channel', date_col: str = 'date') -> Dict:
        """Evaluate model performance"""
        return self.forecaster.evaluate(df, target_col, channel_col, date_col)
    
    def save(self, filepath: str):
        """Save model to disk"""
        self.forecaster.save(filepath)
    
    @classmethod
    def load(cls, filepath: str):
        """Load model from disk"""
        # Note: This is a simplified version. In production, you'd want to
        # store model_type along with the model
        raise NotImplementedError("Use BaseForecaster.load() directly for now")


if __name__ == "__main__":
    # Example usage
    from src.database import CampaignDatabase
    
    # Load data
    db = CampaignDatabase("data/campaigns.db")
    df = db.get_campaign_data("2024-01-01", "2024-03-31")
    db.close()
    
    print(f"Loaded {len(df)} records")
    print(f"Channels: {df['channel'].unique()}")
    
    # Test Prophet
    print("\n" + "="*60)
    print("Testing Prophet Forecaster")
    print("="*60)
    prophet = UnifiedForecaster('prophet')
    prophet.fit(df, target_col='conversions')
    forecasts = prophet.predict(periods=7)
    print("\n7-day Forecast:")
    print(forecasts)
    
    # Evaluate
    metrics = prophet.evaluate(df, target_col='conversions')
    print("\nEvaluation Metrics:")
    for channel, metric in metrics.items():
        if channel != 'overall':
            print(f"{channel}: MAE={metric['mae']:.2f}, RMSE={metric['rmse']:.2f}, MAPE={metric['mape']:.1f}%")
    
    if 'overall' in metrics:
        print(f"\nOverall: MAE={metrics['overall']['mae']:.2f}, "
              f"RMSE={metrics['overall']['rmse']:.2f}, "
              f"MAPE={metrics['overall']['mape']:.1f}%")

