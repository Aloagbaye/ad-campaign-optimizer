# Airflow Setup for Budget Optimization Pipeline

This directory contains the Apache Airflow setup for the daily budget optimization pipeline.

## Quick Start

### 1. Prerequisites
- Docker and Docker Compose installed
- At least 4GB RAM available

### 2. Start Airflow

```bash
# Navigate to airflow directory
cd airflow

# Build and start services (initialization happens automatically)
docker-compose up -d --build

# Check logs to see initialization progress
docker-compose logs -f airflow-init
```

The `airflow-init` service will automatically:
- Wait for PostgreSQL to be ready
- Generate FERNET_KEY and JWT_SECRET_KEY (if not already generated)
- Initialize the Airflow database
- Create admin user (if it doesn't exist)
- Share keys with other services via shared volume

**Note**: Keys are automatically generated and stored in a Docker volume. No manual configuration needed!

### 4. Access Airflow UI

Open your browser to: http://localhost:8085

- Username: `admin`
- Password: `admin`

### 5. Verify DAG

1. Go to the DAGs page
2. Find `budget_optimization_dag`
3. Toggle it ON (unpause)
4. Trigger manually or wait for scheduled run (2 AM daily)

## Project Structure

```
airflow/
├── dags/
│   ├── __init__.py
│   └── budget_optimization_dag.py  # Main DAG
├── plugins/
│   └── __init__.py                 # Plugins directory
├── docker-compose.yml               # Docker Compose config
├── Dockerfile                       # Airflow image customization (uses root Dockerfile)
└── README.md                       # This file
```

**Note**: The Dockerfile is in the project root. The docker-compose.yml builds from the root context.

## DAG Tasks

1. **extract_data**: Load latest campaign data from database
2. **run_forecasting**: Generate 7-day forecasts using Prophet
3. **optimize_budget**: Optimize budget allocation across channels
4. **save_results**: Save optimization results to database
5. **notify_completion**: Log completion (can be extended for notifications)

## Troubleshooting

### DAGs not showing up
- Check volume mounts in `docker-compose.yml` (should be `./dags:/opt/airflow/dags`)
- Verify DAG file is in `airflow/dags/` directory
- Check DAG syntax: `python -m py_compile airflow/dags/budget_optimization_dag.py`
- Ensure docker-compose is run from the `airflow/` directory

### Connection refused errors
- Verify `AIRFLOW__CORE__EXECUTION_API_SERVER_URL` is set correctly
- Check that api-server is healthy:
  - From host (PowerShell): `curl http://localhost:8085/execution/health`
  - From inside container: `docker-compose exec api-server curl http://api-server:8080/execution/health`

### Permission errors
- Ensure `AIRFLOW_UID` is set correctly
- Check file permissions on mounted volumes

### Database connection errors
- Verify PostgreSQL is running: `docker-compose ps`
- Check database connection string in `docker-compose.yml`

## Stopping Airflow

```bash
docker-compose down
```

To remove volumes (clean slate):
```bash
docker-compose down -v
```

## Logs

View logs:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f scheduler
docker-compose logs -f api-server
```

## Manual DAG Execution

```bash
# Trigger DAG
docker-compose exec api-server airflow dags trigger budget_optimization_dag

# Test single task
docker-compose exec api-server airflow tasks test budget_optimization_dag extract_data 2024-01-01

# List DAGs
docker-compose exec api-server airflow dags list
```

## Important Notes

- **Airflow 3.1+**: Uses `api-server` instead of `webserver`
- **Auto-generated Keys**: FERNET_KEY and JWT_SECRET_KEY are automatically generated during initialization and shared across all services via Docker volume
- **No .env file needed**: All configuration is self-contained in `docker-compose.yml`
- **catchup=False**: Prevents backfilling past dates
- **max_active_runs=1**: Only one DAG run at a time

