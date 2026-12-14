# Executive Insights Summary — Food Delivery Analysis

## 1. Headline Operational KPIs (4,945 Clean Orders)
- **Overall Average Delivery Time:** `44.09` minutes
- **Overall Average Restaurant Rating:** `4.37 / 5.0`
- **Overall On-Time SLA Rate:** `49.36%`
- **Total Net Order Revenue:** `INR 3,631,484.72`

## 2. Top 10 Restaurants Leaderboard (Minimum 50 Orders)
Top performer: **Saffron Table** (Bengaluru, North Indian) with **4.73** rating and **40.15 min** average delivery time (65.26% on-time).

| quality_rank | restaurant_name | city | cuisine | total_orders | avg_restaurant_rating | avg_delivery_time_min | on_time_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Saffron Table | Bengaluru | North Indian | 213 | 4.73 | 40.15 | 65.26 |
| 2 | Dosa Plaza Express | Chennai | South Indian | 192 | 4.72 | 39.16 | 70.31 |
| 3 | Green Bowl Salads | Mumbai | Healthy | 201 | 4.66 | 38.59 | 72.64 |
| 4 | Chettinad Mess | Chennai | South Indian | 222 | 4.65 | 42.4 | 56.31 |
| 5 | Biryani Darbar | Hyderabad | Biryani | 191 | 4.62 | 43.28 | 46.07 |
| 6 | Spice Garden Kitchen | Bengaluru | North Indian | 196 | 4.59 | 41.57 | 64.29 |
| 7 | Madras Filter Cafe | Chennai | South Indian | 196 | 4.57 | 37.53 | 77.55 |
| 8 | Himalayan Momo House | Pune | Tibetan | 189 | 4.56 | 40.39 | 65.61 |
| 9 | Pizza Craft Studio | Pune | Italian | 184 | 4.54 | 44.76 | 47.28 |
| 10 | Marine Drive Grill | Mumbai | Seafood | 193 | 4.52 | 44.39 | 47.15 |

## 3. Delay Causes Summary
The single largest operational driver of late deliveries is **Heavy Traffic** (1,207 orders, **24.41%** of all orders, averaging **+9.92 min** past SLA).

| delay_cause | order_count | pct_of_all_orders | avg_delivery_time_min | avg_delay_minutes | avg_restaurant_rating | avg_delivery_rating |
| --- | --- | --- | --- | --- | --- | --- |
| On Time | 2441 | 49.36 | 36.18 | 0.0 | 4.5 | 4.54 |
| Heavy Traffic | 1207 | 24.41 | 52.83 | 9.92 | 4.24 | 4.31 |
| Bad Weather | 560 | 11.32 | 52.49 | 9.51 | 4.25 | 4.32 |
| Restaurant Prep Delay | 481 | 9.73 | 49.24 | 6.07 | 4.26 | 4.38 |
| Rider Unavailability | 124 | 2.51 | 50.77 | 8.18 | 4.32 | 4.37 |
| Peak Hour Surge | 91 | 1.84 | 48.4 | 4.9 | 4.24 | 4.38 |
| Long Distance | 41 | 0.83 | 52.95 | 4.95 | 4.13 | 4.43 |

## 4. City-Level Performance
Fastest average delivery city: **Chennai** (**39.81 min**, **67.54%** on-time SLA).

| city | total_orders | avg_delivery_time_min | avg_restaurant_rating | on_time_pct | total_revenue_inr |
| --- | --- | --- | --- | --- | --- |
| Mumbai | 989 | 42.47 | 4.49 | 56.22 | 719917.38 |
| Bengaluru | 984 | 42.03 | 4.5 | 59.96 | 733294.68 |
| Delhi | 817 | 49.83 | 3.94 | 23.62 | 601551.59 |
| Hyderabad | 798 | 45.84 | 4.28 | 40.6 | 593656.94 |
| Pune | 747 | 44.29 | 4.36 | 49.0 | 532974.71 |
| Chennai | 610 | 39.81 | 4.65 | 67.54 | 450089.42 |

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
