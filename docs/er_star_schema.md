# Star Schema & Entity-Relationship Architecture

The analytical data model follows a **Star Schema** centered on `fact_orders`, surrounded by three conformed dimensions (`dim_restaurant`, `dim_rider`, `dim_date`). This design works identically in **Oracle Database 19c/21c**, **SQLite**, and **Power BI**.

## Star Schema Diagram (Mermaid)

```mermaid
erDiagram
    DIM_RESTAURANT ||--o{ FACT_ORDERS : "receives"
    DIM_RIDER ||--o{ FACT_ORDERS : "delivers"
    DIM_DATE ||--o{ FACT_ORDERS : "occurs_on"

    DIM_RESTAURANT {
        VARCHAR2 restaurant_id PK
        VARCHAR2 restaurant_name
        VARCHAR2 city
        VARCHAR2 cuisine
    }

    DIM_RIDER {
        VARCHAR2 rider_id PK
        VARCHAR2 vehicle_type
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE order_date
        NUMBER year
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 day_of_week
        NUMBER is_weekend
    }

    FACT_ORDERS {
        VARCHAR2 order_id PK
        TIMESTAMP order_timestamp
        NUMBER date_key FK
        NUMBER order_hour
        VARCHAR2 customer_id
        VARCHAR2 restaurant_id FK
        VARCHAR2 rider_id FK
        VARCHAR2 vehicle_type
        NUMBER distance_km
        VARCHAR2 weather_condition
        VARCHAR2 traffic_density
        NUMBER is_peak_hour
        NUMBER prep_time_min
        NUMBER delivery_time_min
        NUMBER promised_sla_min
        NUMBER delay_minutes
        NUMBER is_delayed
        NUMBER is_on_time
        VARCHAR2 delay_cause
        NUMBER restaurant_rating
        NUMBER delivery_rating
        NUMBER has_restaurant_rating
        NUMBER has_delivery_rating
        NUMBER order_amount_inr
        NUMBER discount_inr
        NUMBER delivery_fee_inr
        NUMBER net_order_value_inr
        VARCHAR2 payment_method
        VARCHAR2 order_status
    }
```

## Cardinality & Join Keys
- `dim_restaurant[restaurant_id]` (1) -> `fact_orders[restaurant_id]` (*)
- `dim_rider[rider_id]` (1) -> `fact_orders[rider_id]` (*)
- `dim_date[date_key]` (1) -> `fact_orders[date_key]` (*)
