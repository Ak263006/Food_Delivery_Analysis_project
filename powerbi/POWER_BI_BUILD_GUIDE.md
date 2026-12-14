# Power BI Desktop Build Guide (`.pbix`)

This project ships with:
1. A **ready-to-run interactive offline dashboard** at `dashboard/food_delivery_dashboard.html` (same KPIs, slicers, Top 10 ranking, delay causes, and restaurant drill-down).
2. Clean Star-Schema CSV tables in `data/powerbi/` (`dim_restaurant.csv`, `dim_rider.csv`, `dim_date.csv`, `fact_orders.csv`) and Oracle views (`sql/oracle/04_views.sql`) to assemble and save the `.pbix` file in **Microsoft Power BI Desktop**.

## Step-by-Step Assembly in Power BI Desktop
1. **Load Star Schema Tables**:
   - Open Power BI Desktop -> **Get Data** -> **Text/CSV** (or **Oracle Database** pointing to `vw_restaurant_ranking` / `fact_orders`).
   - Import from `data/powerbi/`:
     - `dim_restaurant.csv`
     - `dim_rider.csv`
     - `dim_date.csv`
     - `fact_orders.csv`
2. **Verify Model Relationships (Star Schema)**:
   - `dim_restaurant[restaurant_id]` -> `fact_orders[restaurant_id]` (`1:*`, Single)
   - `dim_rider[rider_id]` -> `fact_orders[rider_id]` (`1:*`, Single)
   - `dim_date[date_key]` -> `fact_orders[date_key]` (`1:*`, Single)
3. **Create DAX Measures**:
   - Copy all measures from `powerbi/dax_measures.dax` into a dedicated `_Measures` table.
4. **Build Dashboard Pages**:
   - **Page 1 — Executive Overview & Restaurant Ranking**:
     - **5 KPI Cards**: `Total Orders`, `Avg Delivery Time (Min)`, `Avg Restaurant Rating`, `On-Time SLA %`, `Total Net Revenue (INR)`
     - **Slicers**: `dim_restaurant[city]`, `dim_restaurant[cuisine]`, `fact_orders[weather_condition]`, `fact_orders[traffic_density]`, `fact_orders[delay_cause]`
     - **Clustered Bar Chart**: Top 10 Restaurants (`dim_restaurant[restaurant_name]`, value `[Avg Restaurant Rating]`, filter `Restaurant Quality Rank <= 10`)
     - **Donut / Bar Chart**: `Total Orders` and `Avg Delay Minutes (Delayed Only)` by `fact_orders[delay_cause]`
     - **Line & Clustered Column Chart**: `order_hour` vs `Total Orders` & `Delay Rate %`
   - **Page 2 — Restaurant Drill-Through Detail**:
     - Enable **Drill-through** on `dim_restaurant[restaurant_name]` with order-level table (`order_id`, `order_date`, `weather_condition`, `traffic_density`, `delivery_time_min`, `delay_cause`, `restaurant_rating`, `net_order_value_inr`).
5. **Save**: Save as `powerbi/food_delivery_dashboard.pbix`.
