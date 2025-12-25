"""
Airflow DAG for Daily Budget Optimization Pipeline
Runs daily at 2 AM to generate forecasts and optimize budget allocation
"""

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.standard.operators.bash import BashOperator
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))
# Also add scripts and src to path
sys.path.insert(0, str(project_root / 'scripts'))
sys.path.insert(0, str(project_root / 'src'))

from batch_inference import run_batch_inference

# Default arguments for the DAG
default_args = {
    'owner': 'data-team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'start_date': datetime(2024, 1, 1),
}

# Define the DAG
dag = DAG(
    'budget_optimization_dag',
    default_args=default_args,
    description='Daily budget optimization pipeline: forecasts and budget allocation',
    schedule='0 2 * * *',  # Daily at 2 AM (Airflow 3.x uses 'schedule' instead of 'schedule_interval')
    catchup=False,  # Don't backfill
    tags=['budget', 'optimization', 'forecasting'],
    max_active_runs=1,  # Only one run at a time
)


def extract_data_task(**context):
    """Task 1: Extract latest campaign data"""
    from src.database import CampaignDatabase
    from datetime import datetime, timedelta
    
    db_path = str(project_root / "data" / "campaigns.db")
    db = CampaignDatabase(db_path)
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=1000)
    
    df = db.get_campaign_data(str(start_date), str(end_date))
    db.close()
    
    if df.empty:
        raise ValueError("No data available in database")
    
    # Store data count in XCom for next tasks
    context['ti'].xcom_push(key='data_count', value=len(df))
    context['ti'].xcom_push(key='channels', value=df['channel'].unique().tolist())
    
    print(f"✅ Extracted {len(df)} records from {start_date} to {end_date}")
    return len(df)


def run_forecasting_task(**context):
    """Task 2: Run forecasting models"""
    from src.database import CampaignDatabase
    from src.forecasting import UnifiedForecaster
    from datetime import datetime, timedelta
    
    db_path = str(project_root / "data" / "campaigns.db")
    
    # Load data
    db = CampaignDatabase(db_path)
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=1000)
    df = db.get_campaign_data(str(start_date), str(end_date))
    db.close()
    
    if df.empty:
        raise ValueError("No data available for forecasting")
    
    # Generate forecasts
    forecaster = UnifiedForecaster('prophet')
    forecaster.fit(df, target_col='conversions')
    forecasts = forecaster.predict(periods=7)
    
    # Save forecasts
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
            model_name='prophet'
        )
    
    db.close()
    
    # Store forecast count
    context['ti'].xcom_push(key='forecast_count', value=len(forecasts))
    
    print(f"✅ Generated {len(forecasts)} forecasts")
    return len(forecasts)


def optimize_budget_task(**context):
    """Task 3: Optimize budget allocation"""
    from src.database import CampaignDatabase
    from src.optimizer import BudgetOptimizer
    from datetime import datetime, timedelta
    
    db_path = str(project_root / "data" / "campaigns.db")
    total_budget = 1000.0  # Could be from Airflow Variable
    
    # Load data
    db = CampaignDatabase(db_path)
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=1000)
    df = db.get_campaign_data(str(start_date), str(end_date))
    db.close()
    
    # Calculate forecasted ROAS
    channels = df['channel'].unique().tolist()
    forecasted_roas = {}
    for channel in channels:
        channel_data = df[df['channel'] == channel]
        forecasted_roas[channel] = channel_data['roas'].mean()
    
    # Set constraints
    min_spend = {ch: total_budget * 0.1 for ch in channels}
    max_spend_per_channel = {ch: total_budget * 0.6 for ch in channels}
    
    # Optimize
    optimizer = BudgetOptimizer(method='scipy')
    result = optimizer.optimize(
        channels=channels,
        forecasted_roas=forecasted_roas,
        total_budget=total_budget,
        min_spend=min_spend,
        max_spend_per_channel=max_spend_per_channel,
        diminishing_factor=0.9
    )
    
    # Store results in XCom
    context['ti'].xcom_push(key='expected_revenue', value=result['expected_revenue'])
    context['ti'].xcom_push(key='expected_roas', value=result['expected_roas'])
    context['ti'].xcom_push(key='allocation', value=result['allocation'])
    
    print(f"✅ Optimized budget. Expected revenue: ${result['expected_revenue']:.2f}")
    return result['expected_revenue']


def save_results_task(**context):
    """Task 4: Save optimization results to database"""
    from src.database import CampaignDatabase
    from datetime import datetime
    
    db_path = str(project_root / "data" / "campaigns.db")
    total_budget = 1000.0
    
    # Get optimization results from previous task
    expected_revenue = context['ti'].xcom_pull(task_ids='optimize_budget', key='expected_revenue')
    expected_roas = context['ti'].xcom_pull(task_ids='optimize_budget', key='expected_roas')
    allocation = context['ti'].xcom_pull(task_ids='optimize_budget', key='allocation')
    
    if not allocation:
        raise ValueError("No optimization results available")
    
    # Save to database
    db = CampaignDatabase(db_path)
    today = datetime.now().date()
    
    for channel, spend in allocation.items():
        channel_revenue = expected_revenue * (spend / total_budget)
        
        db.insert_optimization(
            date=str(today),
            channel=channel,
            recommended_spend=spend,
            expected_revenue=channel_revenue,
            expected_roas=expected_roas,
            total_budget=total_budget
        )
    
    db.close()
    
    print(f"✅ Saved optimization results for {len(allocation)} channels")
    return len(allocation)


def notify_completion_task(**context):
    """Task 5: Send completion notification (optional)"""
    data_count = context['ti'].xcom_pull(task_ids='extract_data', key='data_count')
    forecast_count = context['ti'].xcom_pull(task_ids='run_forecasting', key='forecast_count')
    expected_revenue = context['ti'].xcom_pull(task_ids='optimize_budget', key='expected_revenue')
    
    message = f"""
    Budget Optimization Pipeline Completed Successfully!
    
    Data Processed: {data_count} records
    Forecasts Generated: {forecast_count}
    Expected Revenue: ${expected_revenue:.2f}
    
    Timestamp: {datetime.now()}
    """
    
    print(message)
    # Here you could add email/Slack notification
    return message


# Define tasks
extract_data = PythonOperator(
    task_id='extract_data',
    python_callable=extract_data_task,
    dag=dag,
)

run_forecasting = PythonOperator(
    task_id='run_forecasting',
    python_callable=run_forecasting_task,
    dag=dag,
)

optimize_budget = PythonOperator(
    task_id='optimize_budget',
    python_callable=optimize_budget_task,
    dag=dag,
)

save_results = PythonOperator(
    task_id='save_results',
    python_callable=save_results_task,
    dag=dag,
)

notify_completion = PythonOperator(
    task_id='notify_completion',
    python_callable=notify_completion_task,
    dag=dag,
)

# Define task dependencies
extract_data >> run_forecasting >> optimize_budget >> save_results >> notify_completion

