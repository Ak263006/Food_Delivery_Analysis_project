-- =============================================================================
-- 03_analytical_queries.sql
-- Oracle SQL Queries: Ratings, Delivery Times, Top 10 Restaurants, Delay Causes
-- =============================================================================

-- Query 1: Overall Executive KPIs
SELECT
    COUNT(*) AS total_clean_orders,
    ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(prep_time_min), 2) AS avg_prep_time_min,
    ROUND(AVG(restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(AVG(delivery_rating), 2) AS avg_delivery_rating,
    ROUND(100 * SUM(is_on_time) / COUNT(*), 2) AS on_time_sla_pct,
    ROUND(SUM(net_order_value_inr), 2) AS total_net_revenue_inr
FROM fact_orders;

-- Query 2: Average Delivery Time & Rating per Restaurant (with missing-rating audit)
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
    ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr
FROM fact_orders f
JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
GROUP BY r.restaurant_id, r.restaurant_name, r.city, r.cuisine
ORDER BY avg_restaurant_rating DESC, avg_delivery_time_min ASC;

-- Query 3: Top 10 Restaurants Ranked by Rating & Speed (min 50 orders)
SELECT *
FROM (
    SELECT
        r.restaurant_id,
        r.restaurant_name,
        r.city,
        r.cuisine,
        COUNT(*) AS total_orders,
        ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
        ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
        ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
        ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr,
        DENSE_RANK() OVER (
            ORDER BY AVG(f.restaurant_rating) DESC, AVG(f.delivery_time_min) ASC, COUNT(*) DESC
        ) AS quality_rank
    FROM fact_orders f
    JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
    GROUP BY r.restaurant_id, r.restaurant_name, r.city, r.cuisine
    HAVING COUNT(*) >= 50
)
WHERE quality_rank <= 10
ORDER BY quality_rank;

-- Query 4: Delay Causes Breakdown & Customer Rating Impact
SELECT
    delay_cause,
    COUNT(*) AS order_count,
    ROUND(100 * RATIO_TO_REPORT(COUNT(*)) OVER (), 2) AS pct_of_all_orders,
    ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(delay_minutes), 2) AS avg_delay_minutes,
    ROUND(AVG(restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(AVG(delivery_rating), 2) AS avg_delivery_rating
FROM fact_orders
GROUP BY delay_cause
ORDER BY order_count DESC;

-- Query 5: City-Level Performance Comparison
SELECT
    r.city,
    COUNT(*) AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr
FROM fact_orders f
JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
GROUP BY r.city
ORDER BY total_orders DESC;

-- Query 6: Weather x Traffic Impact on Delivery Time & Delay Rate
SELECT
    weather_condition,
    traffic_density,
    COUNT(*) AS order_count,
    ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(delay_minutes), 2) AS avg_delay_minutes,
    ROUND(100 * SUM(is_delayed) / COUNT(*), 2) AS delay_rate_pct
FROM fact_orders
GROUP BY weather_condition, traffic_density
ORDER BY avg_delivery_time_min DESC;

-- Query 7: Peak Hour vs Non-Peak Hour Order & Delay Trend
SELECT
    order_hour,
    COUNT(*) AS total_orders,
    ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(100 * SUM(is_delayed) / COUNT(*), 2) AS delay_rate_pct
FROM fact_orders
GROUP BY order_hour
ORDER BY order_hour;

-- Query 8: Verification Check for 5 Sample Restaurants
SELECT
    r.restaurant_id,
    r.restaurant_name,
    COUNT(*) AS orders_checked,
    ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating
FROM fact_orders f
JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
WHERE r.restaurant_id IN ('REST_001', 'REST_002', 'REST_004', 'REST_008', 'REST_011')
GROUP BY r.restaurant_id, r.restaurant_name
ORDER BY r.restaurant_id;
