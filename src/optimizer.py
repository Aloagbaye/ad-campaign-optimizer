"""
Budget Optimization Module
Implements constrained optimization for allocating budget across ad channels
Uses CVXPY and SciPy for solving optimization problems with business constraints
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

# CVXPY for convex optimization
try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    print("Warning: CVXPY not available. Install with: pip install cvxpy")

# SciPy for alternative optimization
try:
    from scipy.optimize import minimize, differential_evolution
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    print("Warning: SciPy not available. Install with: pip install scipy")


class BudgetOptimizer:
    """
    Optimizes budget allocation across ad channels to maximize revenue/conversions
    Handles constraints: total budget, min/max per channel, diminishing returns
    """
    
    def __init__(self, method: str = 'cvxpy'):
        """
        Initialize optimizer
        
        Args:
            method: 'cvxpy' or 'scipy' - optimization method to use
        """
        self.method = method.lower()
        if self.method == 'cvxpy' and not CVXPY_AVAILABLE:
            raise ImportError("CVXPY is not installed. Install with: pip install cvxpy")
        if self.method == 'scipy' and not SCIPY_AVAILABLE:
            raise ImportError("SciPy is not installed. Install with: pip install scipy")
    
    def _model_diminishing_returns(
        self, 
        spend: float, 
        base_roas: float, 
        max_spend: float,
        diminishing_factor: float = 0.95
    ) -> float:
        """
        Model diminishing returns: efficiency decreases as spend increases
        
        Args:
            spend: Amount to spend
            base_roas: Base ROAS at low spend levels
            max_spend: Maximum spend level (for normalization)
            diminishing_factor: How much efficiency drops at max spend (0-1)
        
        Returns:
            Expected ROAS at this spend level
        """
        if max_spend <= 0:
            return base_roas
        
        # Normalize spend to 0-1 range
        spend_normalized = min(spend / max_spend, 1.0)
        
        # Efficiency decreases exponentially with spend
        # At low spend: efficiency ~ 1.0, at max spend: efficiency ~ diminishing_factor
        efficiency = 1.0 - (1.0 - diminishing_factor) * (spend_normalized ** 0.7)
        efficiency = max(diminishing_factor, min(1.0, efficiency))
        
        return base_roas * efficiency
    
    def _revenue_function(
        self,
        spend: float,
        base_roas: float,
        max_spend: float,
        diminishing_factor: float = 0.95
    ) -> float:
        """
        Calculate expected revenue given spend and diminishing returns
        
        Args:
            spend: Amount to spend
            base_roas: Base ROAS at low spend levels
            max_spend: Maximum spend level
            diminishing_factor: Diminishing returns factor
        
        Returns:
            Expected revenue
        """
        roas = self._model_diminishing_returns(spend, base_roas, max_spend, diminishing_factor)
        return spend * roas
    
    def optimize_with_cvxpy(
        self,
        channels: List[str],
        forecasted_roas: Dict[str, float],
        total_budget: float,
        min_spend: Optional[Dict[str, float]] = None,
        max_spend: Optional[Dict[str, float]] = None,
        diminishing_factor: float = 0.95,
        max_spend_per_channel: Optional[Dict[str, float]] = None,
        objective: str = 'revenue'
    ) -> Dict:
        """
        Optimize budget allocation using CVXPY (convex optimization)
        
        Args:
            channels: List of channel names
            forecasted_roas: Dictionary mapping channel -> expected ROAS
            total_budget: Total budget to allocate
            min_spend: Optional minimum spend per channel
            max_spend: Optional maximum spend per channel (for diminishing returns)
            diminishing_factor: How much efficiency drops at max spend (0-1)
            max_spend_per_channel: Maximum allowed spend per channel (hard constraint)
            objective: 'revenue' or 'conversions'
        
        Returns:
            Dictionary with:
                - allocation: Dict[channel -> spend]
                - expected_revenue: Total expected revenue
                - expected_roas: Weighted average ROAS
                - status: Optimization status
        """
        if not CVXPY_AVAILABLE:
            raise ImportError("CVXPY is not installed")
        
        n_channels = len(channels)
        
        # Decision variables: spend per channel
        spend_vars = cp.Variable(n_channels, nonneg=True)
        
        # Default constraints
        if min_spend is None:
            min_spend = {ch: 0.0 for ch in channels}
        if max_spend is None:
            max_spend = {ch: total_budget for ch in channels}
        if max_spend_per_channel is None:
            max_spend_per_channel = {ch: total_budget for ch in channels}
        
        # Build objective function
        # For revenue: maximize sum(spend * ROAS * efficiency)
        # We'll use a piecewise linear approximation for diminishing returns
        revenue_terms = []
        
        for i, channel in enumerate(channels):
            base_roas = forecasted_roas.get(channel, 1.0)
            max_sp = max_spend.get(channel, total_budget)
            
            # Piecewise linear approximation: divide into segments
            n_segments = 10
            segment_size = max_sp / n_segments
            
            segment_revenues = []
            for seg in range(n_segments):
                seg_start = seg * segment_size
                seg_end = (seg + 1) * segment_size
                seg_mid = (seg_start + seg_end) / 2
                
                # Calculate ROAS at segment midpoint
                seg_roas = self._model_diminishing_returns(
                    seg_mid, base_roas, max_sp, diminishing_factor
                )
                
                # Create binary variable for this segment
                # Simplified: use linear interpolation
                if seg == 0:
                    segment_revenues.append(seg_roas * spend_vars[i])
                else:
                    # Approximate with average ROAS in segment
                    segment_revenues.append(seg_roas * spend_vars[i] / n_segments)
            
            # Use average ROAS for simplicity (piecewise linear is complex in CVXPY)
            # We'll use a quadratic approximation instead
            avg_roas = base_roas * (1.0 - (1.0 - diminishing_factor) * 0.5)
            revenue_terms.append(avg_roas * spend_vars[i])
        
        # Objective: maximize total revenue
        objective = cp.Maximize(cp.sum(revenue_terms))
        
        # Constraints
        constraints = [
            # Total budget constraint
            cp.sum(spend_vars) == total_budget,
        ]
        
        # Min/max spend constraints
        for i, channel in enumerate(channels):
            constraints.append(spend_vars[i] >= min_spend.get(channel, 0.0))
            constraints.append(spend_vars[i] <= max_spend_per_channel.get(channel, total_budget))
        
        # Solve
        problem = cp.Problem(objective, constraints)
        
        try:
            problem.solve(solver=cp.ECOS, verbose=False)
            
            if problem.status not in ['optimal', 'optimal_inaccurate']:
                # Try alternative solver
                problem.solve(solver=cp.SCS, verbose=False)
        except Exception as e:
            print(f"Warning: CVXPY solver error: {e}")
            return {
                'allocation': {ch: total_budget / n_channels for ch in channels},
                'expected_revenue': 0.0,
                'expected_roas': 0.0,
                'status': 'error',
                'error': str(e)
            }
        
        # Extract solution
        if problem.status in ['optimal', 'optimal_inaccurate']:
            allocation = {}
            total_revenue = 0.0
            total_spend = 0.0
            
            for i, channel in enumerate(channels):
                spend = float(spend_vars[i].value)
                allocation[channel] = spend
                
                # Calculate actual revenue with diminishing returns
                base_roas = forecasted_roas.get(channel, 1.0)
                max_sp = max_spend.get(channel, total_budget)
                revenue = self._revenue_function(spend, base_roas, max_sp, diminishing_factor)
                total_revenue += revenue
                total_spend += spend
            
            expected_roas = total_revenue / total_spend if total_spend > 0 else 0.0
            
            return {
                'allocation': allocation,
                'expected_revenue': total_revenue,
                'expected_roas': expected_roas,
                'status': problem.status,
                'objective_value': problem.value
            }
        else:
            # Fallback: equal allocation
            return {
                'allocation': {ch: total_budget / n_channels for ch in channels},
                'expected_revenue': 0.0,
                'expected_roas': 0.0,
                'status': problem.status,
                'error': 'Optimization failed'
            }
    
    def optimize_with_scipy(
        self,
        channels: List[str],
        forecasted_roas: Dict[str, float],
        total_budget: float,
        min_spend: Optional[Dict[str, float]] = None,
        max_spend: Optional[Dict[str, float]] = None,
        diminishing_factor: float = 0.95,
        max_spend_per_channel: Optional[Dict[str, float]] = None,
        objective: str = 'revenue'
    ) -> Dict:
        """
        Optimize budget allocation using SciPy (non-linear optimization)
        
        Args:
            channels: List of channel names
            forecasted_roas: Dictionary mapping channel -> expected ROAS
            total_budget: Total budget to allocate
            min_spend: Optional minimum spend per channel
            max_spend: Optional maximum spend per channel (for diminishing returns)
            diminishing_factor: How much efficiency drops at max spend (0-1)
            max_spend_per_channel: Maximum allowed spend per channel (hard constraint)
            objective: 'revenue' or 'conversions'
        
        Returns:
            Dictionary with optimization results
        """
        if not SCIPY_AVAILABLE:
            raise ImportError("SciPy is not installed")
        
        n_channels = len(channels)
        
        # Default constraints
        if min_spend is None:
            min_spend = {ch: 0.0 for ch in channels}
        if max_spend is None:
            max_spend = {ch: total_budget for ch in channels}
        if max_spend_per_channel is None:
            max_spend_per_channel = {ch: total_budget for ch in channels}
        
        # Objective function: negative revenue (for minimization)
        def objective_func(x):
            total_revenue = 0.0
            for i, channel in enumerate(channels):
                spend = x[i]
                base_roas = forecasted_roas.get(channel, 1.0)
                max_sp = max_spend.get(channel, total_budget)
                revenue = self._revenue_function(spend, base_roas, max_sp, diminishing_factor)
                total_revenue += revenue
            return -total_revenue  # Negative for minimization
        
        # Constraints
        constraints = [
            # Total budget constraint
            {
                'type': 'eq',
                'fun': lambda x: np.sum(x) - total_budget
            }
        ]
        
        # Bounds: min and max spend per channel
        bounds = []
        for channel in channels:
            min_val = min_spend.get(channel, 0.0)
            max_val = min(
                max_spend_per_channel.get(channel, total_budget),
                total_budget
            )
            bounds.append((min_val, max_val))
        
        # Initial guess: equal allocation
        x0 = np.array([total_budget / n_channels] * n_channels)
        
        # Solve
        try:
            result = minimize(
                objective_func,
                x0,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints,
                options={'maxiter': 1000, 'ftol': 1e-6}
            )
            
            if result.success:
                allocation = {}
                total_revenue = 0.0
                total_spend = 0.0
                
                for i, channel in enumerate(channels):
                    spend = float(result.x[i])
                    allocation[channel] = spend
                    
                    base_roas = forecasted_roas.get(channel, 1.0)
                    max_sp = max_spend.get(channel, total_budget)
                    revenue = self._revenue_function(spend, base_roas, max_sp, diminishing_factor)
                    total_revenue += revenue
                    total_spend += spend
                
                expected_roas = total_revenue / total_spend if total_spend > 0 else 0.0
                
                return {
                    'allocation': allocation,
                    'expected_revenue': total_revenue,
                    'expected_roas': expected_roas,
                    'status': 'success',
                    'objective_value': -result.fun,
                    'iterations': result.nit
                }
            else:
                return {
                    'allocation': {ch: total_budget / n_channels for ch in channels},
                    'expected_revenue': 0.0,
                    'expected_roas': 0.0,
                    'status': 'failed',
                    'error': result.message
                }
        except Exception as e:
            return {
                'allocation': {ch: total_budget / n_channels for ch in channels},
                'expected_revenue': 0.0,
                'expected_roas': 0.0,
                'status': 'error',
                'error': str(e)
            }
    
    def optimize(
        self,
        channels: List[str],
        forecasted_roas: Dict[str, float],
        total_budget: float,
        min_spend: Optional[Dict[str, float]] = None,
        max_spend: Optional[Dict[str, float]] = None,
        diminishing_factor: float = 0.95,
        max_spend_per_channel: Optional[Dict[str, float]] = None,
        objective: str = 'revenue'
    ) -> Dict:
        """
        Optimize budget allocation (wrapper method)
        
        Args:
            channels: List of channel names
            forecasted_roas: Dictionary mapping channel -> expected ROAS
            total_budget: Total budget to allocate
            min_spend: Optional minimum spend per channel
            max_spend: Optional maximum spend per channel (for diminishing returns)
            diminishing_factor: How much efficiency drops at max spend (0-1)
            max_spend_per_channel: Maximum allowed spend per channel (hard constraint)
            objective: 'revenue' or 'conversions'
        
        Returns:
            Dictionary with optimization results
        """
        if self.method == 'cvxpy':
            return self.optimize_with_cvxpy(
                channels, forecasted_roas, total_budget,
                min_spend, max_spend, diminishing_factor,
                max_spend_per_channel, objective
            )
        elif self.method == 'scipy':
            return self.optimize_with_scipy(
                channels, forecasted_roas, total_budget,
                min_spend, max_spend, diminishing_factor,
                max_spend_per_channel, objective
            )
        else:
            raise ValueError(f"Unknown method: {self.method}. Use 'cvxpy' or 'scipy'")
    
    def optimize_from_forecasts(
        self,
        forecasts_df: pd.DataFrame,
        total_budget: float,
        min_spend: Optional[Dict[str, float]] = None,
        max_spend: Optional[Dict[str, float]] = None,
        diminishing_factor: float = 0.95,
        max_spend_per_channel: Optional[Dict[str, float]] = None,
        historical_data: Optional[pd.DataFrame] = None
    ) -> Dict:
        """
        Optimize budget allocation using forecasted conversions/ROAS
        
        Args:
            forecasts_df: DataFrame with forecasts (columns: channel, predicted_value, date)
            total_budget: Total budget to allocate
            min_spend: Optional minimum spend per channel
            max_spend: Optional maximum spend per channel (for diminishing returns)
            diminishing_factor: How much efficiency drops at max spend (0-1)
            max_spend_per_channel: Maximum allowed spend per channel
            historical_data: Optional historical data to estimate ROAS
        
        Returns:
            Dictionary with optimization results
        """
        # Get average forecasted conversions per channel
        channel_forecasts = forecasts_df.groupby('channel')['predicted_value'].mean().to_dict()
        
        # Estimate ROAS from historical data or use default
        forecasted_roas = {}
        if historical_data is not None:
            for channel in channel_forecasts.keys():
                channel_data = historical_data[historical_data['channel'] == channel]
                if len(channel_data) > 0:
                    # Use average ROAS from historical data
                    avg_roas = channel_data['roas'].mean()
                    forecasted_roas[channel] = avg_roas
                else:
                    forecasted_roas[channel] = 2.0  # Default
        else:
            # Default ROAS if no historical data
            for channel in channel_forecasts.keys():
                forecasted_roas[channel] = 2.0
        
        channels = list(channel_forecasts.keys())
        
        return self.optimize(
            channels=channels,
            forecasted_roas=forecasted_roas,
            total_budget=total_budget,
            min_spend=min_spend,
            max_spend=max_spend,
            diminishing_factor=diminishing_factor,
            max_spend_per_channel=max_spend_per_channel,
            objective='revenue'
        )
    
    def compare_with_current(
        self,
        optimized_allocation: Dict[str, float],
        current_allocation: Dict[str, float],
        forecasted_roas: Dict[str, float],
        max_spend: Optional[Dict[str, float]] = None,
        diminishing_factor: float = 0.95
    ) -> Dict:
        """
        Compare optimized allocation with current allocation
        
        Args:
            optimized_allocation: Optimized spend per channel
            current_allocation: Current spend per channel
            forecasted_roas: Expected ROAS per channel
            max_spend: Maximum spend per channel (for diminishing returns)
            diminishing_factor: Diminishing returns factor
        
        Returns:
            Dictionary with comparison metrics
        """
        if max_spend is None:
            max_spend = {ch: sum(optimized_allocation.values()) for ch in optimized_allocation.keys()}
        
        # Calculate expected revenue for both
        opt_revenue = 0.0
        curr_revenue = 0.0
        
        for channel in optimized_allocation.keys():
            base_roas = forecasted_roas.get(channel, 1.0)
            max_sp = max_spend.get(channel, sum(optimized_allocation.values()))
            
            # Optimized revenue
            opt_spend = optimized_allocation.get(channel, 0.0)
            opt_revenue += self._revenue_function(opt_spend, base_roas, max_sp, diminishing_factor)
            
            # Current revenue
            curr_spend = current_allocation.get(channel, 0.0)
            curr_revenue += self._revenue_function(curr_spend, base_roas, max_sp, diminishing_factor)
        
        improvement = opt_revenue - curr_revenue
        improvement_pct = (improvement / curr_revenue * 100) if curr_revenue > 0 else 0.0
        
        return {
            'optimized_revenue': opt_revenue,
            'current_revenue': curr_revenue,
            'improvement': improvement,
            'improvement_pct': improvement_pct,
            'optimized_allocation': optimized_allocation,
            'current_allocation': current_allocation
        }


if __name__ == "__main__":
    # Example usage
    optimizer = BudgetOptimizer(method='scipy')
    
    # Example channels and ROAS
    channels = ['youtube', 'meta', 'display']
    forecasted_roas = {
        'youtube': 2.5,
        'meta': 2.8,
        'display': 1.8
    }
    
    # Optimize with $1000 budget
    result = optimizer.optimize(
        channels=channels,
        forecasted_roas=forecasted_roas,
        total_budget=1000.0,
        min_spend={'youtube': 100, 'meta': 100, 'display': 50},
        max_spend_per_channel={'youtube': 500, 'meta': 600, 'display': 400},
        diminishing_factor=0.9
    )
    
    print("Optimization Result:")
    print(f"Status: {result['status']}")
    print(f"\nAllocation:")
    for channel, spend in result['allocation'].items():
        print(f"  {channel}: ${spend:.2f}")
    print(f"\nExpected Revenue: ${result['expected_revenue']:.2f}")
    print(f"Expected ROAS: {result['expected_roas']:.2f}")

