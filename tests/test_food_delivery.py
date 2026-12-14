"""
Automated verification & regression test suite covering all Key Test Cases
and Measurable Acceptance Criteria for Food Delivery Analysis.
"""

from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SQL_OUT_DIR = PROCESSED_DIR / "sql_outputs"


class TestFoodDeliveryPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.clean_df = pd.read_csv(PROCESSED_DIR / "cleaned_food_delivery_orders.csv")
        with (PROCESSED_DIR / "data_quality_metrics.json").open(encoding="utf-8") as f:
            cls.dq = json.load(f)
        with (PROCESSED_DIR / "verification_summary.json").open(encoding="utf-8") as f:
            cls.ver = json.load(f)

    def test_no_duplicate_orders_remain(self) -> None:
        self.assertGreater(self.dq["duplicate_orders_removed"], 0)
        self.assertEqual(self.clean_df["order_id"].duplicated().sum(), 0)

    def test_invalid_and_extreme_delivery_times_removed(self) -> None:
        self.assertGreater(self.dq["invalid_delivery_time_removed"], 0)
        self.assertGreater(self.dq["extreme_delivery_outliers_removed"], 0)
        self.assertTrue((self.clean_df["delivery_time_min"] >= 1).all())
        self.assertTrue((self.clean_df["delivery_time_min"] <= 120).all())

    def test_missing_ratings_preserved_and_flagged(self) -> None:
        self.assertGreater(self.dq["missing_restaurant_rating_count"], 0)
        self.assertGreater(self.dq["missing_delivery_rating_count"], 0)
        missing_rows = self.clean_df[self.clean_df["restaurant_rating"].isna()]
        self.assertTrue((missing_rows["has_restaurant_rating"] == 0).all())
        self.assertTrue((missing_rows["delivery_time_min"] > 0).all())

    def test_row_count_reconciliation(self) -> None:
        self.assertTrue(self.ver["row_count_reconciled_raw_to_clean"])
        self.assertTrue(self.ver["row_count_reconciled_clean_to_sql"])
        conn = sqlite3.connect(PROCESSED_DIR / "food_delivery.db")
        try:
            sql_cnt = conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(sql_cnt, len(self.clean_df))

    def test_five_sample_restaurants_verified(self) -> None:
        sample5 = pd.read_csv(SQL_OUT_DIR / "verification_5_restaurants.csv")
        self.assertEqual(len(sample5), 5)
        self.assertTrue(sample5["delivery_time_match"].all())
        self.assertTrue(sample5["rating_match"].all())

    def test_top10_restaurants_and_delay_causes(self) -> None:
        top10 = pd.read_csv(SQL_OUT_DIR / "top10_restaurants.csv")
        self.assertEqual(len(top10), 10)
        self.assertTrue((top10["total_orders"] >= 50).all())

        delays = pd.read_csv(SQL_OUT_DIR / "delay_causes.csv")
        self.assertGreaterEqual(len(delays), 4)
        self.assertEqual(int(delays["order_count"].sum()), len(self.clean_df))


if __name__ == "__main__":
    unittest.main(verbosity=2)
