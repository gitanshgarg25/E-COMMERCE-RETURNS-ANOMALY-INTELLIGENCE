# Data Quality & ETL Audit Report (Stage 3)

**Database:** `data/processed/myntra_returns.db` (SQLite, `PRAGMA foreign_keys = ON`)
**Generated:** 2026-12-28T10:00:27 UTC | **Random Seed:** `42`

## 1. Loaded Table Summary & Data Provenance

| Table | Rows | Data Origin |
| :--- | ---: | :--- |
| `Dim_Brand` | 499 | REAL Myntra brands + derived tier |
| `Dim_Product` | 3,902 | REAL Myntra catalog SKUs (3 public sources) |
| `Dim_Location` | 140 | Real Indian city/state/pincode format (synthetic assignments) |
| `Dim_Customer` | 18,000 | SYNTHETIC |
| `Dim_Date` | 365 | Derived Calendar (2025-01-01 to 2025-12-31) |
| `Fact_Orders` | 62,937 lines (50,000 orders; 46,827 delivered) | SYNTHETIC events on REAL catalog |
| `Fact_Returns` | 13,830 return requests (12,870 completed units / 64,154 delivered units) | SYNTHETIC return events |

## 2. Raw ETL Cleaning Actions Executed

| Source | Action | Rows Affected |
| :--- | :--- | ---: |
| `myntra_products_gatech.csv` | Rows loaded (HTML sanitized) (2594 valid of 2594 raw) | 0 |
| `myntra_catalog_raw.csv` | Blank trailing rows dropped (Dropped 14000 blank rows out of 15000; retained 1000 real SKU rows) | 14,000 |
| `myntra_catalog_raw.csv` | Selling price > MRP capped to selling price (Ensured mrp_inr >= selling_price_inr) | 0 |
| `myntra_fashion_catalog.json` | Rows loaded & keyword-categorized (308 valid of 308 raw) | 0 |
| `Dim_Product` | Duplicate sku_code removed (Final unique SKUs: 3902) | 0 |

## 3. SQL Data Quality Check Results (`sql/03_data_quality_checks.sql`)

| Check ID | Table | Validation Check | Issue Count | Status |
| :--- | :--- | :--- | ---: | :---: |
| `DQ_01` | `Fact_Returns` | Orphan returns without valid Fact_Orders.order_line_id | 0 | **PASS** |
| `DQ_02` | `Fact_Returns` | Returns linked to non-Delivered orders (Cancelled/RTO) | 0 | **PASS** |
| `DQ_03` | `Fact_Returns` | returned_quantity > ordered quantity | 0 | **PASS** |
| `DQ_04` | `Fact_Orders` | delivery_date earlier than order_date | 0 | **PASS** |
| `DQ_05` | `Fact_Returns` | return_request_date earlier than delivery_date | 0 | **PASS** |
| `DQ_06` | `Fact_Returns` | return_completed_date earlier than return_request_date | 0 | **PASS** |
| `DQ_07` | `Fact_Returns` | Duplicate return records on same order_line_id | 0 | **PASS** |
| `DQ_08` | `Dim_Product` | Duplicate sku_code in Dim_Product | 0 | **PASS** |
| `DQ_09` | `Fact_Orders` | Non-positive quantity, unit_price_inr, or order_line_value_inr | 0 | **PASS** |
| `DQ_10` | `Fact_Returns` | Negative refund_amount_inr or reverse_logistics_cost_inr | 0 | **PASS** |
| `DQ_11` | `Fact_Returns` | Status-field inconsistency (Completed w/o date or Rejected w/ refund) | 0 | **PASS** |
| `DQ_12` | `Dim_Product` | Missing/blank brand_id, category_name, or product_name | 0 | **PASS** |
| `DQ_13` | `Fact_Orders` | Denormalized brand_id mismatch vs Dim_Product | 0 | **PASS** |
| `DQ_14` | `Fact_Orders` | Delivered orders with NULL delivery_date | 0 | **PASS** |
| `DQ_15` | `Fact_Orders` | payment_group inconsistent with payment_method | 0 | **PASS** |
| `DQ_16` | `Dim_Product` | Unrecognized category_name outside standard 7-category taxonomy | 0 | **PASS** |

## 4. Negative Constraint Enforcement Tests (DB-Level Integrity Proof)

| Test Case | Outcome |
| :--- | :--- |
| Negative quantity rejected | PASS (blocked: CHECK constraint failed: quantity > 0) |
| delivery_date < order_date rejected | PASS (blocked: CHECK constraint failed: delivery_date IS NULL OR delivery_date >= order_date) |
| Orphan return order_line_id rejected | PASS (blocked: FOREIGN KEY constraint failed) |
| Invalid category rejected | PASS (blocked: CHECK constraint failed: category_name IN (
        'Topwear', 'Bottomwear', 'Ethnic Wear', 'Dresses & Jumpsuits',
        'Footwear', 'Accessories & Beauty', 'Home & Lifestyle'
    )) |
| Negative refund rejected | PASS (blocked: CHECK constraint failed: refund_amount_inr >= 0) |

**Overall Audit Verdict:** 16 / 16 SQL checks PASSED; 5 / 5 DB constraint tests PASSED.
