"""
Data Simulator for Multi-Channel Ad Campaigns
Simulates realistic ad campaign data for YouTube, Meta, and Display channels
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import yaml


class CampaignDataSimulator:
    """
    Simulates multi-channel ad campaign data with realistic patterns:
    - Seasonal trends
    - Day-of-week effects
    - Diminishing returns
    - Channel-specific characteristics
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize simulator with configuration"""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.channels = list(self.config['channels'].keys())
        np.random.seed(42)  # For reproducibility
    
    def generate_campaign_data(
        self,
        start_date: str,
        end_date: str,
        channels: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Generate synthetic campaign data
        
        Args:
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            channels: List of channels to simulate (default: all from config)
        
        Returns:
            DataFrame with columns: date, channel, spend, impressions, clicks, conversions, revenue
        """
        if channels is None:
            channels = self.channels
        
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        dates = pd.date_range(start, end, freq='D')
        
        records = []
        
        for date in dates:
            day_of_week = date.dayofweek  # 0=Monday, 6=Sunday
            week_of_year = date.isocalendar()[1]
            
            for channel in channels:
                channel_config = self.config['channels'][channel]
                
                # Base spend with some randomness
                base_spend = np.random.uniform(
                    channel_config['min_daily_spend'],
                    channel_config['max_daily_spend']
                )
                
                # Day-of-week effect (weekends typically lower)
                if day_of_week >= 5:  # Weekend
                    spend = base_spend * 0.85
                else:
                    spend = base_spend * 1.05
                
                # Seasonal trend (slight upward trend over time)
                days_from_start = (date - start).days
                trend_factor = 1 + (days_from_start / 365) * 0.1
                spend *= trend_factor
                
                # Diminishing returns: higher spend = lower efficiency
                # Stronger diminishing returns effect using exponential decay
                # As spend increases, efficiency decreases more rapidly
                diminishing_factor = channel_config.get('diminishing_returns_factor', 0.95)
                spend_normalized = spend / channel_config['max_daily_spend']  # Normalize to 0-1
                
                # Efficiency decreases exponentially with spend
                # At low spend: efficiency ~ 1.0, at max spend: efficiency ~ diminishing_factor
                efficiency = 1.0 - (1.0 - diminishing_factor) * (spend_normalized ** 0.7)
                efficiency = max(diminishing_factor, min(1.0, efficiency))
                
                # Base metrics
                base_ctr = 0.02 + np.random.normal(0, 0.005)
                base_cvr = 0.03 + np.random.normal(0, 0.01)
                
                # Channel-specific adjustments
                if channel == 'youtube':
                    ctr_multiplier = 1.2
                    cvr_multiplier = 1.1
                elif channel == 'meta':
                    ctr_multiplier = 1.5
                    cvr_multiplier = 1.3
                else:  # display
                    ctr_multiplier = 0.8
                    cvr_multiplier = 0.9
                
                # Calculate metrics with diminishing returns
                ctr = base_ctr * ctr_multiplier * efficiency
                ctr = max(0.001, min(0.1, ctr))  # Clamp between 0.1% and 10%
                
                # Impressions (inverse relationship with spend efficiency)
                cpc = 0.5 + np.random.normal(0, 0.1)  # Cost per click
                clicks = spend / cpc
                impressions = clicks / ctr
                
                # Conversions
                cvr = base_cvr * cvr_multiplier * efficiency
                cvr = max(0.001, min(0.15, cvr))  # Clamp between 0.1% and 15%
                conversions = clicks * cvr
                
                # Revenue with diminishing returns applied directly to ROAS
                base_roas = channel_config['base_roas']
                volatility = channel_config['volatility']
                # Apply diminishing returns to ROAS - higher spend = lower ROAS
                # Efficiency already accounts for diminishing returns
                roas = base_roas * efficiency * (1 + np.random.normal(0, volatility))
                revenue = spend * roas
                
                records.append({
                    'date': date,
                    'channel': channel,
                    'spend': round(spend, 2),
                    'impressions': int(impressions),
                    'clicks': int(clicks),
                    'conversions': round(conversions, 2),
                    'revenue': round(revenue, 2),
                    'roas': round(roas, 2),
                    'ctr': round(ctr, 4),
                    'cvr': round(cvr, 4)
                })
        
        df = pd.DataFrame(records)
        return df.sort_values(['date', 'channel']).reset_index(drop=True)
    
    def add_noise(self, df: pd.DataFrame, noise_level: float = 0.1) -> pd.DataFrame:
        """
        Add realistic noise to the data
        
        Args:
            df: Campaign dataframe
            noise_level: Standard deviation of noise (as fraction of value)
        
        Returns:
            DataFrame with added noise
        """
        df_noisy = df.copy()
        
        numeric_cols = ['spend', 'impressions', 'clicks', 'conversions', 'revenue']
        for col in numeric_cols:
            if col in df_noisy.columns:
                noise = np.random.normal(1, noise_level, len(df_noisy))
                df_noisy[col] = df_noisy[col] * noise
                if col in ['impressions', 'clicks']:
                    df_noisy[col] = df_noisy[col].astype(int)
                else:
                    df_noisy[col] = df_noisy[col].round(2)
        
        # Recalculate derived metrics
        df_noisy['roas'] = (df_noisy['revenue'] / df_noisy['spend']).round(2)
        df_noisy['ctr'] = (df_noisy['clicks'] / df_noisy['impressions']).round(4)
        df_noisy['cvr'] = (df_noisy['conversions'] / df_noisy['clicks']).round(4)
        
        return df_noisy


if __name__ == "__main__":
    # Example usage
    simulator = CampaignDataSimulator()
    
    # Generate 90 days of data
    data = simulator.generate_campaign_data(
        start_date="2024-01-01",
        end_date="2024-03-31"
    )
    
    print(f"Generated {len(data)} records")
    print("\nSample data:")
    print(data.head(10))
    print("\nSummary by channel:")
    print(data.groupby('channel').agg({
        'spend': 'sum',
        'revenue': 'sum',
        'conversions': 'sum'
    }))

