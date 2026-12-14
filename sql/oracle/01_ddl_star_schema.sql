-- =============================================================================
-- 01_ddl_star_schema.sql
-- Oracle Database Star Schema DDL for Food Delivery Analysis (HCI / NASSCOM)
-- Target: Oracle 19c / 21c
-- =============================================================================

-- Clean re-run support (drop child table first)
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW vw_restaurant_ranking';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW vw_delay_causes_summary';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW vw_city_performance';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW vw_daily_kpi_trend';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE fact_orders CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE stg_food_delivery_orders CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_restaurant CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_rider CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

-- Dimension 1: Restaurants
CREATE TABLE dim_restaurant (
    restaurant_id   VARCHAR2(20)  CONSTRAINT pk_dim_restaurant PRIMARY KEY,
    restaurant_name VARCHAR2(120) NOT NULL,
    city            VARCHAR2(60)  NOT NULL,
    cuisine         VARCHAR2(60)  NOT NULL
);

-- Dimension 2: Riders
CREATE TABLE dim_rider (
    rider_id     VARCHAR2(20) CONSTRAINT pk_dim_rider PRIMARY KEY,
    vehicle_type VARCHAR2(30) NOT NULL
);

-- Dimension 3: Date
CREATE TABLE dim_date (
    date_key    NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,
    order_date  DATE         NOT NULL,
    year        NUMBER(4)    NOT NULL,
    month_num   NUMBER(2)    NOT NULL,
    month_name  VARCHAR2(20) NOT NULL,
    day_of_week VARCHAR2(15) NOT NULL,
    is_weekend  NUMBER(1)    CHECK (is_weekend IN (0, 1)) NOT NULL
);

-- Staging Table (for raw CSV / SQL*Loader ingestion before deduplication & validation)
CREATE TABLE stg_food_delivery_orders (
    order_id          VARCHAR2(30),
    order_timestamp   VARCHAR2(30),
    customer_id       VARCHAR2(20),
    restaurant_id     VARCHAR2(20),
    restaurant_name   VARCHAR2(120),
    city              VARCHAR2(60),
    cuisine           VARCHAR2(60),
    rider_id          VARCHAR2(20),
    vehicle_type      VARCHAR2(30),
    distance_km       NUMBER(6, 2),
    weather_condition VARCHAR2(30),
    traffic_density   VARCHAR2(20),
    is_peak_hour      NUMBER(1),
    prep_time_min     NUMBER(5),
    delivery_time_min NUMBER(5),
    promised_sla_min  NUMBER(5),
    delay_cause       VARCHAR2(50),
    restaurant_rating NUMBER(3, 1),
    delivery_rating   NUMBER(3, 1),
    order_amount_inr  NUMBER(10, 2),
    discount_inr      NUMBER(10, 2),
    delivery_fee_inr  NUMBER(10, 2),
    payment_method    VARCHAR2(30),
    order_status      VARCHAR2(20)
);

-- Fact Table: Food Delivery Orders
CREATE TABLE fact_orders (
    order_id              VARCHAR2(30)  CONSTRAINT pk_fact_orders PRIMARY KEY,
    order_timestamp       TIMESTAMP     NOT NULL,
    order_date            DATE          NOT NULL,
    date_key              NUMBER(8)     NOT NULL,
    order_hour            NUMBER(2)     CHECK (order_hour BETWEEN 0 AND 23) NOT NULL,
    customer_id           VARCHAR2(20)  NOT NULL,
    restaurant_id         VARCHAR2(20)  NOT NULL,
    rider_id              VARCHAR2(20)  NOT NULL,
    vehicle_type          VARCHAR2(30)  NOT NULL,
    distance_km           NUMBER(6, 2)  CHECK (distance_km > 0) NOT NULL,
    weather_condition     VARCHAR2(30)  NOT NULL,
    traffic_density       VARCHAR2(20)  NOT NULL,
    is_peak_hour          NUMBER(1)     CHECK (is_peak_hour IN (0, 1)) NOT NULL,
    prep_time_min         NUMBER(5)     CHECK (prep_time_min > 0) NOT NULL,
    delivery_time_min     NUMBER(5)     CHECK (delivery_time_min BETWEEN 1 AND 120) NOT NULL,
    promised_sla_min      NUMBER(5)     CHECK (promised_sla_min > 0) NOT NULL,
    delay_minutes         NUMBER(5)     CHECK (delay_minutes >= 0) NOT NULL,
    is_delayed            NUMBER(1)     CHECK (is_delayed IN (0, 1)) NOT NULL,
    is_on_time            NUMBER(1)     CHECK (is_on_time IN (0, 1)) NOT NULL,
    delay_cause           VARCHAR2(50)  NOT NULL,
    restaurant_rating     NUMBER(3, 1)  CHECK (restaurant_rating BETWEEN 1.0 AND 5.0 OR restaurant_rating IS NULL),
    delivery_rating       NUMBER(3, 1)  CHECK (delivery_rating BETWEEN 1.0 AND 5.0 OR delivery_rating IS NULL),
    has_restaurant_rating NUMBER(1)     CHECK (has_restaurant_rating IN (0, 1)) NOT NULL,
    has_delivery_rating   NUMBER(1)     CHECK (has_delivery_rating IN (0, 1)) NOT NULL,
    order_amount_inr      NUMBER(10, 2) NOT NULL,
    discount_inr          NUMBER(10, 2) NOT NULL,
    delivery_fee_inr      NUMBER(10, 2) NOT NULL,
    net_order_value_inr   NUMBER(10, 2) NOT NULL,
    payment_method        VARCHAR2(30)  NOT NULL,
    order_status          VARCHAR2(20)  NOT NULL,
    CONSTRAINT fk_fact_rest FOREIGN KEY (restaurant_id) REFERENCES dim_restaurant (restaurant_id),
    CONSTRAINT fk_fact_rider FOREIGN KEY (rider_id) REFERENCES dim_rider (rider_id),
    CONSTRAINT fk_fact_date FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

-- Indexes for analytical query & Power BI DirectQuery performance
CREATE INDEX idx_fact_restaurant ON fact_orders (restaurant_id);
CREATE INDEX idx_fact_date_key   ON fact_orders (date_key);
CREATE INDEX idx_fact_delay      ON fact_orders (delay_cause, is_delayed);
CREATE INDEX idx_fact_weather    ON fact_orders (weather_condition, traffic_density);
