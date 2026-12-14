"""
Generate the Food Delivery Analysis Jupyter Notebook (notebooks/food_delivery_analysis.ipynb).
Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "notebooks" / "food_delivery_analysis.ipynb"


def build_notebook() -> Path:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = nbf.v4.new_notebook()

    cells = [
        nbf.v4.new_markdown_cell(
            "# Food Delivery Analysis — Python Cleaning, SQL Verification & Insights\n"
            "**Domain:** Travel, Transport & Food (HCI / NASSCOM Project #19)\n\n"
            "This notebook demonstrates:\n"
            "1. Loading raw food delivery order records.\n"
            "2. Handling **Key Test Cases**: duplicate orders, impossible/extreme delivery times, missing ratings, and formatting issues.\n"
            "3. Reconciling Python metrics against the Star Schema SQL warehouse.\n"
            "4. Verifying average delivery time and rating for **5 sample restaurants**.\n"
            "5. Listing **Top 10 restaurants** and summarizing **delay causes**."
        ),
        nbf.v4.new_code_cell(
            "import json\n"
            "import sqlite3\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n\n"
            "BASE_DIR = Path('..').resolve()\n"
            "RAW_PATH = BASE_DIR / 'data' / 'raw' / 'food_delivery_orders_raw.csv'\n"
            "CLEAN_PATH = BASE_DIR / 'data' / 'processed' / 'cleaned_food_delivery_orders.csv'\n"
            "DB_PATH = BASE_DIR / 'data' / 'processed' / 'food_delivery.db'\n\n"
            "raw_df = pd.read_csv(RAW_PATH)\n"
            "clean_df = pd.read_csv(CLEAN_PATH)\n"
            "print(f'Raw rows: {len(raw_df):,} | Clean rows: {len(clean_df):,}')"
        ),
        nbf.v4.new_code_cell(
            "# Inspect Data Quality Audit Metrics\n"
            "with open(BASE_DIR / 'data' / 'processed' / 'data_quality_metrics.json', encoding='utf-8') as f:\n"
            "    dq = json.load(f)\n"
            "pd.Series(dq, name='Audit Value').to_frame()"
        ),
        nbf.v4.new_code_cell(
            "# Verify 5 Sample Restaurants: Python vs SQLite Warehouse\n"
            "sample_ids = ['REST_001', 'REST_002', 'REST_004', 'REST_008', 'REST_011']\n"
            "py_check = (\n"
            "    clean_df[clean_df['restaurant_id'].isin(sample_ids)]\n"
            "    .groupby(['restaurant_id', 'restaurant_name'], as_index=False)\n"
            "    .agg(\n"
            "        orders=('order_id', 'count'),\n"
            "        py_avg_delivery_min=('delivery_time_min', 'mean'),\n"
            "        py_avg_rating=('restaurant_rating', 'mean'),\n"
            "    )\n"
            ")\n"
            "conn = sqlite3.connect(DB_PATH)\n"
            "sql_check = pd.read_sql_query('''\n"
            "    SELECT r.restaurant_id, ROUND(AVG(f.delivery_time_min), 2) AS sql_avg_delivery_min,\n"
            "           ROUND(AVG(f.restaurant_rating), 2) AS sql_avg_rating\n"
            "    FROM fact_orders f\n"
            "    JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id\n"
            "    WHERE r.restaurant_id IN ('REST_001','REST_002','REST_004','REST_008','REST_011')\n"
            "    GROUP BY r.restaurant_id\n"
            "''', conn)\n"
            "conn.close()\n"
            "merged = py_check.merge(sql_check, on='restaurant_id')\n"
            "merged['py_avg_delivery_min'] = merged['py_avg_delivery_min'].round(2)\n"
            "merged['py_avg_rating'] = merged['py_avg_rating'].round(2)\n"
            "merged"
        ),
        nbf.v4.new_code_cell(
            "# Top 10 Restaurants (minimum 50 orders)\n"
            "top10 = pd.read_csv(BASE_DIR / 'data' / 'processed' / 'sql_outputs' / 'top10_restaurants.csv')\n"
            "top10"
        ),
        nbf.v4.new_code_cell(
            "# Delay Causes Summary\n"
            "delay_causes = pd.read_csv(BASE_DIR / 'data' / 'processed' / 'sql_outputs' / 'delay_causes.csv')\n"
            "delay_causes"
        ),
        nbf.v4.new_code_cell(
            "# Quick Visual: Delivery Time vs Restaurant Rating\n"
            "rest_summary = pd.read_csv(BASE_DIR / 'data' / 'processed' / 'sql_outputs' / 'restaurant_performance.csv')\n"
            "fig, ax = plt.subplots(figsize=(8, 5))\n"
            "sns.scatterplot(data=rest_summary, x='avg_delivery_time_min', y='avg_restaurant_rating', hue='city', size='total_orders', sizes=(60, 260), ax=ax)\n"
            "ax.set_title('Restaurant Rating vs Average Delivery Time')\n"
            "ax.set_xlabel('Average Delivery Time (min)')\n"
            "ax.set_ylabel('Average Restaurant Rating')\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
    ]

    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.13",
        },
    }
    nbf.validate(nb)
    with NB_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"Notebook written: {NB_PATH}")
    return NB_PATH


if __name__ == "__main__":
    build_notebook()
