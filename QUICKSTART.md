# Quick Start Guide

Get up and running with the Ad Campaign Budget Optimizer in 5 minutes!

## Prerequisites

- Python 3.9 or higher
- pip (Python package manager)
- Git (optional, for version control)

## Step-by-Step Setup

### 1. Activate Virtual Environment

```bash
# Create virtual environment (if not already created)
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: This may take 2-3 minutes. If you encounter errors:
- **Prophet installation issues**: You may need C++ build tools (Windows) or Xcode Command Line Tools (macOS)
- **Other issues**: Try installing packages one by one to identify the problematic package

### 3. Verify Installation

```bash
python scripts/test_setup.py
```

You should see all green checkmarks ✅. If not, fix any issues before proceeding.

### 4. Generate Sample Data

```bash
python scripts/generate_sample_data.py
```

This creates `data/sample_campaign_data.csv` with 90 days of campaign data.

### 5. Initialize Database

```bash
python scripts/initialize_database.py
```

This creates `data/campaigns.db` and populates it with 1 year of historical data.

### 6. Explore the Data

```bash
python scripts/explore_data.py
```

This generates visualizations and statistics about the campaign data.

## What's Next?

1. **Read the Tutorial**: Follow [docs/PHASE_1.md](docs/PHASE_1.md) for detailed explanations
2. **Explore the Code**: Check out `src/data_simulator.py` and `src/database.py`
3. **Customize**: Modify `config.yaml` to adjust channel parameters
4. **Move to Phase 2**: Once comfortable with Phase 1, proceed to forecasting models

## Common Issues

### Issue: "Module not found" errors
**Solution**: Make sure you've activated the virtual environment and installed requirements

### Issue: Database errors
**Solution**: Ensure the `data/` directory exists and you have write permissions

### Issue: Import errors in scripts
**Solution**: Run scripts from the project root directory, not from within the scripts folder

## Project Structure Overview

```
ad-campaign-optimizer/
├── src/              # Core modules
├── scripts/          # Utility scripts (run these!)
├── data/             # Generated data and database
├── docs/             # Tutorial documentation
└── config.yaml       # Configuration file
```

## Need Help?

- Check [docs/PHASE_1.md](docs/PHASE_1.md) for detailed explanations
- Review [PROJECT_OUTLINE.md](PROJECT_OUTLINE.md) for the full project roadmap
- Read code comments in source files

## Success Criteria

You're ready to proceed when:
- ✅ `test_setup.py` passes all checks
- ✅ Sample data is generated successfully
- ✅ Database is initialized with data
- ✅ You understand the data structure

**Happy coding! 🚀**

