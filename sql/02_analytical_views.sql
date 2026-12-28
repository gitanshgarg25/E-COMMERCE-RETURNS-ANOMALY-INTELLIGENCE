-- ============================================================================
-- 02_analytical_views.sql
-- Reusable Business-Layer SQL Views for Analysis, Excel Power Query & Reporting
-- Purpose: Centralize joins & denominator logic so KPIs stay consistent.
-- ============================================================================

DROP VIEW IF EXISTS vw_order_returns_flat;
DROP VIEW IF EXISTS vw_brand_weekly;
DROP VIEW IF EXISTS vw_category_monthly;

-- 1. Flat Order-Line + Return View (Grain: 1 row per order_line_id)
-- Business Purpose: Single source of truth joining orders, returns, brand,
-- product, customer, location & date for SQL analysis and Excel Power Query.
-- Note: LEFT JOIN preserves non-returned orders so denominators stay accurate.
CREATE VIEW vw_order_returns_flat AS
SELECT
    o.order_line_id,
    o.order_id,
    o.customer_id,
    o.product_key,
    p.product_id,
    p.sku_code,
    p.product_name,
    b.brand_id,
    b.brand_name,
    b.brand_tier,
    b.is_focus_brand,
    p.category_name,
    p.sub_category,
    p.gender,
    p.material,
    p.color,
    o.size_ordered,
    c.customer_age_band,
    c.acquisition_channel,
    c.customer_segment_prior,
    o.pincode,
    l.city,
    l.state,
    l.region,
    l.city_tier,
    l.fulfillment_zone,
    o.order_date,
    d.year,
    d.quarter,
    d.month_num,
    d.month_name,
    d.year_month,
    d.iso_week,
    d.week_start_date,
    d.day_of_week,
    d.is_weekend,
    d.retail_event_flag,
    o.delivery_date,
    o.order_status,
    o.payment_method,
    o.payment_group,
    o.quantity AS ordered_qty,
    o.unit_price_inr,
    o.order_line_value_inr,
    o.is_repeat_customer_order,
    CASE WHEN o.is_repeat_customer_order = 0 THEN 'New' ELSE 'Repeat' END AS customer_order_type,
    r.return_id,
    r.return_request_date,
    r.return_completed_date,
    r.days_to_return,
    COALESCE(r.returned_quantity, 0) AS returned_qty,
    COALESCE(r.return_status, 'Not Returned') AS return_status,
    CASE WHEN r.return_id IS NOT NULL THEN 1 ELSE 0 END AS has_return_request,
    CASE WHEN r.return_status = 'Completed' THEN 1 ELSE 0 END AS is_completed_return,
    CASE WHEN r.return_status = 'Completed' THEN r.returned_quantity ELSE 0 END AS completed_returned_qty,
    COALESCE(r.return_reason, 'No Return') AS return_reason,
    COALESCE(r.reason_group, 'No Return') AS reason_group,
    COALESCE(r.refund_amount_inr, 0.0) AS refund_amount_inr,
    COALESCE(r.reverse_logistics_cost_inr, 0.0) AS reverse_logistics_cost_inr
FROM Fact_Orders o
INNER JOIN Dim_Product p  ON o.product_key = p.product_key
INNER JOIN Dim_Brand b    ON o.brand_id = b.brand_id
INNER JOIN Dim_Customer c ON o.customer_id = c.customer_id
INNER JOIN Dim_Location l ON o.pincode = l.pincode
INNER JOIN Dim_Date d     ON o.order_date = d.date_key
LEFT  JOIN Fact_Returns r ON o.order_line_id = r.order_line_id;

-- 2. Brand x ISO Week Summary View (Delivered orders only)
-- Business Purpose: Feeds statistical anomaly detection & rolling baselines.
CREATE VIEW vw_brand_weekly AS
SELECT
    brand_id,
    brand_name,
    iso_week,
    week_start_date,
    COUNT(DISTINCT order_id) AS delivered_orders,
    COUNT(order_line_id) AS delivered_lines,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS completed_returned_units,
    SUM(has_return_request) AS return_requests,
    ROUND(1.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 4) AS unit_return_rate,
    ROUND(1.0 * SUM(has_return_request) / NULLIF(COUNT(order_line_id), 0), 4) AS line_request_rate,
    ROUND(SUM(order_line_value_inr), 2) AS gross_gmv_inr,
    ROUND(SUM(refund_amount_inr), 2) AS refund_inr,
    ROUND(SUM(reverse_logistics_cost_inr), 2) AS reverse_logistics_inr
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY brand_id, brand_name, iso_week, week_start_date;

-- 3. Category x Year-Month Summary View (Delivered orders only)
CREATE VIEW vw_category_monthly AS
SELECT
    category_name,
    year_month,
    month_num,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS completed_returned_units,
    ROUND(1.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 4) AS unit_return_rate,
    ROUND(SUM(order_line_value_inr), 2) AS gross_gmv_inr,
    ROUND(SUM(refund_amount_inr), 2) AS refund_inr
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY category_name, year_month, month_num;
