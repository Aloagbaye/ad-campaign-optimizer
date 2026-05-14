"""
Tests for the CampaignDataSimulator class.
"""

import pytest
import numpy as np
import pandas as pd

from src.data_simulator import CampaignDataSimulator


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def simulator():
    return CampaignDataSimulator(config_path="config.yaml")


@pytest.fixture(scope="module")
def base_df(simulator):
    return simulator.generate_campaign_data(
        start_date="2024-01-01",
        end_date="2024-03-31",
    )


# ---------------------------------------------------------------------------
# Output shape and structure
# ---------------------------------------------------------------------------

class TestGenerateCampaignData:
    def test_returns_dataframe(self, base_df):
        assert isinstance(base_df, pd.DataFrame)

    def test_not_empty(self, base_df):
        assert len(base_df) > 0

    def test_required_columns(self, base_df):
        expected_cols = [
            "date", "channel", "spend", "impressions",
            "clicks", "conversions", "revenue", "roas", "ctr", "cvr",
        ]
        for col in expected_cols:
            assert col in base_df.columns, f"Missing column: {col}"

    def test_all_three_channels_present(self, base_df):
        channels = set(base_df["channel"].unique())
        assert channels == {"youtube", "meta", "display"}

    def test_row_count(self, base_df):
        # Jan 1 – Mar 31 2024 (leap year): 31 + 29 + 31 = 91 days × 3 channels = 273 rows
        assert len(base_df) == 91 * 3

    def test_date_range(self, base_df):
        assert base_df["date"].min() == pd.Timestamp("2024-01-01")
        assert base_df["date"].max() == pd.Timestamp("2024-03-31")

    def test_date_column_is_datetime(self, base_df):
        assert pd.api.types.is_datetime64_any_dtype(base_df["date"])

    def test_sorted_by_date_and_channel(self, base_df):
        expected = base_df.sort_values(["date", "channel"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(base_df.reset_index(drop=True), expected)


# ---------------------------------------------------------------------------
# Metric validity
# ---------------------------------------------------------------------------

class TestMetricValidity:
    def test_spend_positive(self, base_df):
        assert (base_df["spend"] > 0).all()

    def test_impressions_positive(self, base_df):
        assert (base_df["impressions"] > 0).all()

    def test_clicks_positive(self, base_df):
        assert (base_df["clicks"] > 0).all()

    def test_conversions_non_negative(self, base_df):
        assert (base_df["conversions"] >= 0).all()

    def test_revenue_positive(self, base_df):
        assert (base_df["revenue"] > 0).all()

    def test_roas_positive(self, base_df):
        assert (base_df["roas"] > 0).all()

    def test_ctr_in_valid_range(self, base_df):
        assert (base_df["ctr"] > 0).all()
        assert (base_df["ctr"] <= 1.0).all()

    def test_cvr_in_valid_range(self, base_df):
        assert (base_df["cvr"] > 0).all()
        assert (base_df["cvr"] <= 1.0).all()

    def test_clicks_less_than_or_equal_impressions(self, base_df):
        assert (base_df["clicks"] <= base_df["impressions"]).all()


# ---------------------------------------------------------------------------
# Custom channel selection
# ---------------------------------------------------------------------------

class TestChannelSelection:
    def test_single_channel(self, simulator):
        df = simulator.generate_campaign_data(
            start_date="2024-01-01",
            end_date="2024-01-31",
            channels=["youtube"],
        )
        assert set(df["channel"].unique()) == {"youtube"}

    def test_two_channels(self, simulator):
        df = simulator.generate_campaign_data(
            start_date="2024-01-01",
            end_date="2024-01-07",
            channels=["youtube", "meta"],
        )
        assert set(df["channel"].unique()) == {"youtube", "meta"}
        assert len(df) == 7 * 2

    def test_single_day(self, simulator):
        df = simulator.generate_campaign_data(
            start_date="2024-06-15",
            end_date="2024-06-15",
        )
        assert len(df) == 3  # one row per channel
        assert df["date"].nunique() == 1


# ---------------------------------------------------------------------------
# Diminishing returns
# ---------------------------------------------------------------------------

class TestDiminishingReturns:
    def test_higher_spend_lower_roas_on_average(self, simulator):
        """
        When we restrict spend to a low range vs. a high range,
        the average ROAS of the high-spend scenario should be lower.
        """
        # Low spend: restrict max to 20 % of default max
        import yaml, copy
        with open("config.yaml", "r") as f:
            cfg = yaml.safe_load(f)

        # Just test monotonicity using the internal helper
        from src.optimizer import BudgetOptimizer
        opt = BudgetOptimizer(method="scipy")

        base_roas = 3.0
        max_spend = 1000.0

        roas_low = opt._model_diminishing_returns(100, base_roas, max_spend, 0.9)
        roas_high = opt._model_diminishing_returns(900, base_roas, max_spend, 0.9)

        assert roas_low > roas_high, "ROAS should decrease as spend approaches max"


# ---------------------------------------------------------------------------
# add_noise
# ---------------------------------------------------------------------------

class TestAddNoise:
    def test_shape_preserved(self, simulator, base_df):
        noisy = simulator.add_noise(base_df)
        assert noisy.shape == base_df.shape

    def test_columns_preserved(self, simulator, base_df):
        noisy = simulator.add_noise(base_df)
        assert set(noisy.columns) == set(base_df.columns)

    def test_values_change(self, simulator, base_df):
        noisy = simulator.add_noise(base_df, noise_level=0.2)
        # At least some numeric values should have changed
        changed = (noisy["spend"] != base_df["spend"]).sum()
        assert changed > 0

    def test_zero_noise_unchanged(self, simulator, base_df):
        noisy = simulator.add_noise(base_df, noise_level=0.0)
        pd.testing.assert_series_equal(
            noisy["spend"].reset_index(drop=True),
            base_df["spend"].reset_index(drop=True),
        )

    def test_does_not_modify_original(self, simulator, base_df):
        original_spend = base_df["spend"].copy()
        simulator.add_noise(base_df, noise_level=0.2)
        pd.testing.assert_series_equal(base_df["spend"], original_spend)


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------

class TestReproducibility:
    def test_same_seed_produces_same_data(self):
        # Each CampaignDataSimulator.__init__ calls np.random.seed(42), resetting the
        # global RNG.  Generate immediately after each init so both runs start from
        # the same seed state.
        sim1 = CampaignDataSimulator(config_path="config.yaml")
        df1 = sim1.generate_campaign_data("2024-01-01", "2024-01-10")

        sim2 = CampaignDataSimulator(config_path="config.yaml")
        df2 = sim2.generate_campaign_data("2024-01-01", "2024-01-10")

        pd.testing.assert_frame_equal(df1, df2)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
