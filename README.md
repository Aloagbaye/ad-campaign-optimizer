# Ad Campaign Budget Optimizer

A comprehensive project-based learning tutorial that combines **time-series forecasting** and **constrained optimization** to optimize daily ad budget allocation across multiple channels (YouTube, Meta, Display).

## 🎯 Project Goal

Build an end-to-end ML system that:
- Forecasts CTR/conversions per campaign using multiple time-series models
- Optimizes daily budget allocation across channels with business constraints
- Provides interactive visualizations through a dashboard
- Automates daily optimization with scheduled batch inference

## 📚 Learning Outcomes

By completing this project, you will master:
- **Time-Series Forecasting**: Prophet, ETS, LightGBM
- **Optimization Under Constraints**: CVXPY, SciPy
- **Business-Aligned ML**: Translating business goals to ML objectives
- **Production ML Systems**: Airflow orchestration, batch inference
- **Full-Stack Data Science**: Data engineering, modeling, visualization, deployment

## 🛠 Tech Stack

- **Python 3.9+**
- **Forecasting**: Prophet, ETS (statsmodels), LightGBM
- **Optimization**: CVXPY, SciPy
- **Visualization**: Streamlit, Plotly, Matplotlib
- **Orchestration**: Apache Airflow
- **Database**: SQLite (PostgreSQL for production)
- **Cloud** (Optional): GCP Vertex AI

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd ad-campaign-optimizer

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Verify Setup

```bash
python scripts/test_setup.py
```

### 3. Generate Sample Data

```bash
# Generate sample campaign data
python scripts/generate_sample_data.py

# Initialize database with historical data
python scripts/initialize_database.py
```

### 4. Explore Data

```bash
# Visualize and analyze the data
python scripts/explore_data.py
```

## 📖 Tutorial Structure

This project is organized into 6 phases:

1. **Phase 1: Project Setup & Data Generation** ✅
   - Environment setup
   - Data simulation module
   - Database initialization
   - [Tutorial Guide](docs/PHASE_1.md)

2. **Phase 2: Time-Series Forecasting** (Coming Soon)
   - Prophet model
   - ETS model
   - LightGBM model
   - Model comparison and selection

3. **Phase 3: Budget Optimization** (Coming Soon)
   - Optimization problem formulation
   - CVXPY implementation
   - Constraint handling
   - Diminishing returns modeling

4. **Phase 4: Visualization Dashboard** (Coming Soon)
   - Streamlit app
   - Forecast visualization
   - Optimization results

5. **Phase 5: Production Pipeline** (Coming Soon)
   - Batch inference script
   - Airflow DAG
   - Model monitoring

6. **Phase 6: Advanced Topics** (Optional)
   - GCP Vertex AI integration
   - A/B testing framework
   - Real-time optimization API

See [PROJECT_OUTLINE.md](PROJECT_OUTLINE.md) for the complete project roadmap.

## 📁 Project Structure

```
ad-campaign-optimizer/
├── src/                    # Source code modules
│   ├── data_simulator.py   # Campaign data generation
│   ├── database.py         # SQL database operations
│   ├── forecasting.py      # Time-series models (Phase 2)
│   └── optimizer.py        # Budget optimization (Phase 3)
├── scripts/                # Utility scripts
│   ├── test_setup.py       # Verify installation
│   ├── generate_sample_data.py
│   ├── initialize_database.py
│   └── explore_data.py
├── notebooks/              # Jupyter notebooks (Phase 2)
├── dashboard/              # Streamlit dashboard (Phase 4)
├── airflow/                # Airflow DAGs (Phase 5)
│   └── dags/
├── data/                   # Data files and database
├── docs/                   # Tutorial documentation
│   └── PHASE_1.md
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
└── README.md
```

## 📦 Key Features

### Data Simulation
- Realistic multi-channel campaign data
- Day-of-week effects, seasonality, trends
- Diminishing returns modeling
- Channel-specific characteristics

### Forecasting Models
- **Prophet**: Facebook's time-series forecasting
- **ETS**: Exponential Smoothing
- **LightGBM**: Gradient boosting for time-series

### Optimization Engine
- Constrained optimization with CVXPY
- Business constraints (min/max spend, total budget)
- Diminishing returns consideration
- Expected ROI maximization

### Dashboard
- Interactive Streamlit app
- Forecast visualization
- Optimization recommendations
- Performance metrics

### Production Pipeline
- Automated daily optimization
- Airflow orchestration
- Model versioning
- Performance monitoring

## 🧪 Testing

```bash
# Run all tests (when implemented)
pytest tests/

# Run specific test file
pytest tests/test_forecasting.py
```

## 📊 Example Usage

### Generate Campaign Data

```python
from src.data_simulator import CampaignDataSimulator

simulator = CampaignDataSimulator()
data = simulator.generate_campaign_data(
    start_date="2024-01-01",
    end_date="2024-03-31"
)
```

### Query Database

```python
from src.database import CampaignDatabase

db = CampaignDatabase('data/campaigns.db')
data = db.get_campaign_data('2024-01-01', '2024-01-31', channel='meta')
stats = db.get_summary_stats('2024-01-01', '2024-01-31')
```

## 🎓 Learning Path

This project follows a structured learning path:

1. **Week 1**: Foundations (Setup, Data Generation)
2. **Week 2**: Forecasting (Multiple Models)
3. **Week 3**: Optimization (Constrained Optimization)
4. **Week 4**: Visualization (Dashboard)
5. **Week 5**: Production (Orchestration, Deployment)
6. **Week 6**: Advanced (Optional: Cloud, A/B Testing)

## 🤝 Contributing

This is a learning project. Feel free to:
- Add new features
- Improve documentation
- Fix bugs
- Share your results

## 📝 License

MIT License - See [LICENSE](LICENSE) file for details

## 🙏 Acknowledgments

This project combines concepts from:
- Time-series forecasting best practices
- Constrained optimization theory
- Production ML system design
- Business-aligned ML applications

## 📚 Resources

- [Prophet Documentation](https://facebook.github.io/prophet/)
- [CVXPY Tutorial](https://www.cvxpy.org/tutorial/)
- [Airflow Guide](https://airflow.apache.org/docs/)
- [Streamlit Docs](https://docs.streamlit.io/)

## 🚧 Status

- ✅ Phase 1: Complete
- 🚧 Phase 2-6: In Progress

**Ready to start?** Follow the [Phase 1 Tutorial](docs/PHASE_1.md)!

---

**Happy Learning! 🚀**
