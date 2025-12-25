# Ad Campaign Budget Optimizer - Project-Based Learning Tutorial

## 🎯 Project Goal

Build an end-to-end ML system that optimizes daily ad budget allocation across multiple channels (YouTube, Meta, Display) by combining time-series forecasting with constrained optimization to maximize ROI.

## 📚 Learning Objectives

By completing this project, you will:

- **Time-Series Forecasting**: Master multiple forecasting techniques (Prophet, ETS, LightGBM)
- **Optimization Under Constraints**: Learn to solve real-world optimization problems with business constraints
- **Business-Aligned ML**: Build ML systems that directly impact business metrics (ROAS, conversions)
- **Production ML**: Deploy models with batch inference pipelines using Airflow
- **Full-Stack Data Science**: Integrate forecasting, optimization, visualization, and automation

## 🛠 Tech Stack

- **Python** (Core language)
- **Prophet / ETS / LightGBM** (Time-series forecasting)
- **SciPy / CVXPY** (Optimization)
- **GCP Vertex AI** (Optional: Model deployment)
- **SQL** (Data storage and queries)
- **Streamlit** (Dashboard)
- **Apache Airflow** (Batch inference scheduling)

---

## 📋 Project Structure

```
ad-campaign-optimizer/
├── src/
│   ├── __init__.py
│   ├── data_simulator.py          # Multi-channel campaign data simulation
│   ├── forecasting.py             # Time-series forecasting models
│   ├── optimizer.py               # Budget allocation optimization
│   ├── database.py                # SQL database operations
│   └── utils.py                   # Helper functions
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_forecasting_models.ipynb
│   └── 03_optimization.ipynb
├── dashboard/
│   └── app.py                     # Streamlit dashboard
├── airflow/
│   └── dags/
│       └── budget_optimization_dag.py
├── tests/
│   ├── test_forecasting.py
│   ├── test_optimizer.py
│   └── test_data_simulator.py
├── data/
│   └── campaigns.db               # SQLite database
├── models/                        # Saved model artifacts
├── config.yaml                    # Configuration file
├── requirements.txt
├── README.md
└── PROJECT_OUTLINE.md             # This file
```

---

## 🚀 Step-by-Step Tutorial

### **Phase 1: Project Setup & Data Generation** (Week 1)

#### Step 1.1: Environment Setup
- [ ] Create virtual environment
- [ ] Install dependencies from `requirements.txt`
- [ ] Set up project structure
- [ ] Configure `config.yaml` with channel parameters

**Deliverable**: Working Python environment with all dependencies

#### Step 1.2: Data Simulation Module
- [ ] Implement `CampaignDataSimulator` class
- [ ] Simulate multi-channel campaigns (YouTube, Meta, Display)
- [ ] Add realistic patterns:
  - Day-of-week effects (weekends vs weekdays)
  - Seasonal trends
  - Diminishing returns (higher spend = lower efficiency)
  - Channel-specific characteristics
- [ ] Generate 90+ days of historical data

**Key Concepts**:
- Synthetic data generation for ML projects
- Realistic business metrics (CTR, CVR, ROAS)
- Time-series data structure

**Deliverable**: `src/data_simulator.py` that generates realistic campaign data

#### Step 1.3: Data Storage
- [ ] Set up SQLite database schema
- [ ] Create tables for campaigns, daily metrics, forecasts
- [ ] Implement data loading functions
- [ ] Store simulated data in database

**Deliverable**: `src/database.py` with SQL operations

---

### **Phase 2: Time-Series Forecasting** (Week 2)

#### Step 2.1: Data Exploration & Preprocessing
- [ ] Load and explore campaign data
- [ ] Visualize trends, seasonality, channel differences
- [ ] Handle missing values and outliers
- [ ] Create features (lag features, rolling statistics)

**Deliverable**: `notebooks/01_data_exploration.ipynb`

#### Step 2.2: Prophet Forecasting Model
- [ ] Implement Prophet for CTR/conversion forecasting
- [ ] Configure seasonality (weekly patterns)
- [ ] Train per-channel models
- [ ] Evaluate forecast accuracy (MAE, RMSE, MAPE)
- [ ] Generate 7-day forecasts

**Key Concepts**:
- Prophet's additive/multiplicative seasonality
- Holiday effects and special events
- Uncertainty intervals

**Deliverable**: Prophet model that forecasts conversions per campaign

#### Step 2.3: ETS (Exponential Smoothing) Model
- [ ] Implement ETS using `statsmodels`
- [ ] Compare with Prophet results
- [ ] Understand when ETS works better (simpler patterns)

**Deliverable**: ETS forecasting implementation

#### Step 2.4: LightGBM Time-Series Model
- [ ] Create time-series features (lags, rolling means, date features)
- [ ] Train LightGBM model per channel
- [ ] Tune hyperparameters
- [ ] Compare performance with Prophet and ETS

**Key Concepts**:
- Feature engineering for time-series
- Gradient boosting for forecasting
- Model selection criteria

**Deliverable**: LightGBM model with feature engineering pipeline

#### Step 2.5: Model Comparison & Selection
- [ ] Compare all three models (Prophet, ETS, LightGBM)
- [ ] Select best model per channel
- [ ] Create ensemble forecast (optional)
- [ ] Save best models for production

**Deliverable**: `src/forecasting.py` with unified forecasting interface

---

### **Phase 3: Budget Optimization** (Week 3)

#### Step 3.1: Understanding the Optimization Problem
- [ ] Define objective: Maximize total revenue (or conversions)
- [ ] Identify constraints:
  - Total daily budget limit
  - Minimum spend per channel (business requirements)
  - Maximum spend per channel (diminishing returns)
  - Predicted ROAS from forecasts
- [ ] Understand diminishing returns curve

**Key Concepts**:
- Constrained optimization
- Business constraints in ML
- ROI vs ROAS

#### Step 3.2: Build Optimization Function with CVXPY
- [ ] Set up optimization variables (spend per channel)
- [ ] Define objective function using forecasted ROAS
- [ ] Add constraints:
  ```python
  - Sum of spends = total budget
  - Min spend per channel
  - Max spend per channel
  - Diminishing returns (non-linear constraint)
  ```
- [ ] Solve optimization problem
- [ ] Handle edge cases (infeasible solutions)

**Key Concepts**:
- Convex optimization
- Linear vs non-linear constraints
- Solver selection (ECOS, SCS, OSQP)

**Deliverable**: `src/optimizer.py` with `optimize_budget_allocation()` function

#### Step 3.3: Alternative: SciPy Optimization
- [ ] Implement same problem using `scipy.optimize`
- [ ] Compare with CVXPY approach
- [ ] Understand trade-offs (speed, flexibility)

**Deliverable**: SciPy-based optimizer as alternative

#### Step 3.4: Diminishing Returns Modeling
- [ ] Model how efficiency decreases with spend
- [ ] Implement non-linear revenue function
- [ ] Test different diminishing returns curves
- [ ] Validate against historical data

**Key Concepts**:
- Non-linear optimization
- Business economics (marginal returns)
- Model validation

#### Step 3.5: Optimization Testing & Validation
- [ ] Test with different budget scenarios
- [ ] Validate constraints are respected
- [ ] Compare optimized allocation vs historical
- [ ] Calculate expected improvement in ROI

**Deliverable**: Test suite in `tests/test_optimizer.py`

---

### **Phase 4: Visualization Dashboard** (Week 4)

#### Step 4.1: Streamlit Dashboard Setup
- [ ] Create basic Streamlit app structure
- [ ] Set up navigation and layout
- [ ] Load data and models

**Deliverable**: Basic Streamlit app skeleton

#### Step 4.2: Forecast Visualization
- [ ] Display time-series forecasts per channel
- [ ] Show forecast confidence intervals
- [ ] Compare actual vs predicted
- [ ] Interactive date range selection

**Deliverable**: Forecast visualization page

#### Step 4.3: Optimization Results Dashboard
- [ ] Display current vs optimized budget allocation
- [ ] Show expected ROI improvement
- [ ] Visualize constraints (min/max spend)
- [ ] Interactive budget slider

**Deliverable**: Optimization results page

#### Step 4.4: Performance Metrics
- [ ] Channel performance comparison
- [ ] Historical ROAS trends
- [ ] Conversion funnel visualization
- [ ] Budget efficiency metrics

**Deliverable**: Complete dashboard in `dashboard/app.py`

---

### **Phase 5: Production Pipeline** (Week 5)

#### Step 5.1: Batch Inference Script
- [ ] Create script that:
  - Loads latest data from database
  - Runs forecasts for all channels
  - Optimizes budget allocation
  - Saves results to database
- [ ] Add error handling and logging
- [ ] Make script idempotent

**Deliverable**: `scripts/batch_inference.py`

#### Step 5.2: Airflow DAG Setup
- [ ] Install and configure Airflow
- [ ] Create DAG for daily budget optimization:
  - Task 1: Extract latest campaign data
  - Task 2: Run forecasting models
  - Task 3: Optimize budget allocation
  - Task 4: Save results to database
  - Task 5: Send notification (optional)
- [ ] Set up dependencies between tasks
- [ ] Configure scheduling (daily at 2 AM)

**Key Concepts**:
- Workflow orchestration
- Task dependencies
- Error handling and retries
- Airflow best practices

**Deliverable**: `airflow/dags/budget_optimization_dag.py`

#### Step 5.3: Model Versioning & Monitoring
- [ ] Implement model versioning
- [ ] Log forecast accuracy over time
- [ ] Set up alerts for model drift
- [ ] Create model performance dashboard

**Deliverable**: Model monitoring system

#### Step 5.4: Database Integration
- [ ] Create tables for forecasts and optimizations
- [ ] Implement data pipeline (ETL)
- [ ] Add data quality checks
- [ ] Optimize queries for dashboard

**Deliverable**: Production-ready database schema

---

### **Phase 6: Advanced Topics** (Week 6 - Optional)

#### Step 6.1: GCP Vertex AI Integration (Optional)
- [ ] Deploy forecasting models to Vertex AI
- [ ] Set up batch prediction jobs
- [ ] Integrate with Airflow
- [ ] Monitor model performance in GCP

**Deliverable**: Cloud-deployed models

#### Step 6.2: A/B Testing Framework
- [ ] Design experiment to test optimized allocations
- [ ] Implement statistical significance testing
- [ ] Measure actual vs predicted improvements

**Deliverable**: A/B testing implementation

#### Step 6.3: Real-Time Optimization
- [ ] Build API for real-time budget recommendations
- [ ] Implement caching for fast responses
- [ ] Add rate limiting and authentication

**Deliverable**: REST API for budget optimization

---

## 📦 Final Deliverables Checklist

### Core Deliverables
- [x] **Forecast CTR/conversions per campaign** - Prophet, ETS, LightGBM models
- [x] **Optimization function** - Inputs: budget, expected ROI; Output: optimal spend per campaign
- [x] **Visual dashboard** - Streamlit app with forecasts and optimization results
- [x] **Scheduled batch inference** - Airflow DAG for daily optimization

### Additional Deliverables
- [ ] **Documentation** - README with setup instructions
- [ ] **Tests** - Unit tests for core functions
- [ ] **Notebooks** - Exploratory analysis and model development
- [ ] **Database schema** - SQL schema for production use

---

## 🎓 Learning Path Summary

### Week 1: Foundations
- Project setup
- Data simulation
- SQL basics

### Week 2: Forecasting
- Time-series analysis
- Prophet, ETS, LightGBM
- Model evaluation

### Week 3: Optimization
- Constrained optimization
- CVXPY/SciPy
- Business constraints

### Week 4: Visualization
- Streamlit dashboard
- Interactive visualizations
- Data storytelling

### Week 5: Production
- Airflow orchestration
- Batch inference
- Model deployment

### Week 6: Advanced (Optional)
- Cloud deployment
- A/B testing
- Real-time systems

---

## 🔧 Key Skills Developed

1. **Time-Series Forecasting**
   - Multiple model types (statistical, ML-based)
   - Seasonality detection and modeling
   - Forecast evaluation metrics

2. **Optimization Under Constraints**
   - Linear and non-linear optimization
   - Constraint formulation
   - Solver selection and tuning

3. **Business-Aligned ML**
   - Translating business goals to ML objectives
   - Incorporating domain knowledge
   - Measuring business impact

4. **Production ML Systems**
   - Workflow orchestration
   - Batch inference pipelines
   - Model monitoring and versioning

5. **Full-Stack Data Science**
   - Data engineering (ETL, SQL)
   - Model development
   - Visualization and dashboards
   - Deployment and automation

---

## 📊 Success Metrics

Your project is successful if you can:

1. ✅ Generate accurate 7-day forecasts for each channel (MAPE < 15%)
2. ✅ Optimize budget allocation that respects all constraints
3. ✅ Show expected ROI improvement of 10%+ vs current allocation
4. ✅ Deploy automated daily optimization pipeline
5. ✅ Create interactive dashboard for stakeholders

---

## 🚨 Common Challenges & Solutions

### Challenge 1: Forecast Accuracy
**Problem**: Models perform poorly on certain channels  
**Solution**: 
- Try different models per channel
- Add more features (holidays, promotions)
- Ensemble multiple models

### Challenge 2: Optimization Infeasibility
**Problem**: No solution found for given constraints  
**Solution**:
- Relax constraints gradually
- Check constraint logic
- Add slack variables

### Challenge 3: Diminishing Returns Modeling
**Problem**: Hard to model non-linear revenue function  
**Solution**:
- Use piecewise linear approximation
- Fit curve to historical data
- Start simple, iterate

### Challenge 4: Airflow Setup
**Problem**: Complex Airflow configuration  
**Solution**:
- Use Docker for local development
- Start with simple DAG
- Test tasks individually

---

## 📚 Additional Resources

- **Prophet Documentation**: https://facebook.github.io/prophet/
- **CVXPY Tutorial**: https://www.cvxpy.org/tutorial/
- **Airflow Guide**: https://airflow.apache.org/docs/
- **Streamlit Docs**: https://docs.streamlit.io/
- **Time-Series Forecasting**: "Forecasting: Principles and Practice" by Hyndman

---

## 🎯 Next Steps After Completion

1. **Deploy to Production**: Move from SQLite to PostgreSQL, deploy to cloud
2. **Add More Channels**: Extend to TikTok, Google Ads, etc.
3. **Real-Time Updates**: Implement streaming data pipeline
4. **Advanced Features**: Multi-objective optimization, risk constraints
5. **MLOps**: Add MLflow for experiment tracking, model registry

---

## 💡 Project Variations

- **E-commerce Focus**: Optimize for different product categories
- **Geographic Optimization**: Allocate budget across regions
- **Multi-Campaign**: Optimize within each channel's sub-campaigns
- **Dynamic Pricing**: Include bid optimization in the model

---

**Ready to start? Begin with Phase 1, Step 1.1!** 🚀

