# ==============================
# Custom Airflow 3.1 build for Budget Optimization Pipeline
# ==============================
FROM apache/airflow:3.1.0

USER root

# Install system dependencies (needed for pandas, prophet, etc.)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create data directories and set permissions
RUN mkdir -p /opt/airflow/data /opt/airflow/models /opt/airflow/logs /opt/airflow/config \
    && chown -R airflow:root /opt/airflow/data /opt/airflow/models /opt/airflow/logs /opt/airflow/config \
    && chmod -R 775 /opt/airflow/data /opt/airflow/models /opt/airflow/logs /opt/airflow/config

# Switch to airflow user
USER airflow

# Copy and install Python dependencies
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Confirm installation
RUN python -c "import pandas, numpy; print('✅ Airflow build ready')"

