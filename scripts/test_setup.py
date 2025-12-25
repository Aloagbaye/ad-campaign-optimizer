"""
Test Setup Script
Verify that all dependencies are installed correctly
"""

import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def test_imports():
    """Test all required imports"""
    print("Testing imports...")
    
    try:
        import pandas as pd
        print(f"✅ pandas {pd.__version__}")
    except ImportError as e:
        print(f"❌ pandas: {e}")
        return False
    
    try:
        import numpy as np
        print(f"✅ numpy {np.__version__}")
    except ImportError as e:
        print(f"❌ numpy: {e}")
        return False
    
    try:
        from prophet import Prophet
        print("✅ prophet")
    except ImportError as e:
        print(f"❌ prophet: {e}")
        return False
    
    try:
        import statsmodels
        print(f"✅ statsmodels {statsmodels.__version__}")
    except ImportError as e:
        print(f"❌ statsmodels: {e}")
        return False
    
    try:
        import lightgbm as lgb
        print(f"✅ lightgbm {lgb.__version__}")
    except ImportError as e:
        print(f"❌ lightgbm: {e}")
        return False
    
    try:
        import cvxpy as cp
        print(f"✅ cvxpy {cp.__version__}")
    except ImportError as e:
        print(f"❌ cvxpy: {e}")
        return False
    
    try:
        import scipy
        print(f"✅ scipy {scipy.__version__}")
    except ImportError as e:
        print(f"❌ scipy: {e}")
        return False
    
    try:
        import streamlit as st
        print(f"✅ streamlit")
    except ImportError as e:
        print(f"❌ streamlit: {e}")
        return False
    
    try:
        import yaml
        print("✅ pyyaml")
    except ImportError as e:
        print(f"❌ pyyaml: {e}")
        return False
    
    try:
        import sqlite3
        print("✅ sqlite3 (built-in)")
    except ImportError as e:
        print(f"❌ sqlite3: {e}")
        return False
    
    return True


def test_modules():
    """Test project modules"""
    print("\nTesting project modules...")
    
    try:
        from src.data_simulator import CampaignDataSimulator
        print("✅ data_simulator module")
    except Exception as e:
        print(f"❌ data_simulator: {e}")
        return False
    
    try:
        from src.database import CampaignDatabase
        print("✅ database module")
    except Exception as e:
        print(f"❌ database: {e}")
        return False
    
    return True


def test_config():
    """Test configuration file"""
    print("\nTesting configuration...")
    
    import os
    if os.path.exists('config.yaml'):
        print("✅ config.yaml exists")
        try:
            import yaml
            with open('config.yaml', 'r') as f:
                config = yaml.safe_load(f)
            print("✅ config.yaml is valid YAML")
            if 'channels' in config:
                print(f"✅ Found {len(config['channels'])} channels in config")
        except Exception as e:
            print(f"❌ config.yaml error: {e}")
            return False
    else:
        print("❌ config.yaml not found")
        return False
    
    return True


def main():
    """Run all tests"""
    print("=" * 60)
    print("Setup Verification")
    print("=" * 60)
    
    all_passed = True
    
    # Test imports
    if not test_imports():
        all_passed = False
    
    # Test modules
    if not test_modules():
        all_passed = False
    
    # Test config
    if not test_config():
        all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All tests passed! Setup is complete.")
        print("\nNext steps:")
        print("  1. Run: python scripts/generate_sample_data.py")
        print("  2. Run: python scripts/initialize_database.py")
        print("  3. Follow docs/PHASE_1.md tutorial")
    else:
        print("❌ Some tests failed. Please fix the issues above.")
        print("\nCommon fixes:")
        print("  - Run: pip install -r requirements.txt")
        print("  - Check that config.yaml exists")
        print("  - Verify Python version is 3.9+")
    print("=" * 60)


if __name__ == "__main__":
    main()

