# Power BI Star Schema Diagram — Zippto Night Owl

> **Privacy note:** Public dashboard views (`dashboard_data/*.csv` and `sql/04_powerbi_views.sql`) contain **zero `customer_id`s and zero raw order rows**. All metrics reconcile exactly to Day 2 MySQL/Pandas outputs.

```mermaid
erDiagram
  dim_date ||--o{ fact_orders_public : "order_date_ist (1:*)"
  dim_date ||--o{ fact_store_night_ledger : "order_date_ist (1:*)"
  dim_hour ||--o{ fact_orders_public : "hour_ist (1:*)"
  dim_city ||--o{ dim_store : "city (1:*)"
  dim_store ||--o{ fact_orders_public : "store_id (1:*)"
  dim_store ||--o{ fact_store_night_ledger : "store_id (1:*)"
  dim_city ||--o{ exp_denominators : "city (1:*)"
  dim_experiment_arm ||--o{ fact_orders_public : "experiment_group (1:*)"
  dim_experiment_arm ||--o{ exp_denominators : "experiment_group (1:*)"

  dim_date {
    date order_date_ist PK
    int launch_week
    string week_label
    string day_of_week
  }
  dim_hour {
    int hour_ist PK
    string hour_band
    string period_label
    decimal rider_cost_per_order
  }
  dim_city {
    string city PK
  }
  dim_store {
    string store_id PK
    string city FK
    bool night_enabled
  }
  dim_experiment_arm {
    string experiment_group PK
  }
  fact_orders_public {
    date order_date_ist FK
    int launch_week
    string city
    string store_id FK
    int hour_ist FK
    string hour_band
    int is_night
    string experiment_group FK
    int orders
    decimal gross_gmv
    decimal refund_amount
    decimal net_revenue
    decimal variable_contribution
    int on_time_orders
  }
  fact_store_night_ledger {
    date order_date_ist FK
    int launch_week
    string store_id FK
    string city
    int night_orders
    int is_empty_night
    decimal fixed_cost_inr
  }
  exp_denominators {
    string city FK
    string experiment_group FK
    int assigned_users
  }
```

## Anti-Duplication & Relationship Rules
- **Single-direction cross-filtering (`1:*`, dimension → fact)** — never use bi-directional filtering between `fact_orders_public` and `fact_store_night_ledger`.
- **Fixed cost (`₹2,300/store-night`) lives ONLY in `fact_store_night_ledger` (896 rows = ₹2,060,800.00)** — NEVER joined onto `fact_orders_public`, so day/hour/arm slicing can never multiply fixed cost by order count.
- **Experiment denominators (`42,000` users)** live in `exp_denominators` so zero-order assigned users are never dropped from lift calculations.
- **Exact Repeat Rate (`repeat_exact.csv`)** is disconnected and queried via `TREATAS`/filter lookup ONLY for supported single-select slices (`All`, `city`, `launch_week`, `experiment_group`, `city × experiment_group`) — never summed across distinct customer sets!
