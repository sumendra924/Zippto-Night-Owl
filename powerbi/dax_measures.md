# DAX Measures Library — Zippto Night Owl

Use display format `₹#,##0.00` for currency per order, `₹#,##0` for totals, `#,##0` for counts, and `0.00%` for percentages. Every ratio safely returns `BLANK()` when its denominator is zero.

```dax
// --- Core Volume & GMV ---
Total Orders =
    SUM ( fact_orders_public[orders] )

Night Orders =
    CALCULATE ( [Total Orders], fact_orders_public[is_night] = 1 )

Day Orders =
    CALCULATE ( [Total Orders], fact_orders_public[is_night] = 0 )

Gross GMV =
    SUM ( fact_orders_public[gross_gmv] )

Refund Amount =
    SUM ( fact_orders_public[refund_amount] )

Net GMV =
    SUM ( fact_orders_public[net_gmv] )

Gross AOV =
    DIVIDE ( [Gross GMV], [Total Orders], BLANK () )

On-Time % =
    DIVIDE ( SUM ( fact_orders_public[on_time_orders] ), [Total Orders], BLANK () )

Refund Rate % =
    DIVIDE ( [Refund Amount], [Gross GMV], BLANK () )

Night Share % =
    DIVIDE ( [Night Orders], [Total Orders], BLANK () )

// --- Variable Economics (Literal cost_sheet.json) ---
Net Revenue =
    SUM ( fact_orders_public[net_revenue] )

Rider Cost =
    SUM ( fact_orders_public[rider_cost] )

Packaging Cost =
    SUM ( fact_orders_public[packaging_cost] )

Variable CM =
    SUM ( fact_orders_public[variable_contribution] )

Variable CM per Order =
    DIVIDE ( [Variable CM], [Total Orders], BLANK () )

// --- Night Store Fixed-Cost Ledger (Anti-Duplication Guard) ---
// Charges ₹2,300/enabled store-night ONLY when night hours are visible AND
// experiment_group is NOT filtered (shared fixed cost is NOT incremental across arms).
Enabled Store-Nights =
    COUNTROWS ( fact_store_night_ledger )

Empty Store-Nights =
    SUM ( fact_store_night_ledger[is_empty_night] )

Night Store Fixed Cost =
    VAR IncludesNight =
        NOT ( ISFILTERED ( dim_hour[hour_band] ) )
            || "night_00_04" IN VALUES ( dim_hour[hour_band] )
    VAR ArmFiltered = ISFILTERED ( dim_experiment_arm[experiment_group] )
    RETURN
        IF (
            IncludesNight && NOT ArmFiltered,
            SUM ( fact_store_night_ledger[fixed_cost_inr] ),
            0
        )

Total Contribution =
    [Variable CM] - [Night Store Fixed Cost]

CM per Order =
    DIVIDE ( [Total Contribution], [Total Orders], BLANK () )

// --- Break-Even (City / Night Context) ---
Obs Orders per Store-Night =
    DIVIDE (
        SUM ( fact_store_night_ledger[night_orders] ),
        [Enabled Store-Nights],
        BLANK ()
    )

Night Var CM per Order =
    DIVIDE (
        CALCULATE ( [Variable CM], fact_orders_public[is_night] = 1 ),
        [Night Orders],
        BLANK ()
    )

Req Orders per Store-Night =
    IF (
        [Night Var CM per Order] > 0,
        DIVIDE ( 2300, [Night Var CM per Order], BLANK () ),
        BLANK ()
    )

Break-Even Gap =
    IF (
        NOT ISBLANK ( [Req Orders per Store-Night] ),
        [Obs Orders per Store-Night] - [Req Orders per Store-Night],
        BLANK ()
    )

// --- Experiment (Preserves Zero-Order Assigned Users!) ---
Assigned Users =
    SUM ( exp_denominators[assigned_users] )

Night Orders per Assigned User =
    DIVIDE (
        CALCULATE ( [Night Orders], ALL ( dim_hour ) ),
        [Assigned Users],
        BLANK ()
    )

Free Delivery Lift % =
    VAR FreeM =
        CALCULATE ( [Night Orders per Assigned User], dim_experiment_arm[experiment_group] = "free_delivery" )
    VAR CtrlM =
        CALCULATE ( [Night Orders per Assigned User], dim_experiment_arm[experiment_group] = "control" )
    RETURN
        IF ( CtrlM > 0, ( FreeM / CtrlM - 1 ) * 100, BLANK () )

// --- Exact Night Repeat Rate (Supported Single-Select Slices + City x Arm) ---
// NEVER sums distinct customer counts across slices!
Night Repeat Rate % =
    VAR cVal = IF ( HASONEVALUE ( dim_city[city] ), SELECTEDVALUE ( dim_city[city] ), "All" )
    VAR wVal = IF ( HASONEVALUE ( dim_date[launch_week] ), FORMAT ( SELECTEDVALUE ( dim_date[launch_week] ), "0" ), "All" )
    VAR aVal = IF ( HASONEVALUE ( dim_experiment_arm[experiment_group] ), SELECTEDVALUE ( dim_experiment_arm[experiment_group] ), "All" )
    VAR Hit =
        CALCULATE (
            MAX ( repeat_exact[repeat_rate_pct] ),
            FILTER (
                repeat_exact,
                repeat_exact[city] = cVal
                    && repeat_exact[launch_week] = wVal
                    && repeat_exact[experiment_group] = aVal
            )
        )
    RETURN
        IF ( ISBLANK ( Hit ), BLANK (), Hit / 100 )

// --- Dynamic Page Title ---
Dynamic Title P1 =
    VAR CityTxt = IF ( HASONEVALUE ( dim_city[city] ), SELECTEDVALUE ( dim_city[city] ), "All Cities" )
    VAR WeekTxt = IF ( HASONEVALUE ( dim_date[launch_week] ), "Week " & SELECTEDVALUE ( dim_date[launch_week] ), "Weeks 1–8 Post-Launch" )
    RETURN
        "Zippto Night Owl — " & CityTxt & " | " & WeekTxt
```
