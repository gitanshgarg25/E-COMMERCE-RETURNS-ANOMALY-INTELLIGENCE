-- ============================================================================
-- 04_core_business_kpis.sql
-- Priority 1 (SQL): Executive Core KPIs & Denominator Discipline
-- ============================================================================

-- QUERY Q01: Executive Platform Scorecard
-- Business Question: What is the overall order funnel, return rate (order, line,
--   unit, and request levels), GMV impact, and reverse-logistics cost in 2025?
-- Expected Columns: total_orders, delivered_orders, cancelled_orders, rto_orders,
--   rto_rate_pct, delivered_units, completed_returned_orders, completed_returned_units,
--   order_return_rate_pct, unit_return_rate_pct, return_request_rate_pct,
--   gross_delivered_gmv_inr, refund_amount_inr, refund_pct_of_gmv, reverse_logistics_inr
-- SQL Technique: Conditional aggregation (COUNT/SUM with CASE WHEN) on vw_order_returns_flat
-- Why Used: Single scan avoids joining Fact_Returns directly to order totals (prevents fan-out).
-- Interview Q: Why must cancelled/RTO orders be excluded from the return-rate denominator?
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'Delivered' THEN order_id END) AS delivered_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'Cancelled' THEN order_id END) AS cancelled_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'RTO' THEN order_id END) AS rto_orders,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN order_status = 'RTO' THEN order_id END) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS rto_rate_pct,
    SUM(CASE WHEN order_status = 'Delivered' THEN ordered_qty ELSE 0 END) AS delivered_units,
    COUNT(DISTINCT CASE WHEN order_status = 'Delivered' AND is_completed_return = 1 THEN order_id END) AS completed_returned_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'Delivered' AND has_return_request = 1 THEN order_id END) AS requested_return_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN completed_returned_qty ELSE 0 END) AS completed_returned_units,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN order_status = 'Delivered' AND is_completed_return = 1 THEN order_id END)
          / NULLIF(COUNT(DISTINCT CASE WHEN order_status = 'Delivered' THEN order_id END), 0), 2) AS order_return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Delivered' THEN completed_returned_qty ELSE 0 END)
          / NULLIF(SUM(CASE WHEN order_status = 'Delivered' THEN ordered_qty ELSE 0 END), 0), 2) AS unit_return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Delivered' THEN has_return_request ELSE 0 END)
          / NULLIF(COUNT(CASE WHEN order_status = 'Delivered' THEN order_line_id END), 0), 2) AS line_request_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN order_line_value_inr ELSE 0 END), 2) AS gross_delivered_gmv_inr,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN refund_amount_inr ELSE 0 END), 2) AS refund_amount_inr,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Delivered' THEN refund_amount_inr ELSE 0 END)
          / NULLIF(SUM(CASE WHEN order_status = 'Delivered' THEN order_line_value_inr ELSE 0 END), 0), 2) AS refund_pct_of_gmv,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN reverse_logistics_cost_inr ELSE 0 END), 2) AS reverse_logistics_inr
FROM vw_order_returns_flat;

-- QUERY Q02: Return Status & Days-to-Return Funnel
-- Business Question: What share of return requests are Completed, Pending, or Rejected,
--   and how quickly after delivery do customers initiate returns?
SELECT
    return_status,
    COUNT(*) AS return_requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_requests,
    SUM(returned_quantity) AS total_units,
    ROUND(AVG(days_to_return), 2) AS avg_days_to_return,
    MIN(days_to_return) AS min_days,
    MAX(days_to_return) AS max_days,
    ROUND(SUM(refund_amount_inr), 2) AS total_refund_inr,
    ROUND(SUM(reverse_logistics_cost_inr), 2) AS total_reverse_logistics_inr
FROM Fact_Returns
GROUP BY return_status
ORDER BY return_requests DESC;

-- QUERY Q03: Return Reason Distribution (Both Rate & Share!)
-- Business Question: What are the top return reasons, and what % of DELIVERED units
--   vs % of TOTAL RETURNS does each reason represent?
-- Interview Q: What is the difference between "reason share" and "reason-attributed return rate"?
WITH totals AS (
    SELECT
        SUM(ordered_qty) AS total_delivered_units,
        SUM(CASE WHEN has_return_request = 1 THEN returned_qty ELSE 0 END) AS total_requested_units
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
)
SELECT
    f.reason_group,
    COUNT(f.return_id) AS return_requests,
    SUM(f.returned_qty) AS returned_units,
    ROUND(100.0 * SUM(f.returned_qty) / NULLIF(t.total_requested_units, 0), 2) AS share_of_returns_pct,
    ROUND(100.0 * SUM(f.returned_qty) / NULLIF(t.total_delivered_units, 0), 2) AS return_rate_contribution_pct,
    ROUND(SUM(f.refund_amount_inr), 2) AS refund_impact_inr,
    ROUND(SUM(f.reverse_logistics_cost_inr), 2) AS reverse_logistics_inr,
    ROUND(AVG(f.days_to_return), 2) AS avg_days_to_return
FROM vw_order_returns_flat f
CROSS JOIN totals t
WHERE f.order_status = 'Delivered' AND f.has_return_request = 1
GROUP BY f.reason_group, t.total_delivered_units, t.total_requested_units
ORDER BY returned_units DESC;

-- QUERY Q04: Return Rate by Retail Event (Normal vs EOSS vs Festive)
-- Business Question: Do major sale events (EOSS Summer/Winter, Festive/Diwali)
--   change return rates compared with normal trading days?
SELECT
    retail_event_flag,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS unit_return_rate_pct,
    ROUND(AVG(unit_price_inr), 2) AS avg_unit_price_inr,
    ROUND(100.0 * SUM(CASE WHEN payment_group = 'COD' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cod_share_pct
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY retail_event_flag
ORDER BY unit_return_rate_pct DESC;
