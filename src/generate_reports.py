"""
Generate Data Quality Report (reports/data_quality_report.md)
and Executive Insights Summary (reports/insights_summary.md)
directly from verified pipeline outputs.

Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


def df_to_md(df: pd.DataFrame) -> str:
    """Render a DataFrame as a GitHub-flavored Markdown table without extra deps."""
    headers = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in df.iterrows():
        vals = [str(row[c]) for c in df.columns]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def generate_reports() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    sql_out = PROCESSED_DIR / "sql_outputs"

    with (PROCESSED_DIR / "data_quality_metrics.json").open(encoding="utf-8") as f:
        dq = json.load(f)
    with (PROCESSED_DIR / "verification_summary.json").open(encoding="utf-8") as f:
        ver = json.load(f)

    sample5 = pd.read_csv(sql_out / "verification_5_restaurants.csv")
    top10 = pd.read_csv(sql_out / "top10_restaurants.csv")
    delay_df = pd.read_csv(sql_out / "delay_causes.csv")
    city_df = pd.read_csv(sql_out / "city_summary.csv")

    # 1. Data Quality Report
    dq_report = f"""# Data Quality & Reconciliation Report — Food Delivery Analysis

## 1. Row-Count Reconciliation
| Stage / Audit Category | Row Count | Disposition / Rule |
| :--- | ---: | :--- |
| **Raw Input Dataset** (`food_delivery_orders_raw.csv`) | {dq['raw_row_count']:,} | Source ingestion |
| **Duplicate Orders Removed** (`quarantine_duplicates.csv`) | -{dq['duplicate_orders_removed']:,} | Deduplicated on `order_id` (keep first valid) |
| **Invalid / Missing Delivery Time** (`quarantine_invalid_delivery_time.csv`) | -{dq['invalid_delivery_time_removed']:,} | Quarantined `delivery_time_min IS NULL` or `<= 0` |
| **Extreme Delivery Outliers** (`quarantine_extreme_delivery_outliers.csv`) | -{dq['extreme_delivery_outliers_removed']:,} | Quarantined `delivery_time_min > {dq['max_valid_delivery_threshold_min']}` min (IQR upper fence: {dq['iqr_upper_bound_min']} min) |
| **Clean Analytical Dataset** (`cleaned_food_delivery_orders.csv`) | **{dq['clean_row_count']:,}** | Reconciled exact (`{ver['row_count_reconciled_raw_to_clean']}`) |
| **SQL Warehouse `fact_orders`** (`food_delivery.db`) | **{ver['sql_orders']:,}** | Reconciled exact (`{ver['row_count_reconciled_clean_to_sql']}`) |

## 2. Key Test Cases Handling Summary
1. **Missing Ratings**:
   - Missing `restaurant_rating`: **{dq['missing_restaurant_rating_count']}** clean orders
   - Missing `delivery_rating`: **{dq['missing_delivery_rating_count']}** clean orders
   - Missing both ratings: **{dq['missing_both_ratings_count']}** clean orders
   - **Rule**: Orders with missing ratings are **retained** for delivery-time and SLA analysis (with `has_restaurant_rating` / `has_delivery_rating` flags) and naturally excluded from rating averages (`NULL` ignored by both `pandas.mean()` and SQL `AVG()`).
2. **Very Long / Impossible Delivery Times**:
   - Negative, zero, or blank delivery times (**{dq['invalid_delivery_time_removed']}** rows) were quarantined to prevent downward distortion of mean delivery time.
   - Extreme outliers exceeding **{dq['max_valid_delivery_threshold_min']} minutes** (**{dq['extreme_delivery_outliers_removed']}** rows; statistical IQR upper bound = **{dq['iqr_upper_bound_min']} min**) were quarantined to `quarantine_extreme_delivery_outliers.csv` so restaurant operational averages reflect realistic service performance.
3. **Duplicate Orders**:
   - **{dq['duplicate_orders_removed']}** duplicate `order_id` rows were detected and quarantined to `quarantine_duplicates.csv`.
4. **Text Standardization**:
   - **{dq['standardized_text_rows']}** raw records had leading/trailing whitespace or casing inconsistencies normalized (`city`, `cuisine`, `weather_condition`, `traffic_density`).

## 3. Five-Restaurant Independent Verification (Python vs SQL)
{df_to_md(sample5)}

- **All 5 sample restaurants matched within rounding tolerance**: `{ver['all_5_sample_restaurants_matched']}`
"""
    (REPORTS_DIR / "data_quality_report.md").write_text(dq_report, encoding="utf-8")

    # 2. Insights Summary
    delayed_only = delay_df[delay_df["delay_cause"] != "On Time"]
    top_cause = delayed_only.iloc[0]
    top_rest = top10.iloc[0]
    fastest_city = city_df.sort_values("avg_delivery_time_min").iloc[0]

    insights_report = f"""# Executive Insights Summary — Food Delivery Analysis

## 1. Headline Operational KPIs ({ver['clean_orders']:,} Clean Orders)
- **Overall Average Delivery Time:** `{ver['overall_avg_delivery_min']}` minutes
- **Overall Average Restaurant Rating:** `{ver['overall_avg_restaurant_rating']} / 5.0`
- **Overall On-Time SLA Rate:** `{ver['overall_on_time_pct']}%`
- **Total Net Order Revenue:** `INR {ver['total_revenue_inr']:,.2f}`

## 2. Top 10 Restaurants Leaderboard (Minimum 50 Orders)
Top performer: **{top_rest['restaurant_name']}** ({top_rest['city']}, {top_rest['cuisine']}) with **{top_rest['avg_restaurant_rating']}** rating and **{top_rest['avg_delivery_time_min']} min** average delivery time ({top_rest['on_time_pct']}% on-time).

{df_to_md(top10[['quality_rank', 'restaurant_name', 'city', 'cuisine', 'total_orders', 'avg_restaurant_rating', 'avg_delivery_time_min', 'on_time_pct']])}

## 3. Delay Causes Summary
The single largest operational driver of late deliveries is **{top_cause['delay_cause']}** ({int(top_cause['order_count']):,} orders, **{top_cause['pct_of_all_orders']}%** of all orders, averaging **+{top_cause['avg_delay_minutes']} min** past SLA).

{df_to_md(delay_df)}

## 4. City-Level Performance
Fastest average delivery city: **{fastest_city['city']}** (**{fastest_city['avg_delivery_time_min']} min**, **{fastest_city['on_time_pct']}%** on-time SLA).

{df_to_md(city_df)}

## 5. Key Visuals
- `reports/figures/01_top10_restaurants.png`
- `reports/figures/02_delay_causes_breakdown.png`
- `reports/figures/03_delivery_time_distribution.png`
- `reports/figures/04_weather_traffic_heatmap.png`
- `reports/figures/05_hourly_order_and_delay_trend.png`

## 6. Actionable Recommendations
1. **Dynamic Rider Pre-Positioning During Peak Surge (12–13h & 19–21h):** Shift idle riders toward high-demand hubs 20 minutes prior to peak windows to curb `Heavy Traffic` and `Peak Hour Surge` delays.
2. **Weather-Aware SLA Buffers:** Automatically add a dynamic +8 to +15 minute SLA buffer during `Rainy` and `Stormy` conditions to protect customer rating expectations.
3. **Kitchen Prep Optimization for Low-SLA Partners:** Target restaurants with prep times > 22 min for staggered rider dispatch so riders do not wait at pickup counters.
"""
    (REPORTS_DIR / "insights_summary.md").write_text(insights_report, encoding="utf-8")
    print("Generated reports/data_quality_report.md and reports/insights_summary.md")


if __name__ == "__main__":
    generate_reports()
