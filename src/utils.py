"""
Utility functions shared across the ad campaign optimizer system.
"""

import logging
import os
import yaml
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def load_config(config_path: str = "config.yaml") -> dict:
    """Load YAML configuration file."""
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def setup_logging(
    name: str = "ad_optimizer",
    level: int = logging.INFO,
    log_file: Optional[str] = None,
) -> logging.Logger:
    """
    Configure and return a named logger.

    Args:
        name: Logger name.
        level: Log level (e.g. logging.INFO).
        log_file: Optional path to write logs to disk.

    Returns:
        Configured Logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        fmt = logging.Formatter(
            "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        console = logging.StreamHandler()
        console.setFormatter(fmt)
        logger.addHandler(console)

        if log_file:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(fmt)
            logger.addHandler(file_handler)

    return logger


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

def calculate_mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """
    Mean Absolute Percentage Error.

    Args:
        actual: Array of actual values.
        predicted: Array of predicted values.

    Returns:
        MAPE as a percentage.
    """
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    mask = actual != 0
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def calculate_smape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """
    Symmetric Mean Absolute Percentage Error.

    Args:
        actual: Array of actual values.
        predicted: Array of predicted values.

    Returns:
        SMAPE as a percentage.
    """
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    denominator = (np.abs(actual) + np.abs(predicted)) / 2
    denominator = np.where(denominator == 0, 1e-8, denominator)
    return float(np.mean(np.abs(actual - predicted) / denominator) * 100)


def calculate_wape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """
    Weighted Absolute Percentage Error.

    Args:
        actual: Array of actual values.
        predicted: Array of predicted values.

    Returns:
        WAPE as a percentage.
    """
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    total = np.sum(np.abs(actual))
    if total == 0:
        return 0.0
    return float(np.sum(np.abs(actual - predicted)) / total * 100)


def calculate_rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Root Mean Squared Error."""
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


# ---------------------------------------------------------------------------
# Data validation
# ---------------------------------------------------------------------------

REQUIRED_CAMPAIGN_COLUMNS = [
    "date", "channel", "spend", "impressions",
    "clicks", "conversions", "revenue", "roas", "ctr", "cvr",
]


def validate_campaign_data(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Check that a DataFrame contains all required campaign columns.

    Args:
        df: Campaign DataFrame.

    Returns:
        Tuple of (is_valid, list_of_missing_columns).
    """
    missing = [col for col in REQUIRED_CAMPAIGN_COLUMNS if col not in df.columns]
    return len(missing) == 0, missing


def validate_date_range(start_date: str, end_date: str) -> bool:
    """
    Verify that start_date is not after end_date.

    Args:
        start_date: Start date string in 'YYYY-MM-DD' format.
        end_date: End date string in 'YYYY-MM-DD' format.

    Returns:
        True if the range is valid.
    """
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    return start <= end


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def format_currency(value: float, symbol: str = "$") -> str:
    """Format a float as a currency string, e.g. '$1,234.56'."""
    return f"{symbol}{value:,.2f}"


def format_percent(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string, e.g. '12.3%'."""
    return f"{value:.{decimals}f}%"


def format_roas(value: float) -> str:
    """Format a ROAS value, e.g. '2.45x'."""
    return f"{value:.2f}x"


# ---------------------------------------------------------------------------
# Date utilities
# ---------------------------------------------------------------------------

def date_range(start_date: str, end_date: str) -> pd.DatetimeIndex:
    """Return a daily DatetimeIndex between start_date and end_date."""
    return pd.date_range(start=start_date, end=end_date, freq="D")


def days_between(start_date: str, end_date: str) -> int:
    """Return the number of days between two date strings."""
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    return (end - start).days


def today_str() -> str:
    """Return today's date as 'YYYY-MM-DD'."""
    return date.today().strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Budget / allocation helpers
# ---------------------------------------------------------------------------

def normalize_allocation(allocation: Dict[str, float]) -> Dict[str, float]:
    """
    Normalize a spend allocation so values sum to 1.0.

    Args:
        allocation: Dict mapping channel -> spend.

    Returns:
        Dict mapping channel -> fractional share.
    """
    total = sum(allocation.values())
    if total == 0:
        return {ch: 0.0 for ch in allocation}
    return {ch: v / total for ch, v in allocation.items()}


def scale_allocation(allocation: Dict[str, float], total_budget: float) -> Dict[str, float]:
    """
    Scale a fractional allocation to a concrete budget.

    Args:
        allocation: Dict mapping channel -> fraction (should sum to 1.0).
        total_budget: Total budget to distribute.

    Returns:
        Dict mapping channel -> spend.
    """
    fractions = normalize_allocation(allocation)
    return {ch: frac * total_budget for ch, frac in fractions.items()}


def channel_colors() -> Dict[str, str]:
    """Return consistent hex colors for each ad channel."""
    return {
        "youtube": "#FF0000",
        "meta": "#1877F2",
        "display": "#34A853",
    }


# ---------------------------------------------------------------------------
# Summary / reporting
# ---------------------------------------------------------------------------

def summarize_metrics(metrics: Dict) -> str:
    """
    Render a metrics dictionary as a human-readable summary string.

    Args:
        metrics: Dict of {channel: {mae, rmse, mape, ...}} as returned
                 by forecaster.evaluate().

    Returns:
        Formatted multi-line string.
    """
    lines = []
    for channel, m in metrics.items():
        if channel == "overall":
            continue
        line = (
            f"  {channel:10s}  MAE={m.get('mae', 0):.2f}  "
            f"RMSE={m.get('rmse', 0):.2f}  "
            f"MAPE={m.get('mape', 0):.1f}%"
        )
        lines.append(line)

    if "overall" in metrics:
        m = metrics["overall"]
        lines.append(
            f"\n  {'overall':10s}  MAE={m.get('mae', 0):.2f}  "
            f"RMSE={m.get('rmse', 0):.2f}  "
            f"MAPE={m.get('mape', 0):.1f}%"
        )

    return "\n".join(lines)
