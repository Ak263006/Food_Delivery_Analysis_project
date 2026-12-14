-- =============================================================================
-- 04_views.sql
-- Analytical Views for Power BI & Reporting Consumption
-- =============================================================================

CREATE OR REPLACE VIEW vw_restaurant_ranking AS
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
    ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr,
    DENSE_RANK() OVER (
        ORDER BY AVG(f.restaurant_rating) DESC, AVG(f.delivery_time_min) ASC, COUNT(*) DESC
    ) AS overall_rank
FROM fact_orders f
JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
GROUP BY r.restaurant_id, r.restaurant_name, r.city, r.cuisine;

CREATE OR REPLACE VIEW vw_delay_causes_summary AS
SELECT
    delay_cause,
    COUNT(*) AS order_count,
    ROUND(100 * RATIO_TO_REPORT(COUNT(*)) OVER (), 2) AS pct_of_orders,
    ROUND(AVG(delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(delay_minutes), 2) AS avg_delay_minutes,
    ROUND(AVG(restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(AVG(delivery_rating), 2) AS avg_delivery_rating
FROM fact_orders
GROUP BY delay_cause;

CREATE OR REPLACE VIEW vw_city_performance AS
SELECT
    r.city,
    COUNT(*) AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(f.net_order_value_inr), 2) AS total_revenue_inr
FROM fact_orders f
JOIN dim_restaurant r ON f.restaurant_id = r.restaurant_id
GROUP BY r.city;

CREATE OR REPLACE VIEW vw_daily_kpi_trend AS
SELECT
    d.order_date,
    d.month_name,
    d.day_of_week,
    d.is_weekend,
    COUNT(*) AS daily_orders,
    ROUND(AVG(f.delivery_time_min), 2) AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2) AS avg_restaurant_rating,
    ROUND(100 * SUM(f.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(f.net_order_value_inr), 2) AS daily_revenue_inr
FROM fact_orders f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.order_date, d.month_name, d.day_of_week, d.is_weekend;
