# Problem Statement & KPI Definitions — Food Delivery Analysis (HCI / NASSCOM)

## 1. Business Problem Statement
Online food delivery aggregators face severe customer churn when orders exceed promised Service Level Agreements (SLAs) or receive inconsistent food/delivery ratings. Operations and restaurant-partner teams currently lack a unified, reconciled view across raw order logs, Oracle analytical tables, and executive BI dashboards to answer:
1. Which restaurants consistently deliver high ratings **and** fast fulfillment (Top 10 leaderboard)?
2. What are the primary operational root causes of delivery delays (traffic, weather, kitchen prep delay, rider unavailability, peak-hour surge, or long distance)?
3. How do missing ratings, duplicate order events, and extreme delivery-time outliers distort operational averages if left uncleaned?

## 2. Scope & Objectives
- Build a reproducible **Python + SQL (Oracle & SQLite) + Interactive BI / Power BI** pipeline.
- Enforce deterministic data-quality rules covering **duplicate orders**, **missing ratings**, and **extreme/invalid delivery times**.
- Reconcile all metrics across CSV, SQL warehouse, and BI dashboard, including an independent verification check for **5 sample restaurants**.

## 3. KPI Definitions & Formulas

| KPI Name | Business Definition | Formula / SQL Rule | Edge-Case Handling |
| :--- | :--- | :--- | :--- |
| **Total Clean Orders** | Count of unique, valid delivered orders | `COUNT(DISTINCT order_id)` after deduplication & valid time check | Excludes duplicate `order_id`s, `<= 0` min, and `> 120` min extreme outliers |
| **Avg Delivery Time (min)** | Mean end-to-end delivery duration | `AVG(delivery_time_min)` | Computed on valid orders (`1 <= delivery_time_min <= 120`) |
| **Avg Prep Time (min)** | Mean kitchen preparation duration | `AVG(prep_time_min)` | Computed on clean orders |
| **Avg Restaurant Rating** | Mean customer food/restaurant rating (1–5) | `AVG(restaurant_rating)` | Missing ratings (`NULL`) excluded from denominator; order kept for delivery KPIs |
| **Avg Delivery Rating** | Mean rider/delivery experience rating (1–5) | `AVG(delivery_rating)` | Missing ratings (`NULL`) excluded from denominator |
| **On-Time SLA %** | Percentage of orders delivered within promised SLA | `100.0 * SUM(is_on_time) / COUNT(*)` where `delivery_time_min <= promised_sla_min` | Promised SLA is `35 min` (`<= 7 km`) or `45 min` (`> 7 km`) |
| **Avg Delay Minutes** | Average minutes late across orders | `AVG(GREATEST(0, delivery_time_min - promised_sla_min))` | `0` for on-time orders |
| **Net Order Revenue (INR)** | Net order value realized | `SUM(order_amount_inr - discount_inr + delivery_fee_inr)` | Rounded to 2 decimal places |
| **Top 10 Restaurant Rank** | Quality & speed leaderboard (min 50 orders) | `DENSE_RANK() OVER (ORDER BY AVG(restaurant_rating) DESC, AVG(delivery_time_min) ASC, COUNT(*) DESC)` | `HAVING COUNT(*) >= 50` prevents small-sample bias |
