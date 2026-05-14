# Ad Campaign Budget Optimizer

An intelligent system that combines **time-series forecasting** and **constrained optimization** to maximize ROI on daily ad spend across multiple channels — YouTube, Meta, and Display.

---

## The Problem

Digital advertising budgets are routinely misallocated. Marketing teams distribute spend based on intuition, historical averages, or fixed rules — leaving significant performance on the table. Without a systematic approach, budgets don't account for channel-specific seasonality, diminishing returns, or shifting conversion patterns.

The result: wasted spend, missed revenue, and slow reaction to market changes.

---

## The Solution

The Ad Campaign Budget Optimizer automates and optimizes daily budget allocation using a two-stage ML pipeline:

1. **Forecast** — predict CTR and conversion rates per channel using ensemble time-series models
2. **Optimize** — allocate budget across channels to maximize expected ROI, subject to real business constraints

This turns a manual, error-prone process into a data-driven system that runs daily with minimal human intervention.

---

## Capabilities

**Forecasting Engine**
- Multi-model ensemble: Prophet, ETS (Exponential Smoothing), LightGBM
- Captures seasonality, day-of-week effects, and long-term trends
- Automated model selection based on validation performance

**Optimization Engine**
- Constrained optimization via CVXPY
- Enforces min/max spend per channel and total budget caps
- Models diminishing returns to avoid over-concentration
- Maximizes expected return on ad spend (ROAS)

**Interactive Dashboard**
- Streamlit-based UI for daily recommendations and performance tracking
- Forecast visualization by channel
- Budget allocation breakdowns and ROI projections

**Automated Pipeline**
- Daily batch inference via Apache Airflow
- Model versioning and drift monitoring
- Pluggable architecture for additional channels or constraints

---

## Tech Stack

| Layer | Technology |
|---|---|
| Forecasting | Prophet, statsmodels (ETS), LightGBM |
| Optimization | CVXPY, SciPy |
| Visualization | Streamlit, Plotly |
| Orchestration | Apache Airflow |
| Database | SQLite / PostgreSQL |
| Language | Python 3.9+ |
| Cloud (optional) | GCP Vertex AI |

---

## Project Structure

```
ad-campaign-optimizer/
├── src/
│   ├── data_simulator.py     # Campaign data generation
│   ├── database.py           # Database operations
│   ├── forecasting.py        # Time-series models
│   └── optimizer.py          # Budget optimization engine
├── scripts/                  # Setup and utility scripts
├── notebooks/                # Exploratory analysis
├── dashboard/                # Streamlit application
├── airflow/dags/             # Orchestration DAGs
├── data/                     # Campaign data and database
├── docs/                     # Phase documentation
├── config.yaml               # System configuration
└── requirements.txt
```

---

## Getting Started

```bash
git clone <your-repo-url>
cd ad-campaign-optimizer
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python scripts/test_setup.py
```

Generate sample data and initialize the database:

```bash
python scripts/generate_sample_data.py
python scripts/initialize_database.py
```

---

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, data generation, database | Complete |
| 2 | Time-series forecasting models | In Progress |
| 3 | Budget optimization engine | Planned |
| 4 | Visualization dashboard | Planned |
| 5 | Production pipeline & orchestration | Planned |
| 6 | Cloud deployment, A/B testing API | Planned |

See [PROJECT_OUTLINE.md](PROJECT_OUTLINE.md) for the full roadmap.

---

## License

MIT — see [LICENSE](LICENSE) for details.
