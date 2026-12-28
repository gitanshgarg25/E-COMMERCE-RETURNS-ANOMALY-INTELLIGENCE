-- ============================================================================
-- 02_data_quality_checks.sql
-- Comprehensive Data Quality & Referential Integrity Audit Suite
-- Every check returns (check_id, table_name, check_name, issue_count, status)
-- ============================================================================

-- 1. Referential Integrity: Return records without valid orders
SELECT 'DQ_01' AS check_id, 'Fact_Returns' AS table_name,
       'Orphan returns without valid Fact_Orders.order_line_id' AS check_name,
       COUNT(*) AS issue_count,
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM Fact_Returns r
LEFT JOIN Fact_Orders o ON r.order_line_id = o.order_line_id
WHERE o.order_line_id IS NULL

UNION ALL
-- 2. Return linked to non-delivered (Cancelled/RTO) order
SELECT 'DQ_02', 'Fact_Returns',
       'Returns linked to non-Delivered orders (Cancelled/RTO)',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns r
JOIN Fact_Orders o ON r.order_line_id = o.order_line_id
WHERE o.order_status != 'Delivered'

UNION ALL
-- 3. Returned quantity exceeds ordered quantity
SELECT 'DQ_03', 'Fact_Returns',
       'returned_quantity > ordered quantity',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns r
JOIN Fact_Orders o ON r.order_line_id = o.order_line_id
WHERE r.returned_quantity > o.quantity

UNION ALL
-- 4. Invalid Dates: delivery_date < order_date
SELECT 'DQ_04', 'Fact_Orders',
       'delivery_date earlier than order_date',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Orders
WHERE delivery_date IS NOT NULL AND delivery_date < order_date

UNION ALL
-- 5. Invalid Dates: return_request_date < delivery_date
SELECT 'DQ_05', 'Fact_Returns',
       'return_request_date earlier than delivery_date',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns r
JOIN Fact_Orders o ON r.order_line_id = o.order_line_id
WHERE o.delivery_date IS NOT NULL AND r.return_request_date < o.delivery_date

UNION ALL
-- 6. Invalid Dates: return_completed_date < return_request_date
SELECT 'DQ_06', 'Fact_Returns',
       'return_completed_date earlier than return_request_date',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns
WHERE return_completed_date IS NOT NULL AND return_completed_date < return_request_date

UNION ALL
-- 7. Duplicate return requests per order_line_id
SELECT 'DQ_07', 'Fact_Returns',
       'Duplicate return records on same order_line_id',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'WARNING' END
FROM (
    SELECT order_line_id FROM Fact_Returns
    GROUP BY order_line_id HAVING COUNT(*) > 1
)

UNION ALL
-- 8. Duplicate SKU codes in Dim_Product
SELECT 'DQ_08', 'Dim_Product',
       'Duplicate sku_code in Dim_Product',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT sku_code FROM Dim_Product
    GROUP BY sku_code HAVING COUNT(*) > 1
)

UNION ALL
-- 9. Negative or zero quantities / prices
SELECT 'DQ_09', 'Fact_Orders',
       'Non-positive quantity, unit_price_inr, or order_line_value_inr',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Orders
WHERE quantity <= 0 OR unit_price_inr <= 0 OR order_line_value_inr <= 0

UNION ALL
-- 10. Negative refund or reverse logistics cost
SELECT 'DQ_10', 'Fact_Returns',
       'Negative refund_amount_inr or reverse_logistics_cost_inr',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns
WHERE refund_amount_inr < 0 OR reverse_logistics_cost_inr < 0

UNION ALL
-- 11. Completed return with NULL completed date or Rejected with refund > 0
SELECT 'DQ_11', 'Fact_Returns',
       'Status-field inconsistency (Completed w/o date or Rejected w/ refund)',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Returns
WHERE (return_status = 'Completed' AND return_completed_date IS NULL)
   OR (return_status = 'Rejected' AND refund_amount_inr > 0)

UNION ALL
-- 12. Missing / blank critical dimensions
SELECT 'DQ_12', 'Dim_Product',
       'Missing/blank brand_id, category_name, or product_name',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Dim_Product
WHERE brand_id IS NULL OR TRIM(category_name) = '' OR TRIM(product_name) = ''

UNION ALL
-- 13. Brand ID mismatch between Fact_Orders and Dim_Product
SELECT 'DQ_13', 'Fact_Orders',
       'Denormalized brand_id mismatch vs Dim_Product',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Orders o
JOIN Dim_Product p ON o.product_key = p.product_key
WHERE o.brand_id != p.brand_id

UNION ALL
-- 14. Delivered orders missing delivery_date
SELECT 'DQ_14', 'Fact_Orders',
       'Delivered orders with NULL delivery_date',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Orders
WHERE order_status = 'Delivered' AND delivery_date IS NULL

UNION ALL
-- 15. Payment method / group mismatch
SELECT 'DQ_15', 'Fact_Orders',
       'payment_group inconsistent with payment_method',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Fact_Orders
WHERE (payment_method = 'COD' AND payment_group != 'COD')
   OR (payment_method != 'COD' AND payment_group != 'Prepaid')

UNION ALL
-- 16. Inconsistent / unapproved category values
SELECT 'DQ_16', 'Dim_Product',
       'Unrecognized category_name outside standard 7-category taxonomy',
       COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM Dim_Product
WHERE category_name NOT IN (
    'Topwear', 'Bottomwear', 'Ethnic Wear', 'Dresses & Jumpsuits',
    'Footwear', 'Accessories & Beauty', 'Home & Lifestyle'
);
