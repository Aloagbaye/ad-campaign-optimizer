"""
Model Versioning and Monitoring Module
Tracks model performance over time and detects model drift
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


class ModelMonitor:
    """
    Monitors model performance and tracks versions
    """
    
    def __init__(self, monitoring_dir: str = "models/monitoring"):
        """
        Initialize model monitor
        
        Args:
            monitoring_dir: Directory to store monitoring data
        """
        self.monitoring_dir = Path(monitoring_dir)
        self.monitoring_dir.mkdir(parents=True, exist_ok=True)
        self.performance_log_path = self.monitoring_dir / "performance_log.json"
        self.model_versions_path = self.monitoring_dir / "model_versions.json"
    
    def log_performance(
        self,
        model_name: str,
        channel: str,
        metrics: Dict,
        forecast_date: str,
        model_version: str = "1.0"
    ):
        """
        Log model performance metrics
        
        Args:
            model_name: Name of the model (prophet, ets, lightgbm)
            channel: Channel name
            metrics: Dictionary with metrics (mae, rmse, mape, smape, wape)
            forecast_date: Date of the forecast
            model_version: Version of the model
        """
        try:
            # Load existing log
            if self.performance_log_path.exists():
                with open(self.performance_log_path, 'r') as f:
                    performance_log = json.load(f)
            else:
                performance_log = []
            
            # Add new entry
            entry = {
                'timestamp': datetime.now().isoformat(),
                'model_name': model_name,
                'channel': channel,
                'model_version': model_version,
                'forecast_date': forecast_date,
                'metrics': metrics
            }
            
            performance_log.append(entry)
            
            # Save log
            with open(self.performance_log_path, 'w') as f:
                json.dump(performance_log, f, indent=2)
            
            logger.info(f"Logged performance for {model_name} - {channel}")
            
        except Exception as e:
            logger.error(f"Error logging performance: {e}")
    
    def get_performance_history(
        self,
        model_name: Optional[str] = None,
        channel: Optional[str] = None,
        days: int = 30
    ) -> pd.DataFrame:
        """
        Get performance history
        
        Args:
            model_name: Filter by model name
            channel: Filter by channel
            days: Number of days to look back
        
        Returns:
            DataFrame with performance history
        """
        if not self.performance_log_path.exists():
            return pd.DataFrame()
        
        try:
            with open(self.performance_log_path, 'r') as f:
                performance_log = json.load(f)
            
            df = pd.DataFrame(performance_log)
            
            if df.empty:
                return df
            
            # Convert timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by date
            cutoff_date = datetime.now() - timedelta(days=days)
            df = df[df['timestamp'] >= cutoff_date]
            
            # Filter by model
            if model_name:
                df = df[df['model_name'] == model_name]
            
            # Filter by channel
            if channel:
                df = df[df['channel'] == channel]
            
            # Expand metrics
            if 'metrics' in df.columns:
                metrics_df = pd.json_normalize(df['metrics'])
                df = pd.concat([df.drop('metrics', axis=1), metrics_df], axis=1)
            
            return df
            
        except Exception as e:
            logger.error(f"Error loading performance history: {e}")
            return pd.DataFrame()
    
    def detect_drift(
        self,
        model_name: str,
        channel: str,
        current_mape: float,
        threshold_multiplier: float = 1.5
    ) -> Dict:
        """
        Detect model drift by comparing current performance to historical
        
        Args:
            model_name: Model name
            channel: Channel name
            current_mape: Current MAPE value
            threshold_multiplier: Multiplier for drift threshold (default 1.5x)
        
        Returns:
            Dictionary with drift detection results
        """
        try:
            history = self.get_performance_history(model_name=model_name, channel=channel, days=30)
            
            if history.empty or 'mape' not in history.columns:
                return {
                    'drift_detected': False,
                    'reason': 'Insufficient historical data'
                }
            
            # Calculate baseline (mean of last 30 days)
            baseline_mape = history['mape'].mean()
            threshold = baseline_mape * threshold_multiplier
            
            drift_detected = current_mape > threshold
            
            return {
                'drift_detected': drift_detected,
                'current_mape': current_mape,
                'baseline_mape': baseline_mape,
                'threshold': threshold,
                'drift_percentage': ((current_mape - baseline_mape) / baseline_mape * 100) if baseline_mape > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error detecting drift: {e}")
            return {
                'drift_detected': False,
                'error': str(e)
            }
    
    def register_model_version(
        self,
        model_name: str,
        channel: str,
        version: str,
        model_path: str,
        metrics: Dict,
        notes: Optional[str] = None
    ):
        """
        Register a new model version
        
        Args:
            model_name: Model name
            channel: Channel name
            version: Version string (e.g., "1.0", "1.1")
            model_path: Path to saved model
            metrics: Performance metrics
            notes: Optional notes about this version
        """
        try:
            # Load existing versions
            if self.model_versions_path.exists():
                with open(self.model_versions_path, 'r') as f:
                    versions = json.load(f)
            else:
                versions = {}
            
            # Create key
            key = f"{model_name}_{channel}"
            
            if key not in versions:
                versions[key] = []
            
            # Add new version
            version_entry = {
                'version': version,
                'model_path': model_path,
                'timestamp': datetime.now().isoformat(),
                'metrics': metrics,
                'notes': notes
            }
            
            versions[key].append(version_entry)
            
            # Keep only last 10 versions
            versions[key] = versions[key][-10:]
            
            # Save
            with open(self.model_versions_path, 'w') as f:
                json.dump(versions, f, indent=2)
            
            logger.info(f"Registered model version {version} for {model_name} - {channel}")
            
        except Exception as e:
            logger.error(f"Error registering model version: {e}")
    
    def get_latest_version(self, model_name: str, channel: str) -> Optional[Dict]:
        """
        Get latest model version for a model/channel
        
        Args:
            model_name: Model name
            channel: Channel name
        
        Returns:
            Dictionary with version info or None
        """
        try:
            if not self.model_versions_path.exists():
                return None
            
            with open(self.model_versions_path, 'r') as f:
                versions = json.load(f)
            
            key = f"{model_name}_{channel}"
            
            if key not in versions or not versions[key]:
                return None
            
            # Return latest version
            return versions[key][-1]
            
        except Exception as e:
            logger.error(f"Error getting latest version: {e}")
            return None
    
    def get_performance_summary(self, days: int = 30) -> pd.DataFrame:
        """
        Get performance summary by model and channel
        
        Args:
            days: Number of days to summarize
        
        Returns:
            DataFrame with summary statistics
        """
        history = self.get_performance_history(days=days)
        
        if history.empty:
            return pd.DataFrame()
        
        # Group by model and channel
        summary = history.groupby(['model_name', 'channel']).agg({
            'mae': ['mean', 'std'],
            'rmse': ['mean', 'std'],
            'mape': ['mean', 'std'],
            'smape': ['mean', 'std'],
            'wape': ['mean', 'std']
        }).round(2)
        
        return summary


if __name__ == "__main__":
    # Example usage
    monitor = ModelMonitor()
    
    # Log performance
    monitor.log_performance(
        model_name='prophet',
        channel='youtube',
        metrics={'mae': 10.5, 'rmse': 12.3, 'mape': 8.2, 'smape': 7.8, 'wape': 8.0},
        forecast_date='2024-04-01',
        model_version='1.0'
    )
    
    # Check for drift
    drift_result = monitor.detect_drift('prophet', 'youtube', current_mape=15.0)
    print("Drift Detection:", drift_result)
    
    # Get summary
    summary = monitor.get_performance_summary(days=30)
    print("\nPerformance Summary:")
    print(summary)

