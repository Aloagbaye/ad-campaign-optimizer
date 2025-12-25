# Setup script for Airflow (Windows PowerShell)

Write-Host "🚀 Setting up Apache Airflow for Budget Optimization Pipeline" -ForegroundColor Cyan
Write-Host "==============================================================" -ForegroundColor Cyan

# Set Airflow UID
$env:AIRFLOW_UID = "50000"
Write-Host "✅ Set AIRFLOW_UID=$env:AIRFLOW_UID" -ForegroundColor Green

# Navigate to airflow directory
$airflowDir = Join-Path $PSScriptRoot "..\airflow"
Set-Location $airflowDir

# Check if Docker is running
try {
    docker info | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running. Please start Docker and try again." -ForegroundColor Red
    exit 1
}

# Start services
Write-Host ""
Write-Host "📦 Starting Airflow services..." -ForegroundColor Yellow
docker-compose up -d

# Wait for services to be ready
Write-Host ""
Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Initialize database (if needed)
Write-Host ""
Write-Host "🗄️  Initializing Airflow database..." -ForegroundColor Yellow
docker-compose exec -T api-server airflow db init 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Database already initialized" -ForegroundColor Gray
}

# Create admin user (if needed)
Write-Host ""
Write-Host "👤 Creating admin user..." -ForegroundColor Yellow
docker-compose exec -T api-server airflow users create `
    --username admin `
    --firstname Admin `
    --lastname User `
    --role Admin `
    --email admin@example.com `
    --password admin 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Admin user already exists" -ForegroundColor Gray
}

Write-Host ""
Write-Host "✅ Airflow setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "🌐 Access Airflow UI at: http://localhost:8080" -ForegroundColor Cyan
Write-Host "   Username: admin" -ForegroundColor White
Write-Host "   Password: admin" -ForegroundColor White
Write-Host ""
Write-Host "📋 Next steps:" -ForegroundColor Yellow
Write-Host "   1. Open http://localhost:8080 in your browser" -ForegroundColor White
Write-Host "   2. Find 'budget_optimization_dag' in the DAGs list" -ForegroundColor White
Write-Host "   3. Toggle it ON (unpause)" -ForegroundColor White
Write-Host "   4. Trigger manually or wait for scheduled run (2 AM daily)" -ForegroundColor White
Write-Host ""

