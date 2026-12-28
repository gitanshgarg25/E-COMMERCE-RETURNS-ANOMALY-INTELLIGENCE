-- ============================================================================
-- 08_root_cause_investigations.sql
-- Priority 1 (SQL): Diagnostic Drill-Downs for the 5 Core Case Investigations
-- Note: Compare IN-WINDOW vs NON-WINDOW baselines on the exact same entity.
-- ============================================================================

-- QUERY Q20: Before/During/After Return-Reason Shift on Flagged Brand Windows
-- Business Question: For each flagged brand anomaly, what shifted during the
--   spike window compared with the rest of the year?
WITH cases AS (
    SELECT 'Tokyo Talkies' AS b, 'Bottomwear' AS c, 32 AS w_start, 40 AS w_end, 'Case 1: Tokyo Talkies Bottomwear' AS case_label
    UNION ALL SELECT 'SASSAFRAS', 'Topwear', 41, 46, 'Case 2: SASSAFRAS Topwear'
    UNION ALL SELECT 'Anouk', 'Ethnic Wear', 22, 28, 'Case 3: Anouk Ethnic Wear'
    UNION ALL SELECT 'Roadster', 'Bottomwear', 47, 51, 'Case 4: Roadster Bottomwear'
)
SELECT
    cs.case_label,
    CASE WHEN f.iso_week BETWEEN cs.w_start AND cs.w_end THEN 'Anomaly Window' ELSE 'Rest of Year (Baseline)' END AS period_label,
    SUM(f.ordered_qty) AS delivered_units,
    SUM(f.completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(f.completed_returned_qty) / NULLIF(SUM(f.ordered_qty), 0), 2) AS return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN f.reason_group = 'Size/Fit' THEN f.returned_qty ELSE 0 END) / NULLIF(SUM(f.ordered_qty), 0), 2) AS size_fit_pct,
    ROUND(100.0 * SUM(CASE WHEN f.reason_group = 'Quality/Defect' THEN f.returned_qty ELSE 0 END) / NULLIF(SUM(f.ordered_qty), 0), 2) AS quality_pct,
    ROUND(100.0 * SUM(CASE WHEN f.reason_group = 'Image Mismatch' THEN f.returned_qty ELSE 0 END) / NULLIF(SUM(f.ordered_qty), 0), 2) AS image_mismatch_pct,
    ROUND(100.0 * SUM(CASE WHEN f.reason_group = 'Wrong Product' THEN f.returned_qty ELSE 0 END) / NULLIF(SUM(f.ordered_qty), 0), 2) AS wrong_product_pct,
    ROUND(100.0 * SUM(CASE WHEN f.payment_group = 'COD' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cod_share_pct,
    ROUND(100.0 * SUM(CASE WHEN f.customer_order_type = 'New' THEN 1 ELSE 0 END) / COUNT(*), 2) AS new_cust_share_pct
FROM vw_order_returns_flat f
INNER JOIN cases cs ON f.brand_name = cs.b AND f.category_name = cs.c
WHERE f.order_status = 'Delivered'
GROUP BY cs.case_label, period_label
ORDER BY cs.case_label, period_label DESC;

-- QUERY Q21: Case 5 — Jaipur & Lucknow Regional Transit Damage Check
SELECT
    city,
    CASE WHEN iso_week BETWEEN 18 AND 25 THEN 'Weeks 18-25 (Spike Window)' ELSE 'Rest of Year (Baseline)' END AS period_label,
    COUNT(DISTINCT brand_name) AS brands_affected,
    SUM(ordered_qty) AS delivered_units,
    SUM(completed_returned_qty) AS returned_units,
    ROUND(100.0 * SUM(completed_returned_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS return_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Damaged in Transit' THEN returned_qty ELSE 0 END) / NULLIF(SUM(ordered_qty), 0), 2) AS damaged_transit_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reason_group = 'Damaged in Transit' THEN returned_qty ELSE 0 END) / NULLIF(SUM(returned_qty), 0), 2) AS damaged_share_of_returns_pct
FROM vw_order_returns_flat
WHERE order_status = 'Delivered' AND city IN ('Jaipur', 'Lucknow')
GROUP BY city, period_label
ORDER BY city, period_label DESC;

-- QUERY Q22: SKU Concentration Check During Anomaly Windows (Top 5 SKUs per Case)
SELECT *
FROM (
    SELECT
        f.brand_name,
        f.category_name,
        f.sku_code,
        SUBSTR(f.product_name, 1, 55) AS short_name,
        SUM(f.ordered_qty) AS win_delivered_units,
        SUM(f.completed_returned_qty) AS win_returned_units,
        ROUND(100.0 * SUM(f.completed_returned_qty) / NULLIF(SUM(f.ordered_qty), 0), 2) AS win_return_rate_pct,
        ROW_NUMBER() OVER (PARTITION BY f.brand_name ORDER BY SUM(f.completed_returned_qty) DESC) AS rn
    FROM vw_order_returns_flat f
    WHERE f.order_status = 'Delivered'
      AND (
          (f.brand_name = 'Tokyo Talkies' AND f.category_name = 'Bottomwear' AND f.iso_week BETWEEN 32 AND 40)
       OR (f.brand_name = 'SASSAFRAS'     AND f.category_name = 'Topwear'    AND f.iso_week BETWEEN 41 AND 46)
       OR (f.brand_name = 'Anouk'         AND f.category_name = 'Ethnic Wear' AND f.iso_week BETWEEN 22 AND 28)
       OR (f.brand_name = 'Roadster'      AND f.iso_week BETWEEN 47 AND 51)
      )
    GROUP BY f.brand_name, f.category_name, f.sku_code, short_name
    HAVING SUM(f.ordered_qty) >= 8
)
WHERE rn <= 5
ORDER BY brand_name, win_return_rate_pct DESC;
