"""
Single-command end-to-end runner for the Food Delivery Analysis project (HCI / NASSCOM).

Usage:
    python app.py              # Run full ETL, SQLite warehouse, verification, charts, notebook, reports & tests
    python app.py --serve      # Run full pipeline and serve interactive dashboard on http://127.0.0.1:8501
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "src"))

from build_notebook import build_notebook
from build_visuals_and_dashboard import run_visuals
from clean_data import clean_food_delivery_data
from generate_dataset import generate_dataset
from generate_reports import generate_reports
from verify_analysis import run_verification


def run_full_pipeline() -> None:
    print("=== [1/6] Generating Raw Food Delivery Dataset ===")
    generate_dataset()

    print("\n=== [2/6] Cleaning Data & Exporting Star Schema ===")
    clean_food_delivery_data()

    print("\n=== [3/6] Building SQL Warehouse & Verifying 5 Sample Restaurants ===")
    run_verification()

    print("\n=== [4/6] Generating EDA Figures & Interactive Dashboard ===")
    run_visuals()

    print("\n=== [5/6] Building Notebook & Markdown Reports ===")
    build_notebook()
    generate_reports()

    print("\n=== [6/6] Running Automated Acceptance & Edge-Case Tests ===")
    loader = unittest.TestLoader()
    suite = loader.discover(str(BASE_DIR / "tests"), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)

    print("\nPipeline completed successfully!")
    print(f"Interactive Dashboard: {BASE_DIR / 'dashboard' / 'food_delivery_dashboard.html'}")


def serve_dashboard(port: int = 8501) -> None:
    dash_dir = BASE_DIR / "dashboard"
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(dash_dir))
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"\nServing Food Delivery Dashboard at http://127.0.0.1:{port}/food_delivery_dashboard.html")
        print("Press Ctrl+C to stop.")
        httpd.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Food Delivery Analysis Runner")
    parser.add_argument("--serve", action="store_true", help="Serve the interactive dashboard locally after pipeline run")
    parser.add_argument("--serve-only", action="store_true", help="Serve the already-built dashboard without re-running ETL")
    parser.add_argument("--port", type=int, default=8501, help="Local HTTP server port (default: 8501)")
    args = parser.parse_args()

    if not args.serve_only:
        run_full_pipeline()
    if args.serve or args.serve_only:
        serve_dashboard(args.port)
