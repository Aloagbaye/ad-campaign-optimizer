"""
Streamlit Dashboard for Ad Campaign Budget Optimizer
Visualizes forecasts, optimization results, and performance metrics
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import sys
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.database import CampaignDatabase
from src.forecasting import UnifiedForecaster
from src.optimizer import BudgetOptimizer

# Page configuration
st.set_page_config(
    page_title="Ad Campaign Budget Optimizer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .stApp {
        background-color: #E6F3FF;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    [data-testid="stSidebar"] {
        background-color: #D6E9FF;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data(start_date: str, end_date: str):
    """Load campaign data from database"""
    try:
        # Use absolute path to ensure we find the database
        db_path = project_root / "data" / "campaigns.db"
        
        # If database doesn't exist, try loading from CSV
        if not db_path.exists():
            csv_path = project_root / "data" / "sample_campaign_data.csv"
            if csv_path.exists():
                df = pd.read_csv(csv_path)
                df['date'] = pd.to_datetime(df['date'])
                # Filter by date range
                df = df[(df['date'] >= pd.to_datetime(start_date)) & 
                       (df['date'] <= pd.to_datetime(end_date))]
                return df
            else:
                return pd.DataFrame()
        
        db = CampaignDatabase(str(db_path))
        df = db.get_campaign_data(start_date, end_date)
        db.close()
        return df
    except Exception as e:
        # Try loading from CSV as fallback
        try:
            csv_path = project_root / "data" / "sample_campaign_data.csv"
            if csv_path.exists():
                df = pd.read_csv(csv_path)
                df['date'] = pd.to_datetime(df['date'])
                df = df[(df['date'] >= pd.to_datetime(start_date)) & 
                       (df['date'] <= pd.to_datetime(end_date))]
                return df
        except:
            pass
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()


@st.cache_data
def load_forecasts():
    """Load latest forecasts"""
    try:
        db_path = project_root / "data" / "campaigns.db"
        if not db_path.exists():
            return pd.DataFrame()
        
        db = CampaignDatabase(str(db_path))
        # Get forecasts for next 7 days
        today = datetime.now().date()
        forecasts = []
        for i in range(7):
            forecast_date = str(today + timedelta(days=i))
            forecast_df = db.get_latest_forecasts(forecast_date, metric_type='conversions')
            if not forecast_df.empty:
                forecasts.append(forecast_df)
        db.close()
        
        if forecasts:
            return pd.concat(forecasts, ignore_index=True)
        return pd.DataFrame()
    except Exception as e:
        st.warning(f"Could not load forecasts: {e}")
        return pd.DataFrame()


@st.cache_data
def load_optimizations():
    """Load latest optimization results"""
    try:
        db_path = project_root / "data" / "campaigns.db"
        if not db_path.exists():
            return pd.DataFrame()
        
        db = CampaignDatabase(str(db_path))
        today = str(datetime.now().date())
        optimizations = db.get_latest_optimization(today)
        db.close()
        return optimizations
    except Exception as e:
        st.warning(f"Could not load optimizations: {e}")
        return pd.DataFrame()


def main():
    """Main dashboard application"""
    
    # Sidebar navigation
    st.sidebar.title("📊 Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["🏠 Overview", "📈 Forecasts", "💰 Optimization", "📊 Performance Metrics"]
    )
    
    # Load data
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=90)
    
    df = load_data(str(start_date), str(end_date))
    
    if df.empty:
        st.warning("⚠️ No data available in the selected date range.")
        st.info("💡 **To fix this:**\n"
                "1. Run `python scripts/generate_sample_data.py` to generate sample data\n"
                "2. Or run `python scripts/initialize_database.py` to set up the database\n"
                "3. Or check if `data/sample_campaign_data.csv` exists")
        
        # Try to load from CSV directly
        csv_path = project_root / "data" / "sample_campaign_data.csv"
        if csv_path.exists():
            st.info("📁 Found CSV file, loading...")
            try:
                df = pd.read_csv(csv_path)
                df['date'] = pd.to_datetime(df['date'])
                df = df[(df['date'].dt.date >= start_date) & (df['date'].dt.date <= end_date)]
                if not df.empty:
                    st.success(f"✅ Loaded {len(df)} rows from CSV file!")
                else:
                    st.warning("CSV file exists but no data in selected date range. Showing all available data...")
                    df = pd.read_csv(csv_path)
                    df['date'] = pd.to_datetime(df['date'])
            except Exception as e:
                st.error(f"Error loading CSV: {e}")
                return
        else:
            return
    
    # Route to appropriate page
    if page == "🏠 Overview":
        show_overview(df)
    elif page == "📈 Forecasts":
        show_forecasts(df)
    elif page == "💰 Optimization":
        show_optimization(df)
    elif page == "📊 Performance Metrics":
        show_performance_metrics(df)


def show_overview(df):
    """Overview dashboard page"""
    st.title("🏠 Campaign Overview")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_spend = df['spend'].sum()
    total_revenue = df['revenue'].sum()
    total_conversions = df['conversions'].sum()
    avg_roas = df['roas'].mean()
    
    with col1:
        st.metric("Total Spend", f"${total_spend:,.2f}")
    with col2:
        st.metric("Total Revenue", f"${total_revenue:,.2f}")
    with col3:
        st.metric("Total Conversions", f"{total_conversions:,.0f}")
    with col4:
        st.metric("Average ROAS", f"{avg_roas:.2f}")
    
    st.markdown("---")
    
    # Channel performance summary
    st.subheader("📊 Channel Performance Summary")
    
    channel_summary = df.groupby('channel').agg({
        'spend': 'sum',
        'revenue': 'sum',
        'conversions': 'sum',
        'roas': 'mean',
        'ctr': 'mean',
        'cvr': 'mean'
    }).round(2)
    
    channel_summary['revenue_per_dollar'] = channel_summary['revenue'] / channel_summary['spend']
    channel_summary = channel_summary.sort_values('revenue', ascending=False)
    
    st.dataframe(channel_summary, use_container_width=True)
    
    # Time series overview
    st.subheader("📈 Time Series Overview")
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Spend Over Time', 'Revenue Over Time', 
                       'Conversions Over Time', 'ROAS Over Time'),
        vertical_spacing=0.12
    )
    
    for channel in df['channel'].unique():
        channel_data = df[df['channel'] == channel].sort_values('date')
        
        fig.add_trace(
            go.Scatter(x=channel_data['date'], y=channel_data['spend'],
                      name=channel, mode='lines+markers'),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=channel_data['date'], y=channel_data['revenue'],
                      name=channel, mode='lines+markers', showlegend=False),
            row=1, col=2
        )
        fig.add_trace(
            go.Scatter(x=channel_data['date'], y=channel_data['conversions'],
                      name=channel, mode='lines+markers', showlegend=False),
            row=2, col=1
        )
        fig.add_trace(
            go.Scatter(x=channel_data['date'], y=channel_data['roas'],
                      name=channel, mode='lines+markers', showlegend=False),
            row=2, col=2
        )
    
    fig.update_layout(height=600, showlegend=True)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=2)
    fig.update_yaxes(title_text="Spend ($)", row=1, col=1)
    fig.update_yaxes(title_text="Revenue ($)", row=1, col=2)
    fig.update_yaxes(title_text="Conversions", row=2, col=1)
    fig.update_yaxes(title_text="ROAS", row=2, col=2)
    
    st.plotly_chart(fig, use_container_width=True)


def show_forecasts(df):
    """Forecast visualization page"""
    st.title("📈 Forecast Visualization")
    
    # Generate or load forecasts
    st.subheader("Generate Forecasts")
    
    col1, col2 = st.columns(2)
    with col1:
        forecast_periods = st.slider("Forecast Period (days)", 1, 14, 7)
    with col2:
        model_type = st.selectbox("Forecast Model", ["prophet", "ets", "lightgbm"])
    
    if st.button("Generate Forecasts"):
        with st.spinner("Generating forecasts..."):
            try:
                forecaster = UnifiedForecaster(model_type)
                forecaster.fit(df, target_col='conversions')
                
                if model_type == 'lightgbm':
                    forecasts = forecaster.predict(periods=forecast_periods, historical_data=df)
                else:
                    forecasts = forecaster.predict(periods=forecast_periods)
                
                st.session_state['forecasts'] = forecasts
                st.session_state['forecast_model'] = model_type
                st.success("Forecasts generated successfully!")
            except Exception as e:
                st.error(f"Error generating forecasts: {e}")
    
    # Display forecasts if available
    if 'forecasts' in st.session_state:
        forecasts = st.session_state['forecasts']
        forecast_model = st.session_state.get('forecast_model', 'unknown')
        
        st.markdown("---")
        st.subheader(f"📊 Forecasts (Model: {forecast_model.upper()})")
        
        # Forecast visualization
        fig = go.Figure()
        
        for channel in df['channel'].unique():
            # Historical data
            hist_data = df[df['channel'] == channel].sort_values('date')
            fig.add_trace(go.Scatter(
                x=hist_data['date'],
                y=hist_data['conversions'],
                name=f'{channel} (Historical)',
                mode='lines+markers',
                line=dict(dash='solid', width=2),
                marker=dict(size=4)
            ))
            
            # Forecasts
            forecast_data = forecasts[forecasts['channel'] == channel].sort_values('date')
            if not forecast_data.empty:
                # Get color for this channel
                channel_index = list(df['channel'].unique()).index(channel)
                base_color = px.colors.qualitative.Set1[channel_index % len(px.colors.qualitative.Set1)]
                
                # Convert hex to RGB and add alpha
                rgb = px.colors.hex_to_rgb(base_color)
                rgba_color = f'rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.2)'
                
                fig.add_trace(go.Scatter(
                    x=forecast_data['date'],
                    y=forecast_data['predicted_value'],
                    name=f'{channel} (Forecast)',
                    mode='lines+markers',
                    line=dict(dash='dash', width=2, color=base_color),
                    marker=dict(size=6)
                ))
                
                # Confidence intervals
                fig.add_trace(go.Scatter(
                    x=forecast_data['date'],
                    y=forecast_data['upper_bound'],
                    name=f'{channel} (Upper Bound)',
                    mode='lines',
                    line=dict(width=0),
                    showlegend=False
                ))
                fig.add_trace(go.Scatter(
                    x=forecast_data['date'],
                    y=forecast_data['lower_bound'],
                    name=f'{channel} (Lower Bound)',
                    mode='lines',
                    line=dict(width=0),
                    fill='tonexty',
                    fillcolor=rgba_color,
                    showlegend=False
                ))
        
        fig.update_layout(
            title="Forecasted Conversions by Channel",
            xaxis_title="Date",
            yaxis_title="Conversions",
            height=500,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Forecast table
        st.subheader("📋 Forecast Details")
        st.dataframe(forecasts, use_container_width=True)
        
        # Download forecasts
        csv = forecasts.to_csv(index=False)
        st.download_button(
            label="Download Forecasts CSV",
            data=csv,
            file_name=f"forecasts_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    else:
        st.info("👆 Click 'Generate Forecasts' to create forecasts")


def show_optimization(df):
    """Optimization results dashboard"""
    st.title("💰 Budget Optimization")
    
    # Optimization parameters
    st.subheader("Optimization Parameters")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        total_budget = st.number_input("Total Daily Budget ($)", min_value=100.0, value=1000.0, step=50.0)
    with col2:
        diminishing_factor = st.slider("Diminishing Returns Factor", 0.7, 1.0, 0.9, 0.01)
    with col3:
        optimization_method = st.selectbox("Optimization Method", ["scipy", "cvxpy"])
    
    # Channel constraints
    st.subheader("Channel Constraints")
    channels = df['channel'].unique().tolist()
    
    min_spend = {}
    max_spend = {}
    
    cols = st.columns(len(channels))
    for i, channel in enumerate(channels):
        with cols[i]:
            st.write(f"**{channel.upper()}**")
            min_spend[channel] = st.number_input(
                f"Min Spend ($)", 
                min_value=0.0, 
                value=100.0, 
                step=10.0,
                key=f"min_{channel}"
            )
            max_spend[channel] = st.number_input(
                f"Max Spend ($)", 
                min_value=min_spend[channel], 
                value=600.0, 
                step=50.0,
                key=f"max_{channel}"
            )
    
    # Calculate forecasted ROAS
    forecasted_roas = {}
    for channel in channels:
        channel_data = df[df['channel'] == channel]
        forecasted_roas[channel] = channel_data['roas'].mean()
    
    # Run optimization
    if st.button("🚀 Optimize Budget Allocation", type="primary"):
        with st.spinner("Optimizing budget allocation..."):
            try:
                optimizer = BudgetOptimizer(method=optimization_method)
                result = optimizer.optimize(
                    channels=channels,
                    forecasted_roas=forecasted_roas,
                    total_budget=total_budget,
                    min_spend=min_spend,
                    max_spend_per_channel=max_spend,
                    diminishing_factor=diminishing_factor
                )
                
                st.session_state['optimization_result'] = result
                st.success("Optimization completed!")
            except Exception as e:
                st.error(f"Optimization error: {e}")
    
    # Display optimization results
    if 'optimization_result' in st.session_state:
        result = st.session_state['optimization_result']
        
        st.markdown("---")
        st.subheader("📊 Optimization Results")
        
        # Key metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Expected Revenue", f"${result['expected_revenue']:,.2f}")
        with col2:
            st.metric("Expected ROAS", f"{result['expected_roas']:.2f}")
        with col3:
            st.metric("Status", result['status'].upper())
        
        # Allocation visualization
        st.subheader("💰 Budget Allocation")
        
        allocation_df = pd.DataFrame([
            {'Channel': ch, 'Allocation': spend, 'Percentage': (spend / total_budget) * 100}
            for ch, spend in result['allocation'].items()
        ])
        
        # Pie chart
        fig_pie = px.pie(
            allocation_df,
            values='Allocation',
            names='Channel',
            title="Budget Allocation by Channel"
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
        # Bar chart
        fig_bar = px.bar(
            allocation_df,
            x='Channel',
            y='Allocation',
            text='Allocation',
            title="Budget Allocation (Bar Chart)"
        )
        fig_bar.update_traces(texttemplate='$%{text:.2f}', textposition='outside')
        st.plotly_chart(fig_bar, use_container_width=True)
        
        # Allocation table
        st.subheader("📋 Allocation Details")
        st.dataframe(allocation_df, use_container_width=True)
        
        # Compare with current allocation
        st.subheader("📊 Current vs Optimized")
        
        current_allocation = {}
        for channel in channels:
            channel_data = df[df['channel'] == channel]
            current_allocation[channel] = channel_data['spend'].mean()
        
        # Normalize current to match budget
        current_total = sum(current_allocation.values())
        if current_total > 0:
            current_allocation = {ch: (spend / current_total) * total_budget 
                                for ch, spend in current_allocation.items()}
            
            comparison = optimizer.compare_with_current(
                optimized_allocation=result['allocation'],
                current_allocation=current_allocation,
                forecasted_roas=forecasted_roas,
                max_spend=max_spend,
                diminishing_factor=diminishing_factor
            )
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Current Revenue", f"${comparison['current_revenue']:,.2f}")
            with col2:
                st.metric("Optimized Revenue", f"${comparison['optimized_revenue']:,.2f}")
            
            improvement = comparison['improvement_pct']
            st.metric("Improvement", f"{improvement:.2f}%", delta=f"{improvement:.2f}%")
            
            # Comparison chart
            comparison_df = pd.DataFrame({
                'Channel': channels,
                'Current': [current_allocation[ch] for ch in channels],
                'Optimized': [result['allocation'][ch] for ch in channels]
            })
            
            fig_comp = go.Figure()
            fig_comp.add_trace(go.Bar(
                name='Current',
                x=comparison_df['Channel'],
                y=comparison_df['Current'],
                marker_color='lightblue'
            ))
            fig_comp.add_trace(go.Bar(
                name='Optimized',
                x=comparison_df['Channel'],
                y=comparison_df['Optimized'],
                marker_color='lightgreen'
            ))
            fig_comp.update_layout(
                title="Current vs Optimized Allocation",
                xaxis_title="Channel",
                yaxis_title="Allocation ($)",
                barmode='group'
            )
            st.plotly_chart(fig_comp, use_container_width=True)
    else:
        st.info("👆 Set parameters and click 'Optimize Budget Allocation' to see results")


def show_performance_metrics(df):
    """Performance metrics page"""
    st.title("📊 Performance Metrics")
    
    # Date range selector
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=df['date'].min().date())
    with col2:
        end_date = st.date_input("End Date", value=df['date'].max().date())
    
    filtered_df = df[(df['date'].dt.date >= start_date) & (df['date'].dt.date <= end_date)]
    
    # Channel selector
    selected_channels = st.multiselect(
        "Select Channels",
        options=df['channel'].unique().tolist(),
        default=df['channel'].unique().tolist()
    )
    
    if not selected_channels:
        st.warning("Please select at least one channel")
        return
    
    filtered_df = filtered_df[filtered_df['channel'].isin(selected_channels)]
    
    # Performance metrics
    st.subheader("📈 Channel Performance Comparison")
    
    metrics = ['spend', 'revenue', 'conversions', 'roas', 'ctr', 'cvr']
    metric = st.selectbox("Select Metric", metrics)
    
    # Grouped bar chart
    channel_metrics = filtered_df.groupby('channel')[metric].mean().reset_index()
    fig = px.bar(
        channel_metrics,
        x='channel',
        y=metric,
        title=f"Average {metric.upper()} by Channel",
        color='channel'
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # ROAS trends over time
    st.subheader("📊 ROAS Trends Over Time")
    
    fig_roas = go.Figure()
    for channel in selected_channels:
        channel_data = filtered_df[filtered_df['channel'] == channel].sort_values('date')
        fig_roas.add_trace(go.Scatter(
            x=channel_data['date'],
            y=channel_data['roas'],
            name=channel,
            mode='lines+markers'
        ))
    
    fig_roas.update_layout(
        title="ROAS Trends by Channel",
        xaxis_title="Date",
        yaxis_title="ROAS",
        height=400
    )
    st.plotly_chart(fig_roas, use_container_width=True)
    
    # Conversion funnel
    st.subheader("🔄 Conversion Funnel")
    
    funnel_data = filtered_df.groupby('channel').agg({
        'impressions': 'sum',
        'clicks': 'sum',
        'conversions': 'sum'
    }).reset_index()
    
    fig_funnel = go.Figure()
    
    for channel in selected_channels:
        channel_funnel = funnel_data[funnel_data['channel'] == channel].iloc[0]
        fig_funnel.add_trace(go.Funnel(
            name=channel,
            y=["Impressions", "Clicks", "Conversions"],
            x=[channel_funnel['impressions'], 
               channel_funnel['clicks'], 
               channel_funnel['conversions']],
            textinfo="value+percent initial"
        ))
    
    fig_funnel.update_layout(title="Conversion Funnel by Channel")
    st.plotly_chart(fig_funnel, use_container_width=True)
    
    # Budget efficiency metrics
    st.subheader("💰 Budget Efficiency Metrics")
    
    efficiency_df = filtered_df.groupby('channel').agg({
        'spend': 'sum',
        'revenue': 'sum',
        'conversions': 'sum'
    }).reset_index()
    
    efficiency_df['revenue_per_dollar'] = efficiency_df['revenue'] / efficiency_df['spend']
    efficiency_df['conversions_per_dollar'] = efficiency_df['conversions'] / efficiency_df['spend']
    efficiency_df['cost_per_conversion'] = efficiency_df['spend'] / efficiency_df['conversions']
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_eff1 = px.bar(
            efficiency_df,
            x='channel',
            y='revenue_per_dollar',
            title="Revenue per Dollar Spent",
            color='channel'
        )
        st.plotly_chart(fig_eff1, use_container_width=True)
    
    with col2:
        fig_eff2 = px.bar(
            efficiency_df,
            x='channel',
            y='cost_per_conversion',
            title="Cost per Conversion",
            color='channel'
        )
        st.plotly_chart(fig_eff2, use_container_width=True)
    
    # Summary table
    st.subheader("📋 Performance Summary Table")
    summary_df = filtered_df.groupby('channel').agg({
        'spend': ['sum', 'mean'],
        'revenue': ['sum', 'mean'],
        'conversions': ['sum', 'mean'],
        'roas': 'mean',
        'ctr': 'mean',
        'cvr': 'mean'
    }).round(2)
    
    summary_df.columns = ['_'.join(col).strip() for col in summary_df.columns.values]
    st.dataframe(summary_df, use_container_width=True)


if __name__ == "__main__":
    main()

