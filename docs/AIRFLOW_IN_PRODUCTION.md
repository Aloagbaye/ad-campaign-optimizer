# Apache Airflow in Production

This guide covers best practices, security considerations, scaling strategies, and operational patterns for running Apache Airflow in production environments.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Security Best Practices](#security-best-practices)
3. [Scaling Strategies](#scaling-strategies)
4. [High Availability](#high-availability)
5. [Monitoring and Alerting](#monitoring-and-alerting)
6. [Database Management](#database-management)
7. [Resource Management](#resource-management)
8. [DAG Development Best Practices](#dag-development-best-practices)
9. [Deployment Strategies](#deployment-strategies)
10. [Disaster Recovery](#disaster-recovery)

---

## Architecture Overview

### Production Components

A production Airflow deployment typically includes:

```
┌─────────────────────────────────────────────────────────┐
│                    Load Balancer                         │
│              (HTTPS Termination, SSL)                   │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼────────┐      ┌─────────▼──────────┐
│  API Server    │      │  API Server       │
│  (Primary)     │      │  (Secondary)      │
└───────┬────────┘      └─────────┬──────────┘
        │                         │
        └────────────┬─────────────┘
                     │
        ┌────────────▼────────────┐
        │   PostgreSQL Cluster   │
        │   (Primary + Replicas) │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Scheduler Cluster    │
        │   (Multiple Instances) │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Worker Pool           │
        │   (Celery/K8s Executor) │
        └─────────────────────────┘
```

### Executor Types for Production

1. **CeleryExecutor** (Recommended for most cases)
   - Distributed task execution
   - Horizontal scaling
   - Good for medium to large workloads

2. **KubernetesExecutor** (Best for cloud-native)
   - Dynamic pod creation per task
   - Excellent resource isolation
   - Auto-scaling capabilities
   - Best for variable workloads

3. **LocalExecutor** (Not recommended for production)
   - Single machine only
   - Limited scalability
   - Use only for development/testing

---

## Security Best Practices

### 1. Authentication and Authorization

#### Enable Authentication
```python
# airflow.cfg or environment variables
AIRFLOW__API__AUTH_BACKENDS=airflow.api.auth.backend.basic_auth
AIRFLOW__CORE__AUTH_MANAGER=airflow.providers.fab.auth_manager.fab_auth_manager.FabAuthManager
```

#### Use OAuth/SSO (Recommended)
```python
# For enterprise deployments
AIRFLOW__API__AUTH_BACKENDS=airflow.providers.google.auth.backend.google_auth
# Or LDAP, OIDC, etc.
```

#### Role-Based Access Control (RBAC)
- Create custom roles with specific permissions
- Use Airflow's built-in roles: Admin, User, Viewer, Op, Public
- Implement least privilege principle

### 2. Secrets Management

#### Use Airflow Connections and Variables
```python
# Store sensitive data in Airflow Connections
from airflow.models import Connection
from airflow.hooks.base import BaseHook

# Access via UI or API
conn = BaseHook.get_connection('my_database')
password = conn.password  # Encrypted at rest
```

#### External Secrets Backends (Recommended)
```python
# Use AWS Secrets Manager, HashiCorp Vault, etc.
AIRFLOW__SECRETS__BACKEND=airflow.providers.hashicorp.secrets.vault.VaultBackend
AIRFLOW__SECRETS__BACKEND_KWARGS={"connections_path": "connections", "variables_path": "variables"}
```

### 3. Network Security

- **Use HTTPS**: Always enable SSL/TLS for web UI
- **Network Isolation**: Place Airflow in private subnets
- **Firewall Rules**: Restrict access to necessary ports only
- **VPN/Private Network**: Access UI through VPN or bastion host

### 4. Encryption

#### Encrypt Sensitive Data
```python
# Generate Fernet key for encryption
from cryptography.fernet import Fernet
key = Fernet.generate_key()
# Store securely (AWS KMS, etc.)
AIRFLOW__CORE__FERNET_KEY=<encrypted_key>
```

#### Database Encryption
- Enable PostgreSQL encryption at rest
- Use SSL for database connections
- Encrypt backups

### 5. Container Security

```dockerfile
# Use non-root user
USER airflow

# Scan images for vulnerabilities
# Use minimal base images
FROM apache/airflow:3.1.0

# Keep dependencies updated
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt
```

---

## Scaling Strategies

### 1. Horizontal Scaling

#### Scheduler Scaling
```yaml
# docker-compose.yml or Kubernetes
scheduler:
  replicas: 3  # Multiple schedulers with HA
  resources:
    requests:
      cpu: 1000m
      memory: 2Gi
```

**Note**: Multiple schedulers require careful coordination:
- Use `AIRFLOW__SCHEDULER__JOB_HEARTBEAT_SEC=5`
- Monitor for scheduler conflicts
- Consider using single active scheduler with standby

#### Worker Scaling (CeleryExecutor)
```yaml
celery-worker:
  replicas: 5  # Scale based on workload
  resources:
    requests:
      cpu: 2000m
      memory: 4Gi
    limits:
      cpu: 4000m
      memory: 8Gi
```

#### Auto-scaling (Kubernetes)
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: airflow-worker
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: airflow-worker
  minReplicas: 2
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

### 2. Vertical Scaling

- **Scheduler**: 4-8 CPU cores, 8-16GB RAM
- **API Server**: 2-4 CPU cores, 4-8GB RAM
- **Workers**: Scale based on task requirements

### 3. Resource Quotas

```python
# airflow.cfg
[kubernetes]
worker_container_repository = apache/airflow
worker_container_tag = 3.1.0
namespace = airflow
worker_container_image_pull_policy = Always

# Resource limits per task
[kubernetes_executor]
worker_container_request_cpu = 100m
worker_container_request_memory = 128Mi
worker_container_limit_cpu = 1000m
worker_container_limit_memory = 512Mi
```

---

## High Availability

### 1. Database High Availability

#### PostgreSQL with Replication
```yaml
# Primary database
postgres-primary:
  image: postgres:14
  environment:
    POSTGRES_REPLICATION_MODE: master
    POSTGRES_REPLICATION_USER: replicator
    POSTGRES_REPLICATION_PASSWORD: <secure_password>

# Read replicas
postgres-replica:
  image: postgres:14
  environment:
    POSTGRES_REPLICATION_MODE: slave
    POSTGRES_MASTER_HOST: postgres-primary
```

#### Connection String with Failover
```python
AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=postgresql+psycopg2://user:pass@primary:5432/airflow,postgresql+psycopg2://user:pass@replica:5432/airflow
```

### 2. Scheduler High Availability

```python
# airflow.cfg
[scheduler]
job_heartbeat_sec = 5
scheduler_heartbeat_sec = 5
# Only one scheduler should be active at a time
# Use external lock mechanism or single active scheduler pattern
```

### 3. API Server Load Balancing

```nginx
# nginx.conf
upstream airflow_api {
    least_conn;
    server api-server-1:8080;
    server api-server-2:8080;
    server api-server-3:8080;
}

server {
    listen 443 ssl;
    server_name airflow.example.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://airflow_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## Monitoring and Alerting

### 1. Metrics Collection

#### Prometheus Integration
```python
# Enable metrics endpoint
AIRFLOW__METRICS__STATS_ON=True
AIRFLOW__METRICS__STATSD_HOST=prometheus-statsd-exporter
AIRFLOW__METRICS__STATSD_PORT=9125
```

#### Key Metrics to Monitor
- **Scheduler**: Heartbeat, DAG parsing time, task queue depth
- **Workers**: Task execution time, success/failure rates
- **Database**: Connection pool usage, query performance
- **API Server**: Request latency, error rates

### 2. Logging

#### Centralized Logging
```python
# airflow.cfg
[logging]
remote_logging = True
remote_log_conn_id = s3_logs
remote_base_log_folder = s3://airflow-logs/
encrypt_s3_logs = True
```

#### Log Retention
- Store logs in S3, GCS, or Azure Blob
- Implement log rotation and retention policies
- Use log aggregation tools (ELK, Splunk, etc.)

### 3. Alerting

#### Health Checks
```python
# Monitor scheduler health
AIRFLOW__SCHEDULER__SCHEDULER_HEALTH_CHECK_THRESHOLD=30

# Alert on:
# - Scheduler not heartbeating
# - High task failure rate
# - DAG parsing errors
# - Database connection issues
# - Resource exhaustion
```

#### Alert Channels
- Email notifications
- Slack/Teams integration
- PagerDuty for critical alerts
- Custom webhooks

### 4. Dashboard

Use tools like:
- **Grafana**: Visualize metrics and create dashboards
- **Airflow UI**: Built-in monitoring
- **Custom Dashboards**: Business-specific metrics

---

## Database Management

### 1. Database Maintenance

#### Regular Vacuuming
```sql
-- PostgreSQL maintenance
VACUUM ANALYZE dag_run;
VACUUM ANALYZE task_instance;
VACUUM ANALYZE log;
```

#### Clean Old Data
```python
# airflow.cfg
[core]
# Clean up old task instances
dagbag_import_timeout = 30
dag_file_processor_timeout = 50

# Use Airflow CLI
airflow db clean --clean-before-timestamp 2024-01-01 --tables dag_run,task_instance,log
```

### 2. Database Backups

#### Automated Backups
```bash
#!/bin/bash
# Daily backup script
DATE=$(date +%Y%m%d)
pg_dump -U airflow -d airflow | gzip > /backups/airflow_${DATE}.sql.gz

# Retention: Keep 30 days, weekly for 3 months, monthly for 1 year
```

#### Backup Verification
- Test restore procedures regularly
- Verify backup integrity
- Store backups in multiple locations

### 3. Connection Pooling

```python
# airflow.cfg
[core]
sql_alchemy_pool_size = 5
sql_alchemy_max_overflow = 10
sql_alchemy_pool_recycle = 1800  # 30 minutes
sql_alchemy_pool_pre_ping = True
```

---

## Resource Management

### 1. Task Resource Limits

```python
# In DAG definition
from airflow.operators.python import PythonOperator

task = PythonOperator(
    task_id='heavy_computation',
    python_callable=my_function,
    executor_config={
        "KubernetesExecutor": {
            "request_memory": "2Gi",
            "request_cpu": "1000m",
            "limit_memory": "4Gi",
            "limit_cpu": "2000m"
        }
    }
)
```

### 2. Queue Management

```python
# Use different queues for different workloads
task = PythonOperator(
    task_id='task',
    queue='high_priority',  # Separate worker pools
    pool='data_processing',  # Limit concurrent tasks
    pool_slots=5
)
```

### 3. Pools

```python
# Create resource pools
# Admin > Pools
# - Name: data_processing
# - Slots: 10
# - Description: Limits concurrent data processing tasks
```

---

## DAG Development Best Practices

### 1. Idempotency

```python
# Tasks should be idempotent
def process_data(**context):
    # Check if already processed
    if is_already_processed(context['ds']):
        return "Already processed"
    
    # Process data
    process(context['ds'])
    mark_as_processed(context['ds'])
```

### 2. Error Handling

```python
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule

task = PythonOperator(
    task_id='task',
    python_callable=my_function,
    retries=3,
    retry_delay=timedelta(minutes=5),
    on_failure_callback=send_alert,
    on_retry_callback=log_retry,
    trigger_rule=TriggerRule.ALL_DONE  # Run even if upstream fails
)
```

### 3. Task Dependencies

```python
# Use explicit dependencies
task1 >> task2 >> task3
# Or
task1.set_downstream(task2)
task2.set_upstream(task1)
```

### 4. Testing

```python
# Test DAGs before deployment
# 1. Syntax check
python dags/my_dag.py

# 2. Unit tests
pytest tests/test_dag.py

# 3. Integration tests
airflow tasks test my_dag task_id 2024-01-01
```

### 5. Version Control

- Store DAGs in Git
- Use CI/CD for deployment
- Tag releases
- Review DAGs before merging

---

## Deployment Strategies

### 1. Blue-Green Deployment

```bash
# Deploy new version to green environment
docker-compose -f docker-compose.green.yml up -d

# Test green environment
# Switch traffic when ready
# Keep blue as fallback
```

### 2. Rolling Updates

```yaml
# Kubernetes deployment strategy
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

### 3. Canary Deployment

- Deploy new DAG version to subset of workers
- Monitor for issues
- Gradually roll out to all workers

### 4. CI/CD Pipeline

```yaml
# .github/workflows/deploy-airflow.yml
name: Deploy Airflow DAGs
on:
  push:
    branches: [main]
    paths: ['airflow/dags/**']

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Validate DAGs
        run: |
          python -m py_compile airflow/dags/*.py
      - name: Deploy to Airflow
        run: |
          # Copy DAGs to Airflow server
          scp airflow/dags/*.py user@airflow-server:/opt/airflow/dags/
```

---

## Disaster Recovery

### 1. Backup Strategy

- **Database**: Daily full backups, hourly incremental
- **DAGs**: Version controlled in Git
- **Logs**: Stored in object storage (S3, GCS)
- **Configuration**: Version controlled

### 2. Recovery Procedures

#### Database Recovery
```bash
# Restore from backup
gunzip < /backups/airflow_20240101.sql.gz | psql -U airflow -d airflow

# Verify data integrity
airflow db check
```

#### DAG Recovery
```bash
# Restore from Git
git checkout <commit-hash>
# Or from backup
cp /backups/dags/*.py /opt/airflow/dags/
```

### 3. RTO/RPO Targets

- **RTO (Recovery Time Objective)**: 4 hours
- **RPO (Recovery Point Objective)**: 1 hour (last backup)

### 4. Testing Recovery

- Test restore procedures quarterly
- Document recovery steps
- Train team on recovery procedures

---

## Production Checklist

### Pre-Production

- [ ] Enable authentication and authorization
- [ ] Configure SSL/TLS certificates
- [ ] Set up secrets management
- [ ] Configure database backups
- [ ] Set up monitoring and alerting
- [ ] Configure log aggregation
- [ ] Set resource limits and quotas
- [ ] Enable high availability
- [ ] Document runbooks
- [ ] Set up CI/CD pipeline

### Ongoing Operations

- [ ] Monitor scheduler health
- [ ] Review and clean old data
- [ ] Update dependencies regularly
- [ ] Review and optimize DAGs
- [ ] Monitor resource usage
- [ ] Review security logs
- [ ] Test disaster recovery procedures
- [ ] Update documentation

### Performance Tuning

- [ ] Optimize database queries
- [ ] Tune connection pools
- [ ] Optimize DAG parsing
- [ ] Balance task distribution
- [ ] Monitor and adjust resource allocation

---

## Common Production Issues and Solutions

### 1. Scheduler Performance

**Issue**: Slow DAG parsing, scheduler lag

**Solutions**:
- Reduce DAG complexity
- Use `dag_processor_timeout`
- Increase scheduler resources
- Optimize imports in DAGs

### 2. Database Connection Exhaustion

**Issue**: Too many database connections

**Solutions**:
- Tune connection pool settings
- Use connection pooling
- Close connections properly
- Monitor connection usage

### 3. Task Queue Backlog

**Issue**: Tasks queued but not executing

**Solutions**:
- Scale workers horizontally
- Check worker health
- Review resource limits
- Optimize task execution time

### 4. Memory Issues

**Issue**: Out of memory errors

**Solutions**:
- Increase worker memory
- Optimize task memory usage
- Use task pools to limit concurrency
- Monitor memory usage

---

## Additional Resources

- [Airflow Official Documentation](https://airflow.apache.org/docs/)
- [Airflow Best Practices Guide](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- [Airflow Security Guide](https://airflow.apache.org/docs/apache-airflow/stable/security/index.html)
- [Airflow Production Deployment](https://airflow.apache.org/docs/apache-airflow/stable/production-deployment.html)

---

## Conclusion

Running Airflow in production requires careful planning around security, scalability, monitoring, and operational procedures. This guide provides a foundation, but each organization should adapt these practices to their specific needs, compliance requirements, and infrastructure constraints.

Regular reviews and updates of your production setup are essential as your workload and requirements evolve.

