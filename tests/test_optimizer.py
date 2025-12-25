"""
Tests for Budget Optimizer
"""

import pytest
import numpy as np
from src.optimizer import BudgetOptimizer


class TestBudgetOptimizer:
    """Test cases for BudgetOptimizer"""
    
    def test_diminishing_returns(self):
        """Test diminishing returns model"""
        optimizer = BudgetOptimizer(method='scipy')
        
        # Test that ROAS decreases with spend
        base_roas = 2.5
        max_spend = 500
        
        roas_low = optimizer._model_diminishing_returns(50, base_roas, max_spend, 0.9)
        roas_high = optimizer._model_diminishing_returns(450, base_roas, max_spend, 0.9)
        
        assert roas_low > roas_high, "ROAS should decrease with higher spend"
        assert roas_low <= base_roas, "ROAS should not exceed base ROAS"
    
    def test_revenue_function(self):
        """Test revenue function"""
        optimizer = BudgetOptimizer(method='scipy')
        
        base_roas = 2.0
        max_spend = 500
        spend = 200
        
        revenue = optimizer._revenue_function(spend, base_roas, max_spend, 0.9)
        
        # Revenue should be positive
        assert revenue > 0
        # Revenue should be less than spend * base_roas (due to diminishing returns)
        assert revenue < spend * base_roas
    
    def test_scipy_optimization(self):
        """Test SciPy optimization"""
        optimizer = BudgetOptimizer(method='scipy')
        
        channels = ['channel1', 'channel2']
        forecasted_roas = {'channel1': 2.5, 'channel2': 2.0}
        total_budget = 1000.0
        min_spend = {'channel1': 100.0, 'channel2': 100.0}
        max_spend_per_channel = {'channel1': 600.0, 'channel2': 600.0}
        
        result = optimizer.optimize(
            channels=channels,
            forecasted_roas=forecasted_roas,
            total_budget=total_budget,
            min_spend=min_spend,
            max_spend_per_channel=max_spend_per_channel,
            diminishing_factor=0.9
        )
        
        # Check that result has required keys
        assert 'allocation' in result
        assert 'expected_revenue' in result
        assert 'expected_roas' in result
        assert 'status' in result
        
        # Check that allocation sums to total budget (within tolerance)
        total_allocated = sum(result['allocation'].values())
        assert abs(total_allocated - total_budget) < 1.0, "Allocation should sum to total budget"
        
        # Check that min constraints are met
        for channel in channels:
            assert result['allocation'][channel] >= min_spend[channel] - 0.01
            assert result['allocation'][channel] <= max_spend_per_channel[channel] + 0.01
    
    def test_optimize_from_forecasts(self):
        """Test optimization from forecasts DataFrame"""
        import pandas as pd
        
        optimizer = BudgetOptimizer(method='scipy')
        
        # Create sample forecasts
        forecasts_df = pd.DataFrame({
            'channel': ['channel1', 'channel2', 'channel1', 'channel2'],
            'predicted_value': [100, 80, 110, 85],
            'date': pd.date_range('2024-04-01', periods=4)
        })
        
        # Create sample historical data
        historical_df = pd.DataFrame({
            'channel': ['channel1', 'channel2'],
            'roas': [2.5, 2.0],
            'spend': [300, 200]
        })
        
        result = optimizer.optimize_from_forecasts(
            forecasts_df=forecasts_df,
            total_budget=1000.0,
            min_spend={'channel1': 100, 'channel2': 100},
            max_spend_per_channel={'channel1': 600, 'channel2': 600},
            diminishing_factor=0.9,
            historical_data=historical_df
        )
        
        assert 'allocation' in result
        assert len(result['allocation']) == 2
    
    def test_compare_with_current(self):
        """Test comparison with current allocation"""
        optimizer = BudgetOptimizer(method='scipy')
        
        optimized_allocation = {'channel1': 600, 'channel2': 400}
        current_allocation = {'channel1': 500, 'channel2': 500}
        forecasted_roas = {'channel1': 2.5, 'channel2': 2.0}
        
        comparison = optimizer.compare_with_current(
            optimized_allocation=optimized_allocation,
            current_allocation=current_allocation,
            forecasted_roas=forecasted_roas,
            max_spend={'channel1': 600, 'channel2': 600},
            diminishing_factor=0.9
        )
        
        assert 'optimized_revenue' in comparison
        assert 'current_revenue' in comparison
        assert 'improvement' in comparison
        assert 'improvement_pct' in comparison


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

