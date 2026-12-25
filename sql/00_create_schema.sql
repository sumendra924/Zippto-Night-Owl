-- Day 2: Create dedicated MySQL 8 schema for Zippto Night Owl
-- All monetary fields use DECIMAL to avoid floating-point rounding drift.

CREATE DATABASE IF NOT EXISTS zippto_night_owl
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE zippto_night_owl;

-- Drop views first so re-runs are completely idempotent
DROP VIEW IF EXISTS vw_experiment_user_panel;
DROP VIEW IF EXISTS vw_city_night_breakeven;
DROP VIEW IF EXISTS vw_delivered_orders_full_econ;
DROP VIEW IF EXISTS vw_night_store_cost_ledger;
DROP VIEW IF EXISTS vw_order_economics;

-- Drop fact/ledger before dimensions (FK order)
DROP TABLE IF EXISTS fact_delivered_orders;
DROP TABLE IF EXISTS dim_night_calendar;
DROP TABLE IF EXISTS dim_cost_params;
DROP TABLE IF EXISTS dim_cost_rider_by_hour;
DROP TABLE IF EXISTS dim_experiment_assignment;
DROP TABLE IF EXISTS dim_riders;
DROP TABLE IF EXISTS dim_stores;
DROP TABLE IF EXISTS dim_customers;
DROP TABLE IF EXISTS audit_metrics;

CREATE TABLE dim_customers (
  customer_id  VARCHAR(16)  NOT NULL,
  city         VARCHAR(32)  NOT NULL,
  signup_date  DATE         NOT NULL,
  PRIMARY KEY (customer_id),
  KEY idx_customers_city (city)
) ENGINE=InnoDB;

CREATE TABLE dim_stores (
  store_id       VARCHAR(16) NOT NULL,
  city           VARCHAR(32) NOT NULL,
  night_enabled  TINYINT(1)  NOT NULL,
  PRIMARY KEY (store_id),
  KEY idx_stores_city_ne (city, night_enabled)
) ENGINE=InnoDB;

CREATE TABLE dim_riders (
  rider_id  VARCHAR(16) NOT NULL,
  city      VARCHAR(32) NOT NULL,
  PRIMARY KEY (rider_id),
  KEY idx_riders_city (city)
) ENGINE=InnoDB;

CREATE TABLE dim_experiment_assignment (
  customer_id       VARCHAR(16) NOT NULL,
  experiment_group  VARCHAR(24) NOT NULL,
  assigned_at       DATE        NOT NULL,
  PRIMARY KEY (customer_id),
  KEY idx_exp_group (experiment_group),
  CONSTRAINT fk_exp_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
) ENGINE=InnoDB;

CREATE TABLE dim_cost_rider_by_hour (
  hour                  TINYINT       NOT NULL,
  rider_cost_per_order  DECIMAL(10,2) NOT NULL,
  PRIMARY KEY (hour),
  CONSTRAINT chk_hour_range CHECK (hour BETWEEN 0 AND 23)
) ENGINE=InnoDB;

CREATE TABLE dim_cost_params (
  param_id                    TINYINT       NOT NULL,
  gross_margin_on_goods       DECIMAL(6,4)  NOT NULL,
  packaging_cost_per_order    DECIMAL(10,2) NOT NULL,
  night_store_cost_per_night  DECIMAL(10,2) NOT NULL,
  launch_ts_ist               DATETIME      NOT NULL,
  night_window_start_date     DATE          NOT NULL,
  night_window_end_date       DATE          NOT NULL,
  PRIMARY KEY (param_id)
) ENGINE=InnoDB;

CREATE TABLE dim_night_calendar (
  calendar_date  DATE     NOT NULL,
  launch_week    TINYINT  NOT NULL,
  PRIMARY KEY (calendar_date)
) ENGINE=InnoDB;

CREATE TABLE audit_metrics (
  metric_key    VARCHAR(64)   NOT NULL,
  metric_value  BIGINT        NOT NULL,
  metric_note   VARCHAR(255)  NOT NULL,
  PRIMARY KEY (metric_key)
) ENGINE=InnoDB;

CREATE TABLE fact_delivered_orders (
  order_id            VARCHAR(24)   NOT NULL,
  customer_id         VARCHAR(16)   NOT NULL,
  store_id            VARCHAR(16)   NOT NULL,
  rider_id            VARCHAR(16)   NOT NULL,
  city                VARCHAR(32)   NOT NULL,
  city_raw            VARCHAR(40)   NOT NULL,
  store_night_enabled TINYINT(1)    NOT NULL,
  created_at_ist      DATETIME      NOT NULL,
  created_at_raw      VARCHAR(32)   NOT NULL,
  source_system_kept  VARCHAR(24)   NOT NULL,
  is_utc_z            TINYINT(1)    NOT NULL,
  order_date_ist      DATE          NOT NULL,
  hour_ist            TINYINT       NOT NULL,
  hour_band           VARCHAR(24)   NOT NULL,
  week_number         TINYINT       NOT NULL,
  launch_week         TINYINT       NULL,
  is_night            TINYINT(1)    NOT NULL,
  is_post_launch      TINYINT(1)    NOT NULL,
  status              VARCHAR(16)   NOT NULL,
  gmv                 DECIMAL(12,2) NOT NULL,
  discount            DECIMAL(12,2) NOT NULL,
  delivery_fee        DECIMAL(12,2) NOT NULL,
  promo_code          VARCHAR(24)   NULL,
  promised_minutes    TINYINT       NOT NULL,
  delivered_minutes   DECIMAL(6,2)  NOT NULL,
  is_on_time          TINYINT(1)    NOT NULL,
  refund_amount       DECIMAL(12,2) NOT NULL,
  refund_count        SMALLINT      NOT NULL,
  has_refund          TINYINT(1)    NOT NULL,
  net_gmv             DECIMAL(12,2) NOT NULL,
  is_test             TINYINT(1)    NOT NULL,
  PRIMARY KEY (order_id),
  KEY idx_fact_post_night (is_post_launch, is_night, city),
  KEY idx_fact_store_date (store_id, order_date_ist),
  KEY idx_fact_customer_post_night (customer_id, is_post_launch, is_night),
  KEY idx_fact_hour (hour_ist),
  CONSTRAINT fk_fact_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
  CONSTRAINT fk_fact_store    FOREIGN KEY (store_id)    REFERENCES dim_stores(store_id),
  CONSTRAINT fk_fact_rider    FOREIGN KEY (rider_id)    REFERENCES dim_riders(rider_id),
  CONSTRAINT fk_fact_hour     FOREIGN KEY (hour_ist)    REFERENCES dim_cost_rider_by_hour(hour)
) ENGINE=InnoDB;

-- Populate 56 inclusive post-launch local calendar dates: 2026-09-28 .. 2026-11-22
INSERT INTO dim_night_calendar (calendar_date, launch_week)
WITH RECURSIVE dates AS (
  SELECT DATE('2026-09-28') AS dt, 0 AS day_idx
  UNION ALL
  SELECT DATE_ADD(dt, INTERVAL 1 DAY), day_idx + 1
  FROM dates
  WHERE dt < DATE('2026-11-22')
)
SELECT dt, (day_idx DIV 7) + 1
FROM dates;
