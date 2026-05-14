"""
Tests for the forecasting module.
Covers metric helpers, ETSForecaster, LightGBMForecaster, and UnifiedForecaster.
Prophet is skipped in the standard suite because it requires a heavy install and
long fit times; enable it locally by removing the skip marker.
"""

import pytest
import numpy as np
import pandas as pd
from datetime import date, timedelta

from src.forecasting import (
    calculate_smape,
    calculate_wape,
    ETSForecaster,
    LightGBMForecaster,
    UnifiedForecaster,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_campaign_df(n_days: int = 60, channels=("youtube", "meta", "display")) -> pd.DataFrame:
    """Create a minimal campaign DataFrame suitable for forecasting tests."""
    rng = np.random.default_rng(0)
    records = []
    start = pd.Timestamp("2024-01-01")
    for ch in channels:
        for i in range(n_days):
            dt = start + timedelta(days=i)
            base = 50 + 20 * np.sin(2 * np.pi * i / 7)  # weekly seasonality
            records.append(
                {
                    "date": dt,
                    "channel": ch,
                    "conversions": max(1.0, base + rng.normal(0, 5)),
                    "spend": 200 + rng.uniform(-20, 20),
                    "revenue": 500 + rng.uniform(-50, 50),
                    "roas": 2.5 + rng.uniform(-0.3, 0.3),
                }
            )
    return pd.DataFrame(records)


@pytest.fixture()
def campaign_df():
    return _make_campaign_df()


@pytest.fixture()
def single_channel_df():
    return _make_campaign_df(channels=("youtube",))


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

class TestMetricHelpers:
    def test_smape_perfect_forecast(self):
        actual = np.array([10.0, 20.0, 30.0])
        assert calculate_smape(actual, actual) == pytest.approx(0.0, abs=1e-6)

    def test_smape_positive(self):
        actual = np.array([100.0, 200.0])
        predicted = np.array([90.0, 210.0])
        result = calculate_smape(actual, predicted)
        assert result > 0

    def test_smape_symmetry(self):
        actual = np.array([100.0])
        predicted = np.array([120.0])
        s1 = calculate_smape(actual, predicted)
        s2 = calculate_smape(predicted, actual)
        assert s1 == pytest.approx(s2, rel=1e-5)

    def test_wape_perfect_forecast(self):
        actual = np.array([10.0, 20.0, 30.0])
        assert calculate_wape(actual, actual) == pytest.approx(0.0, abs=1e-6)

    def test_wape_all_zeros(self):
        actual = np.zeros(5)
        predicted = np.ones(5)
        assert calculate_wape(actual, predicted) == 0.0

    def test_wape_positive(self):
        actual = np.array([100.0, 200.0, 300.0])
        predicted = np.array([110.0, 190.0, 310.0])
        assert calculate_wape(actual, predicted) > 0


# ---------------------------------------------------------------------------
# ETSForecaster
# ---------------------------------------------------------------------------

class TestETSForecaster:
    def test_fit_does_not_raise(self, campaign_df):
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        assert forecaster.is_fitted

    def test_predict_returns_dataframe(self, campaign_df):
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7)
        assert isinstance(result, pd.DataFrame)

    def test_predict_correct_row_count(self, campaign_df):
        channels = campaign_df["channel"].unique()
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7)
        assert len(result) == 7 * len(channels)

    def test_predict_required_columns(self, campaign_df):
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7)
        for col in ("date", "channel", "predicted_value", "lower_bound", "upper_bound"):
            assert col in result.columns, f"Missing column: {col}"

    def test_predict_non_negative_lower_bound(self, campaign_df):
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7)
        assert (result["lower_bound"] >= 0).all()

    def test_predict_raises_before_fit(self):
        forecaster = ETSForecaster()
        with pytest.raises(ValueError):
            forecaster.predict(periods=7)

    def test_predict_single_channel(self, single_channel_df):
        forecaster = ETSForecaster()
        forecaster.fit(single_channel_df, target_col="conversions")
        result = forecaster.predict(periods=3)
        assert len(result) == 3
        assert (result["channel"] == "youtube").all()

    def test_predict_with_start_date(self, campaign_df):
        forecaster = ETSForecaster()
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=5, start_date="2024-05-01")
        assert pd.to_datetime(result["date"].min()) == pd.Timestamp("2024-05-01")


# ---------------------------------------------------------------------------
# LightGBMForecaster
# ---------------------------------------------------------------------------

class TestLightGBMForecaster:
    def test_fit_does_not_raise(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        assert forecaster.is_fitted

    def test_predict_returns_dataframe(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7, historical_data=campaign_df)
        assert isinstance(result, pd.DataFrame)

    def test_predict_correct_row_count(self, campaign_df):
        channels = campaign_df["channel"].unique()
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7, historical_data=campaign_df)
        assert len(result) == 7 * len(channels)

    def test_predict_required_columns(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7, historical_data=campaign_df)
        for col in ("date", "channel", "predicted_value", "lower_bound", "upper_bound"):
            assert col in result.columns

    def test_predict_non_negative_values(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        result = forecaster.predict(periods=7, historical_data=campaign_df)
        assert (result["predicted_value"] >= 0).all()

    def test_predict_raises_without_historical_data(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        forecaster.fit(campaign_df, target_col="conversions")
        with pytest.raises(ValueError):
            forecaster.predict(periods=7)

    def test_predict_raises_before_fit(self, campaign_df):
        forecaster = LightGBMForecaster(n_lags=7)
        with pytest.raises(ValueError):
            forecaster.predict(periods=7, historical_data=campaign_df)


# ---------------------------------------------------------------------------
# UnifiedForecaster
# ---------------------------------------------------------------------------

class TestUnifiedForecaster:
    def test_ets_wrapper(self, campaign_df):
        uf = UnifiedForecaster(model_type="ets")
        uf.fit(campaign_df, target_col="conversions")
        result = uf.predict(periods=5)
        assert not result.empty

    def test_lightgbm_wrapper(self, campaign_df):
        uf = UnifiedForecaster(model_type="lightgbm", n_lags=7)
        uf.fit(campaign_df, target_col="conversions")
        result = uf.predict(periods=5, historical_data=campaign_df)
        assert not result.empty

    def test_unknown_model_raises(self):
        with pytest.raises(ValueError):
            UnifiedForecaster(model_type="unknown_model")

    def test_lightgbm_requires_historical_data(self, campaign_df):
        uf = UnifiedForecaster(model_type="lightgbm", n_lags=7)
        uf.fit(campaign_df, target_col="conversions")
        with pytest.raises(ValueError):
            uf.predict(periods=5)

    @pytest.mark.skip(reason="Prophet requires a separate install and long fit time")
    def test_prophet_wrapper(self, campaign_df):
        uf = UnifiedForecaster(model_type="prophet")
        uf.fit(campaign_df, target_col="conversions")
        result = uf.predict(periods=7)
        assert not result.empty


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
