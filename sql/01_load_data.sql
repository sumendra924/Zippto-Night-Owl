-- Day 2: Reference MySQL 8 data load script (use `python -m src.load_mysql` for automated loading).
-- Replace <CLEAN_DIR> with the absolute path to your local data/clean directory using forward slashes.
-- Requires local_infile=1 on both client and server (or use src/load_mysql.py which handles paths safely).

USE zippto_night_owl;

-- 1. Load dimensions
LOAD DATA LOCAL INFILE '<CLEAN_DIR>/dim_customers.csv'
INTO TABLE dim_customers
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, city, signup_date);

LOAD DATA LOCAL INFILE '<CLEAN_DIR>/dim_stores.csv'
INTO TABLE dim_stores
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(store_id, city, @ne)
SET night_enabled = IF(LOWER(TRIM(@ne)) IN ('true','1'), 1, 0);

LOAD DATA LOCAL INFILE '<CLEAN_DIR>/dim_riders.csv'
INTO TABLE dim_riders
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(rider_id, city);

LOAD DATA LOCAL INFILE '<CLEAN_DIR>/dim_experiment_assignment.csv'
INTO TABLE dim_experiment_assignment
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, experiment_group, assigned_at);

LOAD DATA LOCAL INFILE '<CLEAN_DIR>/dim_cost_rider_by_hour.csv'
INTO TABLE dim_cost_rider_by_hour
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(hour, rider_cost_per_order);

-- 2. Load cost_sheet.json parameters & Day 1 audit_metrics (automated via src/load_mysql.py)

-- 3. Load fact_delivered_orders (note: CSV columns mapped explicitly)
LOAD DATA LOCAL INFILE '<CLEAN_DIR>/fact_delivered_orders.csv'
INTO TABLE fact_delivered_orders
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
  order_id, customer_id, store_id, rider_id, city, city_raw, @sne,
  created_at_ist, @created_iso, created_at_raw, source_system_kept, @is_z,
  order_date_ist, hour_ist, hour_band, week_number, @lweek, @is_n, @is_pl,
  status, gmv, discount, delivery_fee, @promo, promised_minutes, delivered_minutes,
  @ontime, refund_amount, refund_count, @has_ref, net_gmv, @is_test
)
SET
  store_night_enabled = IF(LOWER(TRIM(@sne)) IN ('true','1'), 1, 0),
  is_utc_z            = IF(LOWER(TRIM(@is_z)) IN ('true','1'), 1, 0),
  launch_week         = NULLIF(TRIM(@lweek), ''),
  is_night            = IF(LOWER(TRIM(@is_n)) IN ('true','1'), 1, 0),
  is_post_launch      = IF(LOWER(TRIM(@is_pl)) IN ('true','1'), 1, 0),
  promo_code          = NULLIF(TRIM(@promo), ''),
  is_on_time          = IF(LOWER(TRIM(@ontime)) IN ('true','1'), 1, 0),
  has_refund          = IF(LOWER(TRIM(@has_ref)) IN ('true','1'), 1, 0),
  is_test             = IF(LOWER(TRIM(@is_test)) IN ('true','1'), 1, 0);
