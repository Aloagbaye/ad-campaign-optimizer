"""
Batch Inference Script for Daily Budget Optimization
Runs forecasts and optimization, saves results to database
Idempotent and safe to run multiple times
"""

import sys
from pathlib import Path
import logging
from datetime import datetime, timedelta
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.database import CampaignDatabase
from src.forecasting import UnifiedForecaster
from src.optimizer import BudgetOptimizer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/batch_inference.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_latest_data(db_path: str, days: int = 90) -> pd.DataFrame:
    """
    Load latest campaign data from database
    
    Args:
        db_path: Path to database
        days: Number of days of historical data to load
    
    Returns:
        DataFrame with campaign data
    """
    try:
        db = CampaignDatabase(db_path)
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        df = db.get_campaign_data(str(start_date), str(end_date))
        db.close()
        
        logger.info(f"Loaded {len(df)} records from {start_date} to {end_date}")
        return df
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        raise


def generate_forecasts(df: pd.DataFrame, model_type: str = 'prophet', 
                       periods: int = 7) -> pd.DataFrame:
    """
    Generate forecasts for all channels
    
    Args:
        df: Historical campaign data
        model_type: Forecast model type ('prophet', 'ets', 'lightgbm')
        periods: Number of days to forecast
    
    Returns:
        DataFrame with forecasts
    """
    try:
        logger.info(f"Generating {periods}-day forecasts using {model_type} model...")
        
        forecaster = UnifiedForecaster(model_type)
        forecaster.fit(df, target_col='conversions')
        
        if model_type == 'lightgbm':
            forecasts = forecaster.predict(periods=periods, historical_data=df)
        else:
            forecasts = forecaster.predict(periods=periods)
        
        logger.info(f"Generated forecasts for {len(forecasts)} channel-days")
        return forecasts
    except Exception as e:
        logger.error(f"Error generating forecasts: {e}")
        raise


def save_forecasts(forecasts: pd.DataFrame, db_path: str):
    """
    Save forecasts to database
    
    Args:
        forecasts: DataFrame with forecasts
        db_path: Path to database
    """
    try:
        db = CampaignDatabase(db_path)
        today = datetime.now().date()
        
        for _, row in forecasts.iterrows():
            db.insert_forecast(
                date=str(today),
                channel=row['channel'],
                forecast_date=str(row['date'].date()),
                metric_type='conversions',
                predicted_value=row['predicted_value'],
                lower_bound=row.get('lower_bound'),
                upper_bound=row.get('upper_bound'),
                model_name='prophet'  # Could be parameterized
            )
        
        db.close()
        logger.info(f"Saved {len(forecasts)} forecasts to database")
    except Exception as e:
        logger.error(f"Error saving forecasts: {e}")
        raise


def optimize_budget(df: pd.DataFrame, forecasts: pd.DataFrame, 
                   total_budget: float = 1000.0,
                   diminishing_factor: float = 0.9) -> dict:
    """
    Optimize budget allocation
    
    Args:
        df: Historical campaign data
        forecasts: Forecasted conversions
        total_budget: Total daily budget
        diminishing_factor: Diminishing returns factor
    
    Returns:
        Dictionary with optimization results
    """
    try:
        logger.info(f"Optimizing budget allocation (total: ${total_budget:.2f})...")
        
        # Calculate forecasted ROAS from historical data
        channels = df['channel'].unique().tolist()
        forecasted_roas = {}
        for channel in channels:
            channel_data = df[df['channel'] == channel]
            forecasted_roas[channel] = channel_data['roas'].mean()
        
        # Set constraints
        min_spend = {ch: total_budget * 0.1 for ch in channels}  # 10% min
        max_spend_per_channel = {ch: total_budget * 0.6 for ch in channels}  # 60% max
        
        # Optimize
        optimizer = BudgetOptimizer(method='scipy')
        result = optimizer.optimize(
            channels=channels,
            forecasted_roas=forecasted_roas,
            total_budget=total_budget,
            min_spend=min_spend,
            max_spend_per_channel=max_spend_per_channel,
            diminishing_factor=diminishing_factor
        )
        
        logger.info(f"Optimization completed. Expected revenue: ${result['expected_revenue']:.2f}")
        return result
    except Exception as e:
        logger.error(f"Error optimizing budget: {e}")
        raise


def save_optimization(result: dict, db_path: str, total_budget: float):
    """
    Save optimization results to database
    
    Args:
        result: Optimization result dictionary
        db_path: Path to database
        total_budget: Total budget used
    """
    try:
        db = CampaignDatabase(db_path)
        today = datetime.now().date()
        
        for channel, spend in result['allocation'].items():
            # Calculate expected revenue for this channel
            channel_revenue = result['expected_revenue'] * (spend / total_budget)
            
            db.insert_optimization(
                date=str(today),
                channel=channel,
                recommended_spend=spend,
                expected_revenue=channel_revenue,
                expected_roas=result['expected_roas'],
                total_budget=total_budget
            )
        
        db.close()
        logger.info(f"Saved optimization results for {len(result['allocation'])} channels")
    except Exception as e:
        logger.error(f"Error saving optimization: {e}")
        raise


def run_batch_inference(
    db_path: str = "data/campaigns.db",
    model_type: str = 'prophet',
    forecast_periods: int = 7,
    total_budget: float = 1000.0,
    historical_days: int = 90
):
    """
    Main batch inference function
    
    Args:
        db_path: Path to database
        model_type: Forecast model type
        forecast_periods: Number of days to forecast
        total_budget: Total daily budget
        historical_days: Days of historical data to use
    """
    logger.info("=" * 60)
    logger.info("Starting Batch Inference Pipeline")
    logger.info("=" * 60)
    
    try:
        # Step 1: Load data
        logger.info("Step 1: Loading latest campaign data...")
        df = load_latest_data(db_path, days=historical_days)
        
        if df.empty:
            logger.warning("No data available. Skipping batch inference.")
            return
        
        # Step 2: Generate forecasts
        logger.info("Step 2: Generating forecasts...")
        forecasts = generate_forecasts(df, model_type=model_type, periods=forecast_periods)
        
        # Step 3: Save forecasts
        logger.info("Step 3: Saving forecasts to database...")
        save_forecasts(forecasts, db_path)
        
        # Step 4: Optimize budget
        logger.info("Step 4: Optimizing budget allocation...")
        optimization_result = optimize_budget(
            df, forecasts, 
            total_budget=total_budget,
            diminishing_factor=0.9
        )
        
        # Step 5: Save optimization results
        logger.info("Step 5: Saving optimization results...")
        save_optimization(optimization_result, db_path, total_budget)
        
        logger.info("=" * 60)
        logger.info("Batch Inference Pipeline Completed Successfully")
        logger.info("=" * 60)
        
        return {
            'status': 'success',
            'forecasts_generated': len(forecasts),
            'optimization_revenue': optimization_result['expected_revenue'],
            'optimization_roas': optimization_result['expected_roas']
        }
        
    except Exception as e:
        logger.error(f"Batch inference failed: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e)
        }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run batch inference for budget optimization')
    parser.add_argument('--db-path', type=str, default='data/campaigns.db',
                       help='Path to database file')
    parser.add_argument('--model-type', type=str, default='prophet',
                       choices=['prophet', 'ets', 'lightgbm'],
                       help='Forecast model type')
    parser.add_argument('--forecast-periods', type=int, default=7,
                       help='Number of days to forecast')
    parser.add_argument('--total-budget', type=float, default=1000.0,
                       help='Total daily budget')
    parser.add_argument('--historical-days', type=int, default=90,
                       help='Days of historical data to use')
    
    args = parser.parse_args()
    
    # Ensure logs directory exists
    (project_root / 'logs').mkdir(exist_ok=True)
    
    result = run_batch_inference(
        db_path=args.db_path,
        model_type=args.model_type,
        forecast_periods=args.forecast_periods,
        total_budget=args.total_budget,
        historical_days=args.historical_days
    )
    
    if result['status'] == 'error':
        sys.exit(1)

