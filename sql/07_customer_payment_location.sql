-- ============================================================================
-- 07_customer_payment_location.sql
-- Priority 1 (SQL): Customer Cohorts, COD vs Prepaid & Location Hotspots
-- ============================================================================

-- QUERY Q14: New vs Repeat Customer Orders
-- Business Question: Do first-time (New) orders return at a different rate than
--   Repeat customer orders?
SELECT
    customer_order_type,
    COUNT(DISTINCT customer_id) AS unique_customers,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS unit_return_rate_pct,
    ROUND(SUM(order_line_value_inr) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS aov_inr,
    ROUND(100.0 * SUM(CASE WHEN payment_group = 'COD' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cod_share_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Size/Fit' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS size_fit_rate_pct
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY customer_order_type;

-- QUERY Q15: Customer Return-Frequency Cohort Analysis (Neutral Terminology!)
-- Business Question: Comparing Low-, Moderate-, and High-Return customers
--   (among customers with >= 3 delivered orders so % is meaningful), how do
--   order frequency, AOV, COD preference, and return reasons differ?
-- Important: Never label high-return customers "fraudulent" without evidence!
WITH cust_summary AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        1.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS cust_return_rate,
        SUM(order_line_value_inr) AS total_gmv_inr,
        SUM(CASE WHEN payment_group = 'COD' THEN 1 ELSE 0 END) AS cod_lines,
        COUNT(*) AS total_lines,
        SUM(CASE WHEN reason_group = 'Size/Fit' THEN returned_qty ELSE 0 END) AS size_fit_returns
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
    HAVING COUNT(DISTINCT order_id) >= 3
),
bucketed AS (
    SELECT
        *,
        CASE
            WHEN cust_return_rate = 0 THEN 'Zero-Return (0%)'
            WHEN cust_return_rate <= 0.25 THEN 'Low-Return (1-25%)'
            WHEN cust_return_rate <= 0.50 THEN 'Moderate-Return (26-50%)'
            ELSE 'High-Return (>50%)'
        END AS return_cohort
    FROM cust_summary
)
SELECT
    return_cohort,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_multi_order_customers,
    ROUND(AVG(delivered_orders), 2) AS avg_orders_per_customer,
    SUM(delivered_units) AS total_delivered_units,
    SUM(returned_units) AS total_returned_units,
    ROUND(100.0 * SUM(returned_units) / NULLIF(SUM(delivered_units), 0), 2) AS cohort_return_rate_pct,
    ROUND(AVG(total_gmv_inr / delivered_orders), 2) AS avg_aov_inr,
    ROUND(100.0 * SUM(cod_lines) / NULLIF(SUM(total_lines), 0), 2) AS cod_share_pct,
    ROUND(100.0 * SUM(size_fit_returns) / NULLIF(SUM(returned_units), 0), 2) AS size_share_of_returns_pct
FROM bucketed
GROUP BY return_cohort
ORDER BY cohort_return_rate_pct ASC;

-- QUERY Q16: First-Order Cohort Return Behavior (Using ROW_NUMBER)
-- Business Question: Check customer's VERY FIRST delivered order return rate by
--   acquisition channel — helps evaluate campaign quality.
WITH ranked_orders AS (
    SELECT
        customer_id,
        order_id,
        acquisition_channel,
        order_date,
        ordered_qty,
        completed_returned_qty,
        order_line_value_inr,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_line_id) AS line_rn
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
)
SELECT
    acquisition_channel,
    COUNT(*) AS first_order_lines,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS first_order_return_rate_pct,
    ROUND(AVG(order_line_value_inr), 2) AS avg_first_line_value_inr
FROM ranked_orders
WHERE line_rn = 1
GROUP BY acquisition_channel
ORDER BY first_order_return_rate_pct DESC;

-- QUERY Q17: COD vs Prepaid & Detailed Payment Method Breakdown
-- Business Question: How do COD and Prepaid differ in RTO rate, return rate,
--   AOV, and reverse-logistics cost?
SELECT
    payment_group,
    payment_method,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'RTO' THEN order_id END) AS rto_orders,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN order_status = 'RTO' THEN order_id END) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS rto_rate_pct,
    SUM(CASE WHEN order_status = 'Delivered' THEN ordered_qty ELSE 0 END) AS delivered_units,
    SUM(CASE WHEN order_status = 'Delivered' THEN completed_returned_qty ELSE 0 END) AS returned_units,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Delivered' THEN completed_returned_qty ELSE 0 END)
          / NULLIF(SUM(CASE WHEN order_status = 'Delivered' THEN ordered_qty ELSE 0 END), 0), 2) AS unit_return_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN order_line_value_inr ELSE 0 END)
          / NULLIF(COUNT(DISTINCT CASE WHEN order_status = 'Delivered' THEN order_id END), 0), 2) AS delivered_aov_inr,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN reverse_logistics_cost_inr ELSE 0 END), 2) AS reverse_logistics_inr
FROM vw_order_returns_flat
GROUP BY payment_group, payment_method
ORDER BY unit_return_rate_pct DESC;

-- QUERY Q18: City & Fulfillment Hub Return & Damaged-in-Transit Analysis
-- Business Question: Which cities / hubs experience elevated returns or transit damage?
SELECT
    city,
    state,
    region,
    city_tier,
    fulfillment_zone,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Damaged in Transit' THEN returned_qty ELSE 0 END)
          / NULLIF(SUM(ordered_qty), 0), 2) AS damaged_transit_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN payment_group = 'COD' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cod_share_pct
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY city, state, region, city_tier, fulfillment_zone
ORDER BY return_rate_pct DESC
LIMIT 20;

-- QUERY Q19: Top 15 High-Return Pincodes (Volume >= 250 Delivered Units)
SELECT
    pincode,
    city,
    region,
    city_tier,
    fulfillment_zone,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Damaged in Transit' THEN returned_qty ELSE 0 END)
          / NULLIF(SUM(ordered_qty), 0), 2) AS damaged_transit_rate_pct
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY pincode, city, region, city_tier, fulfillment_zone
HAVING SUM(ordered_qty) >= 250
ORDER BY return_rate_pct DESC
LIMIT 15;
