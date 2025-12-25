"""
Database Module for Campaign Data Storage
Handles SQLite database operations for campaigns, forecasts, and optimizations
"""

import sqlite3
import pandas as pd
from typing import Optional, List, Dict
from datetime import datetime
import os


class CampaignDatabase:
    """
    Manages SQLite database for campaign data, forecasts, and optimizations
    """
    
    def __init__(self, db_path: str = "data/campaigns.db"):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        # Create data directory if it doesn't exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = None
    
    def _get_connection(self):
        """Get database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        return self.conn
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def initialize_database(self):
        """
        Create database tables if they don't exist
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Campaigns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                channel TEXT NOT NULL,
                spend REAL NOT NULL,
                impressions INTEGER NOT NULL,
                clicks INTEGER NOT NULL,
                conversions REAL NOT NULL,
                revenue REAL NOT NULL,
                roas REAL NOT NULL,
                ctr REAL NOT NULL,
                cvr REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, channel)
            )
        """)
        
        # Forecasts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                channel TEXT NOT NULL,
                forecast_date DATE NOT NULL,
                metric_type TEXT NOT NULL,
                predicted_value REAL NOT NULL,
                lower_bound REAL,
                upper_bound REAL,
                model_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Optimizations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS optimizations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                channel TEXT NOT NULL,
                recommended_spend REAL NOT NULL,
                expected_revenue REAL,
                expected_roas REAL,
                total_budget REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaigns_date_channel 
            ON campaigns(date, channel)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_forecasts_date_channel 
            ON forecasts(date, channel, forecast_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_optimizations_date 
            ON optimizations(date)
        """)
        
        conn.commit()
        print("✅ Database tables initialized")
    
    def insert_campaign_data(self, df: pd.DataFrame, replace: bool = False):
        """
        Insert campaign data into database
        
        Args:
            df: DataFrame with campaign data
            replace: If True, replace existing records (ON CONFLICT)
        """
        conn = self._get_connection()
        
        # Ensure date column is datetime
        if 'date' in df.columns:
            df = df.copy()
            df['date'] = pd.to_datetime(df['date']).dt.date
        
        # Required columns
        required_cols = ['date', 'channel', 'spend', 'impressions', 'clicks', 
                        'conversions', 'revenue', 'roas', 'ctr', 'cvr']
        
        missing_cols = set(required_cols) - set(df.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        # Prepare data
        df_subset = df[required_cols].copy()
        
        if replace:
            # Use INSERT OR REPLACE
            df_subset.to_sql('campaigns', conn, if_exists='append', 
                           index=False, method='multi')
            # Remove duplicates (keep latest)
            conn.execute("""
                DELETE FROM campaigns
                WHERE id NOT IN (
                    SELECT MAX(id)
                    FROM campaigns
                    GROUP BY date, channel
                )
            """)
        else:
            # Use INSERT OR IGNORE to skip duplicates
            df_subset.to_sql('campaigns', conn, if_exists='append', 
                           index=False, method='multi')
        
        conn.commit()
        print(f"✅ Inserted {len(df_subset)} campaign records")
    
    def get_campaign_data(
        self,
        start_date: str,
        end_date: str,
        channel: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Query campaign data from database
        
        Args:
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            channel: Optional channel filter
        
        Returns:
            DataFrame with campaign data
        """
        conn = self._get_connection()
        
        query = """
            SELECT date, channel, spend, impressions, clicks, conversions,
                   revenue, roas, ctr, cvr
            FROM campaigns
            WHERE date >= ? AND date <= ?
        """
        params = [start_date, end_date]
        
        if channel:
            query += " AND channel = ?"
            params.append(channel)
        
        query += " ORDER BY date, channel"
        
        df = pd.read_sql_query(query, conn, params=params)
        
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
        
        return df
    
    def insert_forecast(
        self,
        date: str,
        channel: str,
        forecast_date: str,
        metric_type: str,
        predicted_value: float,
        lower_bound: Optional[float] = None,
        upper_bound: Optional[float] = None,
        model_name: str = "prophet"
    ):
        """
        Insert forecast prediction
        
        Args:
            date: Date when forecast was made
            channel: Channel name
            forecast_date: Date being forecasted
            metric_type: Type of metric ('conversions', 'revenue', etc.)
            predicted_value: Predicted value
            lower_bound: Lower confidence bound
            upper_bound: Upper confidence bound
            model_name: Name of model used
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO forecasts 
            (date, channel, forecast_date, metric_type, predicted_value,
             lower_bound, upper_bound, model_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (date, channel, forecast_date, metric_type, predicted_value,
              lower_bound, upper_bound, model_name))
        
        conn.commit()
    
    def get_latest_forecasts(
        self,
        forecast_date: str,
        channel: Optional[str] = None,
        metric_type: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get latest forecasts for a given date
        
        Args:
            forecast_date: Date being forecasted
            channel: Optional channel filter
            metric_type: Optional metric type filter
        
        Returns:
            DataFrame with forecasts
        """
        conn = self._get_connection()
        
        query = """
            SELECT f.*
            FROM forecasts f
            INNER JOIN (
                SELECT channel, forecast_date, metric_type, MAX(created_at) as max_created
                FROM forecasts
                WHERE forecast_date = ?
                GROUP BY channel, forecast_date, metric_type
            ) latest
            ON f.channel = latest.channel
            AND f.forecast_date = latest.forecast_date
            AND f.metric_type = latest.metric_type
            AND f.created_at = latest.max_created
            WHERE f.forecast_date = ?
        """
        params = [forecast_date, forecast_date]
        
        if channel:
            query += " AND f.channel = ?"
            params.append(channel)
        
        if metric_type:
            query += " AND f.metric_type = ?"
            params.append(metric_type)
        
        query += " ORDER BY f.channel, f.metric_type"
        
        df = pd.read_sql_query(query, conn, params=params)
        return df
    
    def insert_optimization(
        self,
        date: str,
        channel: str,
        recommended_spend: float,
        expected_revenue: Optional[float] = None,
        expected_roas: Optional[float] = None,
        total_budget: Optional[float] = None
    ):
        """
        Insert budget optimization recommendation
        
        Args:
            date: Date for optimization
            channel: Channel name
            recommended_spend: Recommended spend amount
            expected_revenue: Expected revenue from this spend
            expected_roas: Expected ROAS
            total_budget: Total budget allocated
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO optimizations 
            (date, channel, recommended_spend, expected_revenue,
             expected_roas, total_budget)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (date, channel, recommended_spend, expected_revenue,
              expected_roas, total_budget))
        
        conn.commit()
    
    def get_latest_optimization(self, date: str) -> pd.DataFrame:
        """
        Get latest optimization for a given date
        
        Args:
            date: Date for optimization
        
        Returns:
            DataFrame with optimization recommendations
        """
        conn = self._get_connection()
        
        query = """
            SELECT *
            FROM optimizations
            WHERE date = ?
            AND created_at = (
                SELECT MAX(created_at)
                FROM optimizations
                WHERE date = ?
            )
            ORDER BY channel
        """
        
        df = pd.read_sql_query(query, conn, params=[date, date])
        return df
    
    def get_summary_stats(
        self,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """
        Get summary statistics by channel
        
        Args:
            start_date: Start date
            end_date: End date
        
        Returns:
            DataFrame with summary statistics
        """
        conn = self._get_connection()
        
        query = """
            SELECT 
                channel,
                COUNT(*) as days,
                SUM(spend) as total_spend,
                AVG(spend) as avg_spend,
                SUM(revenue) as total_revenue,
                AVG(revenue) as avg_revenue,
                AVG(roas) as avg_roas,
                SUM(conversions) as total_conversions,
                AVG(conversions) as avg_conversions,
                AVG(ctr) as avg_ctr,
                AVG(cvr) as avg_cvr
            FROM campaigns
            WHERE date >= ? AND date <= ?
            GROUP BY channel
            ORDER BY total_revenue DESC
        """
        
        df = pd.read_sql_query(query, conn, params=[start_date, end_date])
        return df


if __name__ == "__main__":
    # Example usage
    db = CampaignDatabase("data/campaigns.db")
    db.initialize_database()
    
    # Get summary stats (will be empty if no data)
    stats = db.get_summary_stats("2024-01-01", "2024-01-31")
    print("\nSummary Statistics:")
    print(stats)
    
    db.close()

