-- =============================================================================
-- 02_load_and_staging.sql
-- Oracle ETL: Deduplicate & load dimensions + fact table from staging table
-- Run after loading data/raw/food_delivery_orders_raw.csv into stg_food_delivery_orders
-- (via SQL*Loader, Oracle SQL Developer Import, or External Table).
-- =============================================================================

-- 1. Populate dim_restaurant from standardized staging rows
MERGE INTO dim_restaurant tgt
USING (
    SELECT DISTINCT
        TRIM(restaurant_id) AS restaurant_id,
        TRIM(restaurant_name) AS restaurant_name,
        INITCAP(TRIM(city)) AS city,
        INITCAP(TRIM(cuisine)) AS cuisine
    FROM stg_food_delivery_orders
    WHERE restaurant_id IS NOT NULL
) src
ON (tgt.restaurant_id = src.restaurant_id)
WHEN NOT MATCHED THEN
    INSERT (restaurant_id, restaurant_name, city, cuisine)
    VALUES (src.restaurant_id, src.restaurant_name, src.city, src.cuisine);

-- 2. Populate dim_rider
MERGE INTO dim_rider tgt
USING (
    SELECT rider_id, MAX(INITCAP(TRIM(vehicle_type))) AS vehicle_type
    FROM stg_food_delivery_orders
    WHERE rider_id IS NOT NULL
    GROUP BY rider_id
) src
ON (tgt.rider_id = src.rider_id)
WHEN NOT MATCHED THEN
    INSERT (rider_id, vehicle_type)
    VALUES (src.rider_id, src.vehicle_type);

-- 3. Populate dim_date
MERGE INTO dim_date tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD'), 'YYYYMMDD')) AS date_key,
        TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD') AS order_date,
        EXTRACT(YEAR FROM TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD')) AS year,
        EXTRACT(MONTH FROM TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD')) AS month_num,
        TO_CHAR(TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD'), 'Mon YYYY') AS month_name,
        TRIM(TO_CHAR(TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD'), 'Day')) AS day_of_week,
        CASE
            WHEN TO_CHAR(TO_DATE(SUBSTR(order_timestamp, 1, 10), 'YYYY-MM-DD'), 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN') THEN 1
            ELSE 0
        END AS is_weekend
    FROM stg_food_delivery_orders
    WHERE order_timestamp IS NOT NULL
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, order_date, year, month_num, month_name, day_of_week, is_weekend)
    VALUES (src.date_key, src.order_date, src.year, src.month_num, src.month_name, src.day_of_week, src.is_weekend);

-- 4. Deduplicate & validate before inserting into fact_orders
--    Filters out duplicate order_ids, invalid delivery times (<=0 or NULL),
--    and extreme outliers (> 120 min) matching Python cleaning pipeline.
INSERT INTO fact_orders (
    order_id, order_timestamp, order_date, date_key, order_hour,
    customer_id, restaurant_id, rider_id, vehicle_type, distance_km,
    weather_condition, traffic_density, is_peak_hour,
    prep_time_min, delivery_time_min, promised_sla_min,
    delay_minutes, is_delayed, is_on_time, delay_cause,
    restaurant_rating, delivery_rating, has_restaurant_rating, has_delivery_rating,
    order_amount_inr, discount_inr, delivery_fee_inr, net_order_value_inr,
    payment_method, order_status
)
SELECT
    order_id,
    ts AS order_timestamp,
    TRUNC(ts) AS order_date,
    TO_NUMBER(TO_CHAR(ts, 'YYYYMMDD')) AS date_key,
    EXTRACT(HOUR FROM ts) AS order_hour,
    customer_id,
    restaurant_id,
    rider_id,
    INITCAP(TRIM(vehicle_type)) AS vehicle_type,
    distance_km,
    INITCAP(TRIM(weather_condition)) AS weather_condition,
    INITCAP(TRIM(traffic_density)) AS traffic_density,
    is_peak_hour,
    prep_time_min,
    delivery_time_min,
    promised_sla_min,
    GREATEST(0, delivery_time_min - promised_sla_min) AS delay_minutes,
    CASE WHEN delivery_time_min > promised_sla_min THEN 1 ELSE 0 END AS is_delayed,
    CASE WHEN delivery_time_min <= promised_sla_min THEN 1 ELSE 0 END AS is_on_time,
    TRIM(delay_cause) AS delay_cause,
    restaurant_rating,
    delivery_rating,
    CASE WHEN restaurant_rating IS NOT NULL THEN 1 ELSE 0 END AS has_restaurant_rating,
    CASE WHEN delivery_rating IS NOT NULL THEN 1 ELSE 0 END AS has_delivery_rating,
    order_amount_inr,
    discount_inr,
    delivery_fee_inr,
    ROUND(order_amount_inr - discount_inr + delivery_fee_inr, 2) AS net_order_value_inr,
    payment_method,
    order_status
FROM (
    SELECT
        s.*,
        TO_TIMESTAMP(s.order_timestamp, 'YYYY-MM-DD HH24:MI:SS') AS ts,
        ROW_NUMBER() OVER (PARTITION BY s.order_id ORDER BY s.order_timestamp) AS rn
    FROM stg_food_delivery_orders s
    WHERE s.delivery_time_min IS NOT NULL
      AND s.delivery_time_min BETWEEN 1 AND 120
) dedup
WHERE rn = 1;

COMMIT;
