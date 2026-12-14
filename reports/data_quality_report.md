# Data Quality & Reconciliation Report — Food Delivery Analysis

## 1. Row-Count Reconciliation
| Stage / Audit Category | Row Count | Disposition / Rule |
| :--- | ---: | :--- |
| **Raw Input Dataset** (`food_delivery_orders_raw.csv`) | 5,075 | Source ingestion |
| **Duplicate Orders Removed** (`quarantine_duplicates.csv`) | -75 | Deduplicated on `order_id` (keep first valid) |
| **Invalid / Missing Delivery Time** (`quarantine_invalid_delivery_time.csv`) | -13 | Quarantined `delivery_time_min IS NULL` or `<= 0` |
| **Extreme Delivery Outliers** (`quarantine_extreme_delivery_outliers.csv`) | -42 | Quarantined `delivery_time_min > 120` min (IQR upper fence: 76.0 min) |
| **Clean Analytical Dataset** (`cleaned_food_delivery_orders.csv`) | **4,945** | Reconciled exact (`True`) |
| **SQL Warehouse `fact_orders`** (`food_delivery.db`) | **4,945** | Reconciled exact (`True`) |

## 2. Key Test Cases Handling Summary
1. **Missing Ratings**:
   - Missing `restaurant_rating`: **171** clean orders
   - Missing `delivery_rating`: **172** clean orders
   - Missing both ratings: **85** clean orders
   - **Rule**: Orders with missing ratings are **retained** for delivery-time and SLA analysis (with `has_restaurant_rating` / `has_delivery_rating` flags) and naturally excluded from rating averages (`NULL` ignored by both `pandas.mean()` and SQL `AVG()`).
2. **Very Long / Impossible Delivery Times**:
   - Negative, zero, or blank delivery times (**13** rows) were quarantined to prevent downward distortion of mean delivery time.
   - Extreme outliers exceeding **120 minutes** (**42** rows; statistical IQR upper bound = **76.0 min**) were quarantined to `quarantine_extreme_delivery_outliers.csv` so restaurant operational averages reflect realistic service performance.
3. **Duplicate Orders**:
   - **75** duplicate `order_id` rows were detected and quarantined to `quarantine_duplicates.csv`.
4. **Text Standardization**:
   - **81** raw records had leading/trailing whitespace or casing inconsistencies normalized (`city`, `cuisine`, `weather_condition`, `traffic_density`).

## 3. Five-Restaurant Independent Verification (Python vs SQL)
| restaurant_id | restaurant_name | orders_checked | python_avg_delivery_min | sql_avg_delivery_min | delivery_time_match | python_avg_rating | sql_avg_rating | rating_match |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REST_001 | Spice Garden Kitchen | 196 | 41.57 | 41.57 | True | 4.59 | 4.59 | True |
| REST_002 | Biryani Darbar | 191 | 43.28 | 43.28 | True | 4.62 | 4.62 | True |
| REST_004 | Dosa Plaza Express | 192 | 39.16 | 39.16 | True | 4.72 | 4.72 | True |
| REST_008 | Royal Mughlai | 182 | 51.74 | 51.74 | True | 4.03 | 4.03 | True |
| REST_011 | Saffron Table | 213 | 40.15 | 40.15 | True | 4.73 | 4.73 | True |

- **All 5 sample restaurants matched within rounding tolerance**: `True`
