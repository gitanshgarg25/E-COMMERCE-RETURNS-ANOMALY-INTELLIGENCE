-- ============================================================================
-- 05_brand_category_sku_analysis.sql
-- Priority 1 (SQL): Brand, Category & SKU Performance + Ranking & Pareto
-- ============================================================================

-- QUERY Q05: Brand-Level Return Performance (Volume-Qualified, RANK & DENSE_RANK)
-- Business Question: Which brands with meaningful order volume (>= 200 delivered units)
--   have the highest return rates, and how do they compare to the platform baseline?
-- SQL Technique: CTE + Window AVG() for platform baseline + RANK() vs DENSE_RANK() + HAVING
-- Interview Q: Why filter by HAVING SUM(ordered_qty) >= 200? What's RANK vs DENSE_RANK?
WITH platform AS (
    SELECT 1.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0) AS plat_rate
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
),
brand_stats AS (
    SELECT
        brand_id,
        brand_name,
        brand_tier,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
        ROUND(SUM(order_line_value_inr), 2) AS gross_gmv_inr,
        ROUND(SUM(refund_amount_inr), 2) AS refund_inr,
        ROUND(SUM(reverse_logistics_cost_inr), 2) AS reverse_logistics_inr,
        ROUND(100.0 * SUM(CASE WHEN reason_group = 'Size/Fit' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS size_fit_rate_pct,
        ROUND(100.0 * SUM(CASE WHEN reason_group = 'Quality/Defect' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS quality_rate_pct,
        ROUND(100.0 * SUM(CASE WHEN reason_group = 'Image Mismatch' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS image_mismatch_rate_pct,
        ROUND(100.0 * SUM(CASE WHEN reason_group = 'Wrong Product' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS wrong_product_rate_pct
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY brand_id, brand_name, brand_tier
    HAVING SUM(ordered_qty) >= 200
)
SELECT
    DENSE_RANK() OVER (ORDER BY bs.return_rate_pct DESC) AS return_rate_dense_rank,
    RANK() OVER (ORDER BY bs.returned_units DESC) AS return_volume_rank,
    bs.brand_name,
    bs.brand_tier,
    bs.delivered_orders,
    bs.delivered_units,
    bs.returned_units,
    bs.return_rate_pct,
    ROUND(100.0 * p.plat_rate, 2) AS platform_baseline_pct,
    ROUND(bs.return_rate_pct - 100.0 * p.plat_rate, 2) AS diff_vs_platform_pp,
    bs.size_fit_rate_pct,
    bs.quality_rate_pct,
    bs.image_mismatch_rate_pct,
    bs.wrong_product_rate_pct,
    bs.refund_inr,
    bs.reverse_logistics_inr
FROM brand_stats bs
CROSS JOIN platform p
ORDER BY bs.return_rate_pct DESC
LIMIT 30;

-- QUERY Q06: Category Return Contribution & Pareto Running Total
-- Business Question: Which product categories contribute disproportionately to total
--   returns compared with their share of delivered units?
-- SQL Technique: Window SUM() OVER (...) for cumulative Pareto share
WITH cat_agg AS (
    SELECT
        category_name,
        COUNT(DISTINCT order_id) AS delivered_orders,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
        ROUND(SUM(order_line_value_inr), 2) AS gross_gmv_inr,
        ROUND(SUM(refund_amount_inr), 2) AS refund_inr,
        ROUND(SUM(reverse_logistics_cost_inr), 2) AS reverse_logistics_inr
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY category_name
)
SELECT
    category_name,
    delivered_orders,
    delivered_units,
    returned_units,
    return_rate_pct,
    ROUND(100.0 * delivered_units / SUM(delivered_units) OVER (), 2) AS share_of_units_pct,
    ROUND(100.0 * returned_units / SUM(returned_units) OVER (), 2) AS share_of_returns_pct,
    ROUND((1.0 * returned_units / SUM(returned_units) OVER ())
          / NULLIF(1.0 * delivered_units / SUM(delivered_units) OVER (), 0), 2) AS contribution_index,
    ROUND(100.0 * SUM(returned_units) OVER (ORDER BY returned_units DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / SUM(returned_units) OVER (), 2) AS cumulative_return_share_pct,
    refund_inr,
    reverse_logistics_inr
FROM cat_agg
ORDER BY returned_units DESC;

-- QUERY Q07: Sub-Category Drill-Down
SELECT
    category_name,
    sub_category,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Size/Fit' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS size_fit_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Quality/Defect' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS quality_rate_pct,
    ROUND(SUM(refund_amount_inr), 2) AS refund_inr
FROM vw_order_returns_flat
WHERE order_status = 'Delivered'
GROUP BY category_name, sub_category
HAVING SUM(ordered_qty) >= 100
ORDER BY return_rate_pct DESC;

-- QUERY Q08: Top High-Return SKUs (Volume-Qualified >= 40 Delivered Units)
-- Business Question: Which individual SKUs are disproportionately driving returns,
--   and what is the single dominant return reason on each SKU?
WITH sku_base AS (
    SELECT
        product_key,
        sku_code,
        brand_name,
        category_name,
        sub_category,
        product_name,
        SUM(ordered_qty) AS delivered_units,
        SUM(completed_returned_qty) AS returned_units,
        ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
        ROUND(SUM(refund_amount_inr), 2) AS refund_inr
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY product_key, sku_code, brand_name, category_name, sub_category, product_name
    HAVING SUM(ordered_qty) >= 40
),
sku_reason_ranked AS (
    SELECT
        product_key,
        reason_group,
        SUM(returned_qty) AS r_units,
        ROW_NUMBER() OVER (PARTITION BY product_key ORDER BY SUM(returned_qty) DESC) AS rn
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered' AND has_return_request = 1
    GROUP BY product_key, reason_group
)
SELECT
    sb.sku_code,
    sb.brand_name,
    sb.category_name,
    sb.sub_category,
    sb.product_name,
    sb.delivered_units,
    sb.returned_units,
    sb.return_rate_pct,
    sr.reason_group AS top_return_reason,
    sr.r_units AS top_reason_units,
    sb.refund_inr
FROM sku_base sb
LEFT JOIN sku_reason_ranked sr ON sb.product_key = sr.product_key AND sr.rn = 1
ORDER BY sb.return_rate_pct DESC, sb.returned_units DESC
LIMIT 25;

-- QUERY Q09: Brand x Return Reason Matrix (Conditional Aggregation / Pivot in SQL)
-- Business Question: Across the top 15 brands by volume, what is the return-reason mix?
WITH top_brands AS (
    SELECT brand_id FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    GROUP BY brand_id
    ORDER BY SUM(ordered_qty) DESC
    LIMIT 15
)
SELECT
    f.brand_name,
    SUM(f.ordered_qty) AS delivered_units,
    SUM(f.completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(f.completed_returned_qty) / NULLIF(SUM(f.ordered_qty), 0), 2) AS return_rate_pct,
    SUM(CASE WHEN f.reason_group = 'Size/Fit' THEN f.returned_qty ELSE 0 END) AS size_fit_units,
    SUM(CASE WHEN f.reason_group = 'Quality/Defect' THEN f.returned_qty ELSE 0 END) AS quality_units,
    SUM(CASE WHEN f.reason_group = 'Image Mismatch' THEN f.returned_qty ELSE 0 END) AS image_mismatch_units,
    SUM(CASE WHEN f.reason_group = 'Wrong Product' THEN f.returned_qty ELSE 0 END) AS wrong_product_units,
    SUM(CASE WHEN f.reason_group = 'Damaged in Transit' THEN f.returned_qty ELSE 0 END) AS damaged_transit_units,
    SUM(CASE WHEN f.reason_group IN ('Changed Mind', 'Late Delivery') THEN f.returned_qty ELSE 0 END) AS other_units
FROM vw_order_returns_flat f
INNER JOIN top_brands tb ON f.brand_id = tb.brand_id
WHERE f.order_status = 'Delivered'
GROUP BY f.brand_name
ORDER BY return_rate_pct DESC;
