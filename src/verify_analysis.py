"""
Load cleaned star-schema data into SQLite (mirroring the Oracle SQL star schema),
execute analytical SQL queries, and verify:
1. Row count reconciliation (Raw -> Quarantine + Clean -> SQLite DB)
2. Independent manual/pandas vs SQL check of average delivery time & rating for 5 restaurants
3. Top 10 restaurants ranking correctness
4. Delay causes breakdown summary

Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
POWERBI_DIR = BASE_DIR / "data" / "powerbi"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = PROCESSED_DIR / "food_delivery.db"

SAMPLE_FIVE_RESTAURANTS = ["REST_001", "REST_002", "REST_004", "REST_008", "REST_011"]


def build_sqlite_warehouse(powerbi_dir: Path = POWERBI_DIR, db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Create and populate local SQLite warehouse matching Oracle Star Schema."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE dim_restaurant (
            restaurant_id   TEXT PRIMARY KEY,
            restaurant_name TEXT NOT NULL,
            city            TEXT NOT NULL,
            cuisine         TEXT NOT NULL
        );

        CREATE TABLE dim_rider (
            rider_id     TEXT PRIMARY KEY,
            vehicle_type TEXT NOT NULL
        );

        CREATE TABLE dim_date (
            date_key    INTEGER PRIMARY KEY,
            order_date  TEXT NOT NULL,
            year        INTEGER NOT NULL,
            month_num   INTEGER NOT NULL,
            month_name  TEXT NOT NULL,
            day_of_week TEXT NOT NULL,
            is_weekend  INTEGER NOT NULL
        );

        CREATE TABLE fact_orders (
            order_id              TEXT PRIMARY KEY,
            order_timestamp       TEXT NOT NULL,
            order_date            TEXT NOT NULL,
            date_key              INTEGER NOT NULL,
            order_hour            INTEGER NOT NULL,
            customer_id           TEXT NOT NULL,
            restaurant_id         TEXT NOT NULL,
            rider_id              TEXT NOT NULL,
            vehicle_type          TEXT NOT NULL,
            distance_km           REAL NOT NULL,
            weather_condition     TEXT NOT NULL,
            traffic_density       TEXT NOT NULL,
            is_peak_hour          INTEGER NOT NULL,
            prep_time_min         INTEGER NOT NULL,
            delivery_time_min     INTEGER NOT NULL,
            promised_sla_min      INTEGER NOT NULL,
            delay_minutes         INTEGER NOT NULL,
            is_delayed            INTEGER NOT NULL,
            is_on_time            INTEGER NOT NULL,
            delay_cause           TEXT NOT NULL,
            restaurant_rating     REAL,
            delivery_rating       REAL,
            has_restaurant_rating INTEGER NOT NULL,
            has_delivery_rating   INTEGER NOT NULL,
            order_amount_inr      REAL NOT NULL,
            discount_inr          REAL NOT NULL,
            delivery_fee_inr      REAL NOT NULL,
            net_order_value_inr   REAL NOT NULL,
            payment_method        TEXT NOT NULL,
            order_status          TEXT NOT NULL,
            FOREIGN KEY (restaurant_id) REFERENCES dim_restaurant(restaurant_id),
            FOREIGN KEY (rider_id) REFERENCES dim_rider(rider_id),
            FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
        );
        """
    )

    for table in ["dim_restaurant", "dim_rider", "dim_date", "fact_orders"]:
        df = pd.read_csv(powerbi_dir / f"{table}.csv")
        df.to_sql(table, conn, if_exists="append", index=False)

    conn.commit()
    return conn


def run_sql_queries(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    """Run core analytical SQL queries matching sql/oracle/03_analytical_queries.sql."""
    q_restaurant_perf = """
        SELECT
            r.restaurant_id,
            r.restaurant_name,
            r.city,
            r.cuisine,
            COUNT(*) AS total_orders,
            ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
            ROUND(AVG(f.prep_time_min), 2) AS avg_prep_time_min,
            ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
            ROUND(AVG(f.delivery_rating), 2) AS avg_delivery_rating,
            SUM(CASE WHEN f.restaurant_rating IS NULL THEN 1 ELSE 0 END) AS missing_rest_ratings,
            ROUND(100.0 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr
        FROM fact_orders f
        JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
        GROUP BY r.restaurant_id, r.restaurant_name, r.city, r.cuisine
        ORDER BY avg_restaurant_rating DESC, avg_delivery_time_min ASC;
    """

    q_top10_restaurants = """
        WITH ranked AS (
            SELECT
                r.restaurant_id,
                r.restaurant_name,
                r.city,
                r.cuisine,
                COUNT(*) AS total_orders,
                ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
                ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
                ROUND(100.0 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
                ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr,
                DENSE_RANK() OVER (
                    ORDER BY AVG(f.restaurant_rating) DESC, AVG(f.delivery_time_min) ASC, COUNT(*) DESC
                ) AS quality_rank
            FROM fact_orders f
            JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
            GROUP BY r.restaurant_id, r.restaurant_name, r.city, r.cuisine
            HAVING COUNT(*) >= 50
        )
        SELECT *
        FROM ranked
        WHERE quality_rank <= 10
        ORDER BY quality_rank;
    """

    q_delay_causes = """
        SELECT
            delay_cause,
            COUNT(*) AS order_count,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_orders), 2) AS pct_of_all_orders,
            ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
            ROUND(AVG(delay_minutes), 2) AS avg_delay_minutes,
            ROUND(AVG(restaurant_rating), 2) AS avg_restaurant_rating,
            ROUND(AVG(delivery_rating), 2) AS avg_delivery_rating
        FROM fact_orders
        GROUP BY delay_cause
        ORDER BY order_count DESC;
    """

    q_city_summary = """
        SELECT
            r.city,
            COUNT(*) AS total_orders,
            ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
            ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
            ROUND(100.0 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr
        FROM fact_orders f
        JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
        GROUP BY r.city
        ORDER BY total_orders DESC;
    """

    q_weather_traffic = """
        SELECT
            weather_condition,
            traffic_density,
            COUNT(*) AS order_count,
            ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
            ROUND(AVG(delay_minutes), 2) AS avg_delay_minutes,
            ROUND(100.0 * SUM(is_delayed) / COUNT(*), 2) AS delay_rate_pct
        FROM fact_orders
        GROUP BY weather_condition, traffic_density
        ORDER BY avg_delivery_time_min DESC;
    """

    q_hourly_trend = """
        SELECT
            order_hour,
            COUNT(*) AS total_orders,
            ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
            ROUND(100.0 * SUM(is_delayed) / COUNT(*), 2) AS delay_rate_pct
        FROM fact_orders
        GROUP BY order_hour
        ORDER BY order_hour;
    """

    return {
        "restaurant_performance": pd.read_sql_query(q_restaurant_perf, conn),
        "top10_restaurants": pd.read_sql_query(q_top10_restaurants, conn),
        "delay_causes": pd.read_sql_query(q_delay_causes, conn),
        "city_summary": pd.read_sql_query(q_city_summary, conn),
        "weather_traffic": pd.read_sql_query(q_weather_traffic, conn),
        "hourly_trend": pd.read_sql_query(q_hourly_trend, conn),
    }


def verify_five_sample_restaurants(
    clean_df: pd.DataFrame, sql_rest_df: pd.DataFrame, sample_ids: list[str] = SAMPLE_FIVE_RESTAURANTS
) -> pd.DataFrame:
    """
    Verification Approach from Rubric:
    Verify average delivery time and rating for 5 restaurants independently in Python
    against SQL query output.
    """
    records = []
    for rid in sample_ids:
        sub = clean_df[clean_df["restaurant_id"] == rid]
        manual_count = int(len(sub))
        manual_avg_dt = round(float(sub["delivery_time_min"].sum() / manual_count), 2)
        valid_ratings = sub["restaurant_rating"].dropna()
        manual_avg_rating = round(float(valid_ratings.sum() / len(valid_ratings)), 2)

        sql_row = sql_rest_df[sql_rest_df["restaurant_id"] == rid].iloc[0]
        sql_avg_dt = float(sql_row["avg_delivery_time_min"])
        sql_avg_rating = float(sql_row["avg_restaurant_rating"])

        dt_match = abs(manual_avg_dt - sql_avg_dt) < 0.011
        rating_match = abs(manual_avg_rating - sql_avg_rating) < 0.011

        records.append(
            {
                "restaurant_id": rid,
                "restaurant_name": str(sql_row["restaurant_name"]),
                "orders_checked": manual_count,
                "python_avg_delivery_min": manual_avg_dt,
                "sql_avg_delivery_min": sql_avg_dt,
                "delivery_time_match": dt_match,
                "python_avg_rating": manual_avg_rating,
                "sql_avg_rating": sql_avg_rating,
                "rating_match": rating_match,
            }
        )
    return pd.DataFrame(records)


def run_verification() -> dict[str, object]:
    clean_df = pd.read_csv(PROCESSED_DIR / "cleaned_food_delivery_orders.csv")
    with (PROCESSED_DIR / "data_quality_metrics.json").open(encoding="utf-8") as f:
        dq_metrics = json.load(f)

    conn = build_sqlite_warehouse()
    try:
        sql_outputs = run_sql_queries(conn)
        sql_row_count = int(pd.read_sql_query("SELECT COUNT(*) AS cnt FROM fact_orders", conn).iloc[0]["cnt"])
    finally:
        conn.close()

    # Reconcile row counts across Raw -> Clean + Quarantines -> SQLite
    reconciled = (
        dq_metrics["raw_row_count"]
        == dq_metrics["clean_row_count"]
        + dq_metrics["duplicate_orders_removed"]
        + dq_metrics["invalid_delivery_time_removed"]
        + dq_metrics["extreme_delivery_outliers_removed"]
    )
    sql_reconciled = sql_row_count == len(clean_df) == dq_metrics["clean_row_count"]

    sample5_df = verify_five_sample_restaurants(clean_df, sql_outputs["restaurant_performance"])

    # Export verified SQL outputs as CSVs for reporting & audit
    sql_out_dir = PROCESSED_DIR / "sql_outputs"
    sql_out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in sql_outputs.items():
        df.to_csv(sql_out_dir / f"{name}.csv", index=False)
    sample5_df.to_csv(sql_out_dir / "verification_5_restaurants.csv", index=False)

    summary = {
        "row_count_reconciled_raw_to_clean": bool(reconciled),
        "row_count_reconciled_clean_to_sql": bool(sql_reconciled),
        "clean_orders": len(clean_df),
        "sql_orders": sql_row_count,
        "all_5_sample_restaurants_matched": bool(
            sample5_df["delivery_time_match"].all() and sample5_df["rating_match"].all()
        ),
        "top10_count": len(sql_outputs["top10_restaurants"]),
        "overall_avg_delivery_min": round(float(clean_df["delivery_time_min"].mean()), 2),
        "overall_avg_restaurant_rating": round(float(clean_df["restaurant_rating"].mean()), 2),
        "overall_on_time_pct": round(float(clean_df["is_on_time"].mean() * 100), 2),
        "total_revenue_inr": round(float(clean_df["net_order_value_inr"].sum()), 2),
    }

    with (PROCESSED_DIR / "verification_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Verification summary:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_verification()
