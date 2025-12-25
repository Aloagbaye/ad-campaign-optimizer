#!/usr/bin/env python
"""
Script to run the Streamlit dashboard
"""

import subprocess
import sys
from pathlib import Path

def main():
    """Run the Streamlit dashboard"""
    project_root = Path(__file__).parent.parent
    dashboard_path = project_root / "dashboard" / "app.py"
    
    if not dashboard_path.exists():
        print(f"Error: Dashboard not found at {dashboard_path}")
        sys.exit(1)
    
    print("🚀 Starting Streamlit dashboard...")
    print(f"📁 Dashboard path: {dashboard_path}")
    print("\nThe dashboard will open in your browser at http://localhost:8501")
    print("Press Ctrl+C to stop the dashboard\n")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", str(dashboard_path)
        ])
    except KeyboardInterrupt:
        print("\n\n👋 Dashboard stopped. Goodbye!")
    except Exception as e:
        print(f"Error running dashboard: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

