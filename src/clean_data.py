"""
Clean raw food delivery data, handle key test cases (missing ratings, extreme delivery times,
duplicate orders, string normalization), export cleaned dataset, quarantine logs,
and Power BI star-schema CSVs.

Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "food_delivery_orders_raw.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
POWERBI_DIR = BASE_DIR / "data" / "powerbi"

MAX_VALID_DELIVERY_MIN = 120


@dataclass
class DataQualityMetrics:
    raw_row_count: int
    duplicate_orders_removed: int
    invalid_delivery_time_removed: int
    extreme_delivery_outliers_removed: int
    missing_restaurant_rating_count: int
    missing_delivery_rating_count: int
    missing_both_ratings_count: int
    standardized_text_rows: int
    clean_row_count: int
    iqr_lower_bound_min: float
    iqr_upper_bound_min: float
    max_valid_delivery_threshold_min: int


def clean_food_delivery_data(
    raw_path: Path = RAW_PATH,
    processed_dir: Path = PROCESSED_DIR,
    powerbi_dir: Path = POWERBI_DIR,
) -> tuple[pd.DataFrame, DataQualityMetrics]:
    """Load raw CSV, apply deterministic cleaning rules, and write outputs."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    powerbi_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_path)
    raw_row_count = len(df)

    # 1. Standardize string columns (strip whitespace & title-case city/cuisine/weather/traffic)
    text_cols = ["city", "cuisine", "weather_condition", "traffic_density", "vehicle_type", "delay_cause"]
    changed_mask = pd.Series(False, index=df.index)
    for col in text_cols:
        original = df[col].astype(str)
        cleaned = original.str.strip().str.title()
        # Preserve acronyms / exact labels
        if col == "delay_cause":
            cleaned = original.str.strip()
        changed_mask = changed_mask | (original != cleaned)
        df[col] = cleaned
    standardized_text_rows = int(changed_mask.sum())

    # Parse timestamps and numeric columns safely
    df["order_timestamp"] = pd.to_datetime(df["order_timestamp"], errors="coerce")
    numeric_cols = [
        "distance_km",
        "is_peak_hour",
        "prep_time_min",
        "delivery_time_min",
        "promised_sla_min",
        "restaurant_rating",
        "delivery_rating",
        "order_amount_inr",
        "discount_inr",
        "delivery_fee_inr",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 2. Deduplicate orders by order_id (keep first occurrence)
    dup_mask = df.duplicated(subset=["order_id"], keep="first")
    duplicates_df = df[dup_mask].copy()
    duplicates_df.to_csv(processed_dir / "quarantine_duplicates.csv", index=False)
    duplicate_orders_removed = int(dup_mask.sum())
    df = df[~dup_mask].copy()

    # 3. Handle missing/impossible delivery times (NaN or <= 0)
    invalid_dt_mask = df["delivery_time_min"].isna() | (df["delivery_time_min"] <= 0)
    invalid_dt_df = df[invalid_dt_mask].copy()
    invalid_dt_df.to_csv(processed_dir / "quarantine_invalid_delivery_time.csv", index=False)
    invalid_delivery_time_removed = int(invalid_dt_mask.sum())
    df = df[~invalid_dt_mask].copy()

    # Compute IQR statistics on positive delivery times before outlier filtering
    q1 = float(df["delivery_time_min"].quantile(0.25))
    q3 = float(df["delivery_time_min"].quantile(0.75))
    iqr = q3 - q1
    iqr_lower = round(q1 - 1.5 * iqr, 2)
    iqr_upper = round(q3 + 1.5 * iqr, 2)

    # 4. Quarantine very long delivery time outliers (> MAX_VALID_DELIVERY_MIN)
    extreme_mask = df["delivery_time_min"] > MAX_VALID_DELIVERY_MIN
    extreme_df = df[extreme_mask].copy()
    extreme_df.to_csv(processed_dir / "quarantine_extreme_delivery_outliers.csv", index=False)
    extreme_delivery_outliers_removed = int(extreme_mask.sum())
    df = df[~extreme_mask].copy()

    # 5. Audit & flag missing ratings (do NOT drop orders; preserve delivery-time metrics)
    missing_rest_mask = df["restaurant_rating"].isna()
    missing_deliv_mask = df["delivery_rating"].isna()
    missing_both_mask = missing_rest_mask & missing_deliv_mask

    df["has_restaurant_rating"] = (~missing_rest_mask).astype(int)
    df["has_delivery_rating"] = (~missing_deliv_mask).astype(int)

    # 6. Derived operational & KPI columns
    df["delivery_time_min"] = df["delivery_time_min"].astype(int)
    df["prep_time_min"] = df["prep_time_min"].astype(int)
    df["promised_sla_min"] = df["promised_sla_min"].astype(int)
    df["delay_minutes"] = np.maximum(0, df["delivery_time_min"] - df["promised_sla_min"])
    df["is_delayed"] = (df["delay_minutes"] > 0).astype(int)
    df["is_on_time"] = (df["delay_minutes"] == 0).astype(int)
    df["net_order_value_inr"] = (df["order_amount_inr"] - df["discount_inr"] + df["delivery_fee_inr"]).round(2)
    df["order_date"] = df["order_timestamp"].dt.strftime("%Y-%m-%d")
    df["order_hour"] = df["order_timestamp"].dt.hour
    df["order_day_name"] = df["order_timestamp"].dt.day_name()
    df["order_month"] = df["order_timestamp"].dt.strftime("%Y-%m")

    # Sort deterministically by order_timestamp, order_id
    df = df.sort_values(["order_timestamp", "order_id"]).reset_index(drop=True)

    # Save cleaned analytical dataset
    clean_csv_path = processed_dir / "cleaned_food_delivery_orders.csv"
    df.to_csv(clean_csv_path, index=False)

    # Export Star Schema tables for Power BI & Oracle SQL load
    export_star_schema(df, powerbi_dir)

    metrics = DataQualityMetrics(
        raw_row_count=raw_row_count,
        duplicate_orders_removed=duplicate_orders_removed,
        invalid_delivery_time_removed=invalid_delivery_time_removed,
        extreme_delivery_outliers_removed=extreme_delivery_outliers_removed,
        missing_restaurant_rating_count=int(missing_rest_mask.sum()),
        missing_delivery_rating_count=int(missing_deliv_mask.sum()),
        missing_both_ratings_count=int(missing_both_mask.sum()),
        standardized_text_rows=standardized_text_rows,
        clean_row_count=len(df),
        iqr_lower_bound_min=iqr_lower,
        iqr_upper_bound_min=iqr_upper,
        max_valid_delivery_threshold_min=MAX_VALID_DELIVERY_MIN,
    )

    with (processed_dir / "data_quality_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(asdict(metrics), f, indent=2)

    print(f"Cleaning complete: {raw_row_count} raw -> {len(df)} clean rows saved to {clean_csv_path}")
    return df, metrics


def export_star_schema(df: pd.DataFrame, out_dir: Path) -> None:
    """Export normalized Star Schema tables (dims + fact) for Oracle & Power BI."""
    dim_restaurant = (
        df[["restaurant_id", "restaurant_name", "city", "cuisine"]]
        .drop_duplicates()
        .sort_values("restaurant_id")
        .reset_index(drop=True)
    )
    dim_restaurant.to_csv(out_dir / "dim_restaurant.csv", index=False)

    dim_rider = (
        df[["rider_id", "vehicle_type"]]
        .drop_duplicates(subset=["rider_id"])
        .sort_values("rider_id")
        .reset_index(drop=True)
    )
    dim_rider.to_csv(out_dir / "dim_rider.csv", index=False)

    dates = pd.to_datetime(df["order_date"].unique())
    dim_date = pd.DataFrame({"order_date": sorted(dates)})
    dim_date["date_key"] = dim_date["order_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year"] = dim_date["order_date"].dt.year
    dim_date["month_num"] = dim_date["order_date"].dt.month
    dim_date["month_name"] = dim_date["order_date"].dt.strftime("%b %Y")
    dim_date["day_of_week"] = dim_date["order_date"].dt.day_name()
    dim_date["is_weekend"] = dim_date["order_date"].dt.dayofweek.isin([5, 6]).astype(int)
    dim_date["order_date"] = dim_date["order_date"].dt.strftime("%Y-%m-%d")
    dim_date.to_csv(out_dir / "dim_date.csv", index=False)

    fact_cols = [
        "order_id",
        "order_timestamp",
        "order_date",
        "order_hour",
        "customer_id",
        "restaurant_id",
        "rider_id",
        "vehicle_type",
        "distance_km",
        "weather_condition",
        "traffic_density",
        "is_peak_hour",
        "prep_time_min",
        "delivery_time_min",
        "promised_sla_min",
        "delay_minutes",
        "is_delayed",
        "is_on_time",
        "delay_cause",
        "restaurant_rating",
        "delivery_rating",
        "has_restaurant_rating",
        "has_delivery_rating",
        "order_amount_inr",
        "discount_inr",
        "delivery_fee_inr",
        "net_order_value_inr",
        "payment_method",
        "order_status",
    ]
    fact_orders = df[fact_cols].copy()
    fact_orders["date_key"] = pd.to_datetime(fact_orders["order_date"]).dt.strftime("%Y%m%d").astype(int)
    fact_orders.to_csv(out_dir / "fact_orders.csv", index=False)


if __name__ == "__main__":
    clean_food_delivery_data()
