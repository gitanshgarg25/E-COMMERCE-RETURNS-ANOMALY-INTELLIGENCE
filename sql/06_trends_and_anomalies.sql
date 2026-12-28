-- ============================================================================
-- 06_trends_and_anomalies.sql
-- Priority 1 (SQL): Time-Series Trends, LAG/LEAD WoW & MoM, Rolling Averages,
--   and SQL-Native Brand Spike Detection
-- ============================================================================

-- QUERY Q10: Daily Return Trend (with 7-Day Rolling Average)
-- Business Question: How do daily orders and return rates fluctuate over 2025?
WITH daily AS (
    SELECT
        order_date,
        retail_event_flag,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS daily_return_rate_pct
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY order_date, retail_event_flag
)
SELECT
    order_date,
    retail_event_flag,
    delivered_orders,
    delivered_units,
    returned_units,
    ROUND(daily_return_rate_pct, 2) AS daily_return_rate_pct,
    ROUND(AVG(daily_return_rate_pct) OVER (
        ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_7d_avg_pct
FROM daily
ORDER BY order_date;

-- QUERY Q11: Weekly Trend with WoW Change (LAG) & 4-Week Rolling Average
-- Business Question: Which weeks experienced the sharpest week-over-week jump
--   in return rate?
-- SQL Technique: LAG() for prior week + running average window + pp & relative % delta
WITH weekly AS (
    SELECT
        iso_week,
        MIN(week_start_date) AS week_start_date,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS wk_return_rate_pct
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY iso_week
)
SELECT
    iso_week,
    week_start_date,
    delivered_orders,
    delivered_units,
    returned_units,
    ROUND(wk_return_rate_pct, 2) AS wk_return_rate_pct,
    ROUND(LAG(wk_return_rate_pct, 1) OVER (ORDER BY iso_week), 2) AS prev_week_pct,
    ROUND(wk_return_rate_pct - LAG(wk_return_rate_pct, 1) OVER (ORDER BY iso_week), 2) AS wow_change_pp,
    ROUND(100.0 * (wk_return_rate_pct - LAG(wk_return_rate_pct, 1) OVER (ORDER BY iso_week))
          / NULLIF(LAG(wk_return_rate_pct, 1) OVER (ORDER BY iso_week), 0), 2) AS wow_relative_pct,
    ROUND(AVG(wk_return_rate_pct) OVER (
        ORDER BY iso_week ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_4w_avg_pct,
    SUM(returned_units) OVER (ORDER BY iso_week ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_returned_units
FROM weekly
ORDER BY iso_week;

-- QUERY Q12: Monthly Trend with MoM Change (LAG & LEAD)
SELECT
    year_month,
    month_num,
    delivered_orders,
    delivered_units,
    returned_units,
    ROUND(return_rate_pct, 2) AS return_rate_pct,
    ROUND(LAG(return_rate_pct) OVER (ORDER BY month_num), 2) AS prev_month_pct,
    ROUND(return_rate_pct - LAG(return_rate_pct) OVER (ORDER BY month_num), 2) AS mom_change_pp,
    ROUND(LEAD(return_rate_pct) OVER (ORDER BY month_num), 2) AS next_month_pct,
    gross_gmv_inr,
    refund_inr
FROM (
    SELECT
        year_month,
        month_num,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS return_rate_pct,
        ROUND(SUM(order_line_value_inr), 2) AS gross_gmv_inr,
        ROUND(SUM(refund_amount_inr), 2) AS refund_inr
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY year_month, month_num
)
ORDER BY month_num;

-- QUERY Q13: SQL-Native Brand Monthly Spike Detector (Baseline, pp Delta, Z-Score)
-- Business Question: Which brand-months deviate sharply from that brand's OWN
--   annual baseline (with minimum volume guardrail >= 40 delivered units/month)?
-- Note: SQLite lacks built-in STDDEV(), so we compute variance via AVG(x*x) - AVG(x)*AVG(x)!
WITH brand_month AS (
    SELECT
        brand_id,
        brand_name,
        year_month,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        1.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS bm_rate
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY brand_id, brand_name, year_month
    HAVING SUM(ordered_qty) >= 40
),
brand_baseline AS (
    SELECT
        brand_id,
        COUNT(*) AS active_months,
        AVG(bm_rate) AS mean_rate,
        SQRT(MAX(0.0, AVG(bm_rate * bm_rate) - AVG(bm_rate) * AVG(bm_rate))) AS std_rate
    FROM brand_month
    GROUP BY brand_id
    HAVING COUNT(*) >= 6
)
SELECT
    bm.brand_name,
    bm.year_month,
    bm.delivered_units,
    bm.returned_units,
    ROUND(100.0 * bm.bm_rate, 2) AS observed_rate_pct,
    ROUND(100.0 * bb.mean_rate, 2) AS brand_mean_pct,
    ROUND(100.0 * (bm.bm_rate - bb.mean_rate), 2) AS diff_pp,
    ROUND((bm.bm_rate - bb.mean_rate) / NULLIF(bb.std_rate, 0), 2) AS z_score,
    CASE
        WHEN (bm.bm_rate - bb.mean_rate) / NULLIF(bb.std_rate, 0) >= 2.0 AND 100.0 * (bm.bm_rate - bb.mean_rate) >= 6.0 THEN 'HIGH_SPIKE'
        WHEN (bm.bm_rate - bb.mean_rate) / NULLIF(bb.std_rate, 0) >= 1.5 AND 100.0 * (bm.bm_rate - bb.mean_rate) >= 4.0 THEN 'MODERATE_SPIKE'
        ELSE 'NORMAL'
    END AS sql_signal
FROM brand_month bm
JOIN brand_baseline bb ON bm.brand_id = bb.brand_id
WHERE (bm.bm_rate - bb.mean_rate) / NULLIF(bb.std_rate, 0) >= 1.5
  AND 100.0 * (bm.bm_rate - bb.mean_rate) >= 4.0
ORDER BY diff_pp DESC;
