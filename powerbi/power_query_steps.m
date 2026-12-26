// Power Query (M) Templates — Zippto Night Owl Public Model
// Option A: Load from local MySQL 8 (replace server/database if needed; never hardcode passwords)
// Option B: Load from zero-PII CSVs in dashboard_data/

// --- Option A: Fact Orders Public (MySQL 8) ---
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    vw = Source{[Schema="zippto_night_owl", Item="vw_pbi_fact_orders_public"]}[Data],
    Typed = Table.TransformColumnTypes(vw, {
        {"order_date_ist", type date},
        {"launch_week", Int64.Type},
        {"city", type text},
        {"store_id", type text},
        {"hour_ist", Int64.Type},
        {"hour_band", type text},
        {"is_night", Int64.Type},
        {"experiment_group", type text},
        {"orders", Int64.Type},
        {"gross_gmv", Currency.Type},
        {"discount", Currency.Type},
        {"delivery_fee", Currency.Type},
        {"refund_amount", Currency.Type},
        {"net_gmv", Currency.Type},
        {"net_revenue", Currency.Type},
        {"rider_cost", Currency.Type},
        {"packaging_cost", Currency.Type},
        {"variable_contribution", Currency.Type},
        {"on_time_orders", Int64.Type}
    })
in
    Typed

// --- Option B: CSV Fallback (zero-PII public mart in dashboard_data/) ---
let
    Source = Csv.Document(
        File.Contents("<REPO_ROOT>/dashboard_data/orders_agg.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"order_date_ist", type date},
        {"launch_week", Int64.Type},
        {"city", type text},
        {"store_id", type text},
        {"hour_ist", Int64.Type},
        {"hour_band", type text},
        {"is_night", Int64.Type},
        {"experiment_group", type text},
        {"orders", Int64.Type},
        {"gross_gmv", type number},
        {"discount", type number},
        {"delivery_fee", type number},
        {"refund_amount", type number},
        {"net_gmv", type number},
        {"net_revenue", type number},
        {"rider_cost", type number},
        {"packaging_cost", type number},
        {"variable_contribution", type number},
        {"on_time_orders", Int64.Type}
    })
in
    Typed
