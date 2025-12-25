#!/bin/bash
# Setup script for Airflow (Linux/Mac)

set -e

echo "🚀 Setting up Apache Airflow for Budget Optimization Pipeline"
echo "=============================================================="

# Set Airflow UID
export AIRFLOW_UID=$(id -u)
echo "✅ Set AIRFLOW_UID=$AIRFLOW_UID"

# Navigate to airflow directory
cd "$(dirname "$0")/../airflow" || exit

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

echo "✅ Docker is running"

# Start services
echo ""
echo "📦 Starting Airflow services..."
docker-compose up -d

# Wait for services to be ready
echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Initialize database (if needed)
echo ""
echo "🗄️  Initializing Airflow database..."
docker-compose exec -T api-server airflow db init || echo "Database already initialized"

# Create admin user (if needed)
echo ""
echo "👤 Creating admin user..."
docker-compose exec -T api-server airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password admin \
    || echo "Admin user already exists"

echo ""
echo "✅ Airflow setup complete!"
echo ""
echo "🌐 Access Airflow UI at: http://localhost:8080"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "📋 Next steps:"
echo "   1. Open http://localhost:8080 in your browser"
echo "   2. Find 'budget_optimization_dag' in the DAGs list"
echo "   3. Toggle it ON (unpause)"
echo "   4. Trigger manually or wait for scheduled run (2 AM daily)"
echo ""

