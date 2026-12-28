# Data Dictionary — E-Commerce Returns & Anomaly Intelligence

## Provenance Legend
- **`REAL`**: Sourced directly from the 3 public Myntra catalog files (`gatech_myntra`, `promptcloud_myntra`, `hf_json_myntra`).
- **`DERIVED`**: Programmatically parsed/standardized from `REAL` attributes (e.g., URL category slug, macro category, cleaned description).
- **`SYNTHETIC`**: Reproducibly generated (fixed seed `42`) to simulate confidential Myntra transactional order, payment, location, and return logs.

---

## Star Schema Overview

| Table | Type | Grain | Primary Key | Row Source |
| :--- | :--- | :--- | :--- | :--- |
| `Dim_Brand` | Dimension | 1 row per unique normalized brand | `brand_id` | `REAL` (+ `DERIVED` tier) |
| `Dim_Product` | Dimension | 1 row per unique real product/SKU style | `product_key` | `REAL` + `DERIVED` |
| `Dim_Customer` | Dimension | 1 row per customer | `customer_id` | `SYNTHETIC` |
| `Dim_Location` | Dimension | 1 row per Indian pincode | `pincode` | `SYNTHETIC` (real Indian city/state/pincode formats) |
| `Dim_Date` | Dimension | 1 row per calendar day (2025-01-01 to 2025-12-31) | `date_key` | `DERIVED` calendar |
| `Fact_Orders` | Fact | 1 row per order line item (`order_line_id`) | `order_line_id` | `SYNTHETIC` events linked to `REAL` `product_key` & INR prices |
| `Fact_Returns` | Fact | 1 row per return request (`return_id`) | `return_id` | `SYNTHETIC` return events |

---

## KPI Denominator Definitions (Non-Negotiable Analytics Contract)

| Metric | Formula | Grain / Denominator |
| :--- | :--- | :--- |
| **Order-Level Return Rate** | `COUNT(DISTINCT returned order_id) / COUNT(DISTINCT delivered order_id)` | Delivered orders only (excludes cancelled/undelivered orders). Primary executive KPI. |
| **Unit-Level Return Rate** | `SUM(returned_quantity) / SUM(delivered_quantity)` | Delivered units only. Prevents multi-item order distortion. |
| **Return Request Rate** | `COUNT(DISTINCT return_id) / COUNT(DISTINCT delivered order_id)` | Measures total return *requests* (including rejected/cancelled return requests if any). Distinguished from completed returns. |
| **Brand Return Rate (Order-Line / Unit)** | `SUM(CASE WHEN return_status IN ('Completed','Approved','Refunded') THEN returned_qty ELSE 0 END) / SUM(delivered_qty)` | Delivered units for that brand. Brand KPIs use a minimum volume guardrail (`delivered_units >= 150` annual, `>= 30` per monitoring window) to avoid noisy percentages on low-volume brands. |
| **Category Return Rate** | Same as brand, grouped by `category_name` | Delivered units in that category. |
| **SKU Return Rate** | Same as brand, grouped by `product_key` / `sku` | Delivered units for that SKU (`delivered_units >= 15` for spike ranking). |
| **Return Rate by Reason** | `COUNT(DISTINCT return_id WHERE reason=X) / COUNT(DISTINCT delivered order_line_id)` *(Reason Share = `reason_X / total_returns`)* | Always distinguish **Reason-Attributed Return Rate** (share of delivered) from **Reason Share** (share of returns). |
| **WoW Change** | `(Current Week Return Rate - Prior Week Return Rate)` in **percentage points (pp)** and relative **%** | Note both pp and relative % to avoid misleading high % jumps on low baselines. |
| **MoM Change** | `(Current Month Return Rate - Prior Month Return Rate)` in **pp** and relative **%** | Same as above. |

---

## Table Specifications

### 1. `Dim_Brand`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `brand_id` | INTEGER | PK | `DERIVED` | Surrogate key |
| `brand_name` | TEXT NOT NULL UNIQUE | - | `REAL` | Standardized display brand name |
| `brand_slug` | TEXT NOT NULL | - | `DERIVED` | Lowercase alphanumeric key for deduplication |
| `brand_tier` | TEXT | - | `DERIVED` | `Premium` (median price ≥ ₹2,500), `Mid-Market` (₹1,000–₹2,499), `Value` (< ₹1,000) |
| `catalog_sku_count` | INTEGER | - | `DERIVED` | Number of unique real catalog products mapped |
| `avg_catalog_price_inr` | REAL | - | `DERIVED` | Mean real catalog price in INR |
| `primary_category` | TEXT | - | `DERIVED` | Most frequent macro category for the brand |
| `is_focus_brand` | INTEGER | - | `DERIVED` | `1` for top brands with higher simulated sales velocity |

### 2. `Dim_Product`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `product_key` | INTEGER | PK | `DERIVED` | Surrogate product/style key |
| `product_id` | TEXT NOT NULL | - | `REAL` | Real Myntra `Product_id` / `sku` |
| `sku_code` | TEXT NOT NULL UNIQUE | - | `REAL`/`DERIVED` | Real `variant_sku` where present, else `{product_id}_STD` |
| `brand_id` | INTEGER NOT NULL | FK → `Dim_Brand` | `DERIVED` | Linked brand |
| `product_name` | TEXT NOT NULL | - | `REAL` | Cleaned product title |
| `category_name` | TEXT NOT NULL | - | `DERIVED` | Standardized macro category (7 categories) |
| `sub_category` | TEXT | - | `DERIVED` | Harmonized sub-category (e.g., `Kurtas`, `Jeans`, `Tops`, `Dresses`) |
| `raw_category` | TEXT | - | `REAL` | Original URL slug / `product_type` for lineage |
| `gender` | TEXT | - | `REAL`/`DERIVED` | `Women`, `Men`, `Girls`, `Boys`, `Unisex` |
| `material` | TEXT | - | `REAL` | `dominant_material` where available (`Unknown` otherwise) |
| `color` | TEXT | - | `REAL` | `dominant_color` / `actual_color` where available |
| `size_label` | TEXT | - | `REAL` | Real size variant where available, else `Multi-Size` |
| `selling_price_inr` | REAL NOT NULL | - | `REAL` | Actual selling price in INR (> 0) |
| `mrp_inr` | REAL | - | `REAL`/`DERIVED` | MRP where available; else derived realistic discount mark-up |
| `discount_pct` | REAL | - | `DERIVED` | `(mrp_inr - selling_price_inr) / mrp_inr` |
| `product_url` | TEXT | - | `REAL` | Original Myntra listing URL (when available) |
| `source_dataset` | TEXT NOT NULL | - | `DERIVED` | `gatech_myntra`, `promptcloud_myntra`, or `hf_json_myntra` |
| `is_real_catalog` | INTEGER NOT NULL | - | `DERIVED` | Always `1` |

### 3. `Dim_Customer`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `customer_id` | TEXT | PK | `SYNTHETIC` | Unique ID (`CUST_00001`–`CUST_18000`) |
| `signup_date` | TEXT (ISO) | - | `SYNTHETIC` | First account registration date |
| `customer_age_band` | TEXT | - | `SYNTHETIC` | `18-24`, `25-34`, `35-44`, `45+` |
| `primary_gender_pref` | TEXT | - | `SYNTHETIC` | `Women`, `Men`, `Mixed` |
| `pincode` | TEXT NOT NULL | FK → `Dim_Location` | `SYNTHETIC` | Home delivery pincode |
| `acquisition_channel` | TEXT | - | `SYNTHETIC` | `Organic`, `App Install Ads`, `Referral`, `Social/Influencer`, `EOSS Campaign` |
| `customer_segment_prior` | TEXT | - | `SYNTHETIC` | Neutral analytical tag (e.g., `Standard`, `Frequent Shopper`, `High-Trial`) — **never labeled fraudulent** |

### 4. `Dim_Location`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `pincode` | TEXT | PK | `SYNTHETIC` | 6-digit Indian pincode |
| `city` | TEXT NOT NULL | - | `REAL` ref | City name (e.g., Bengaluru, Mumbai, Delhi, Gurugram, Pune, Jaipur, Lucknow) |
| `state` | TEXT NOT NULL | - | `REAL` ref | Indian state / UT |
| `region` | TEXT NOT NULL | - | `REAL` ref | `North`, `South`, `West`, `East`, `Central` |
| `city_tier` | TEXT NOT NULL | - | `DERIVED` | `Tier 1`, `Tier 2`, `Tier 3` |
| `fulfillment_zone` | TEXT NOT NULL | - | `SYNTHETIC` | Primary regional logistics hub |

### 5. `Dim_Date`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `date_key` | TEXT (YYYY-MM-DD) | PK | `DERIVED` | Calendar date |
| `year` / `quarter` / `month_num` / `month_name` | INT/TEXT | - | `DERIVED` | Standard calendar hierarchy |
| `iso_week` / `week_start_date` | INT/TEXT | - | `DERIVED` | ISO week & Monday start date for WoW charts |
| `day_of_week` / `is_weekend` | TEXT/INT | - | `DERIVED` | Weekday vs weekend analysis |
| `retail_event_flag` | TEXT | - | `SYNTHETIC` | `Normal`, `EOSS Summer`, `Festive/Diwali Sale`, `EOSS Winter`, `Republic Day Sale` |

### 6. `Fact_Orders`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `order_line_id` | TEXT | PK | `SYNTHETIC` | Unique line-item ID (`OL_000001`+) |
| `order_id` | TEXT NOT NULL | - | `SYNTHETIC` | Order ID (`ORD_000001`+; multi-item orders share `order_id`) |
| `customer_id` | TEXT NOT NULL | FK → `Dim_Customer` | `SYNTHETIC` | Ordering customer |
| `product_key` | INTEGER NOT NULL | FK → `Dim_Product` | `REAL` ref | Real catalog product ordered |
| `brand_id` | INTEGER NOT NULL | FK → `Dim_Brand` | `REAL` ref | Denormalized for query convenience |
| `pincode` | TEXT NOT NULL | FK → `Dim_Location` | `SYNTHETIC` | Delivery pincode |
| `order_date` | TEXT (YYYY-MM-DD) | FK → `Dim_Date` | `SYNTHETIC` | Order placement date |
| `delivery_date` | TEXT (YYYY-MM-DD) | - | `SYNTHETIC` | Delivered date (`NULL` if cancelled/undelivered) |
| `order_status` | TEXT NOT NULL | - | `SYNTHETIC` | `Delivered`, `Cancelled`, `RTO` (Return-to-Origin) |
| `payment_method` | TEXT NOT NULL | - | `SYNTHETIC` | `COD`, `UPI`, `Credit Card`, `Debit Card`, `Wallet/NetBanking` |
| `payment_group` | TEXT NOT NULL | - | `DERIVED` | `COD` vs `Prepaid` |
| `size_ordered` | TEXT | - | `SYNTHETIC` | `XS`, `S`, `M`, `L`, `XL`, `XXL`, `Free Size`, `UK7–UK10` |
| `quantity` | INTEGER NOT NULL | - | `SYNTHETIC` | Units ordered (`> 0`) |
| `unit_price_inr` | REAL NOT NULL | - | `REAL` ref | Product selling price in INR (from catalog with small campaign variance) |
| `order_line_value_inr` | REAL NOT NULL | - | `DERIVED` | `quantity * unit_price_inr` |
| `is_repeat_customer_order` | INTEGER NOT NULL | - | `DERIVED` | `0` = customer's 1st order (`New`), `1` = subsequent order (`Repeat`) |
| `data_origin` | TEXT NOT NULL | - | `DERIVED` | `SYNTHETIC_ORDER_ON_REAL_CATALOG` |

### 7. `Fact_Returns`
| Column | Type | Key | Provenance | Description |
| :--- | :--- | :--- | :--- | :--- |
| `return_id` | TEXT | PK | `SYNTHETIC` | Unique return request ID (`RET_000001`+) |
| `order_line_id` | TEXT NOT NULL | FK → `Fact_Orders` | `SYNTHETIC` | Returned order line item |
| `order_id` | TEXT NOT NULL | - | `SYNTHETIC` | Parent order ID |
| `product_key` | INTEGER NOT NULL | FK → `Dim_Product` | `REAL` ref | Returned product |
| `brand_id` | INTEGER NOT NULL | FK → `Dim_Brand` | `REAL` ref | Returned brand |
| `customer_id` | TEXT NOT NULL | FK → `Dim_Customer` | `SYNTHETIC` | Returning customer |
| `pincode` | TEXT NOT NULL | FK → `Dim_Location` | `SYNTHETIC` | Return pickup pincode |
| `return_request_date` | TEXT (YYYY-MM-DD) | FK → `Dim_Date` | `SYNTHETIC` | Date customer initiated return (`>= delivery_date`) |
| `return_completed_date` | TEXT (YYYY-MM-DD) | - | `SYNTHETIC` | Date refund/pickup completed (`NULL` if pending/rejected) |
| `days_to_return` | INTEGER | - | `DERIVED` | `return_request_date - delivery_date` |
| `returned_quantity` | INTEGER NOT NULL | - | `SYNTHETIC` | Units returned (`1 <= returned_quantity <= order.quantity`) |
| `return_status` | TEXT NOT NULL | - | `SYNTHETIC` | `Completed`, `Pending`, `Rejected` |
| `return_reason` | TEXT NOT NULL | - | `SYNTHETIC` | `Size/Fit - Too Small`, `Size/Fit - Too Large`, `Quality/Defect`, `Image Mismatch`, `Wrong Product Delivered`, `Damaged in Transit`, `Changed Mind`, `Late Delivery` |
| `reason_group` | TEXT NOT NULL | - | `DERIVED` | `Size/Fit`, `Quality/Defect`, `Image Mismatch`, `Wrong Product`, `Damaged in Transit`, `Changed Mind`, `Late Delivery` |
| `refund_amount_inr` | REAL NOT NULL | - | `DERIVED` | Refunded INR (`0` if `Rejected`) |
| `reverse_logistics_cost_inr` | REAL NOT NULL | - | `SYNTHETIC` | Estimated reverse pickup + QC handling cost per return |
| `data_origin` | TEXT NOT NULL | - | `DERIVED` | `SYNTHETIC_RETURN_EVENT` |
