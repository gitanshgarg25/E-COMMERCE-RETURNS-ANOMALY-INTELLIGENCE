# E-Commerce Returns Anomaly Intelligence

An end-to-end **SQL, Excel, Business Analysis, and Python** analytics project for detecting, monitoring, and investigating abnormal product return-rate increases in fashion e-commerce. It pairs **3 real public Myntra product catalog datasets** (`3,902` SKUs, `499` brands) with a reproducible, explicitly labeled **synthetic 2025 transactional event layer** (`50,000` orders, `62,937` line items, `13,830` return requests) loaded into a validated SQLite star schema.

> **Data Transparency Notice:** Product IDs, SKU codes, brand names, categories, descriptions, sizes, materials, and INR prices are sourced from real publicly scraped Myntra catalogs hosted on HuggingFace. Orders, customers, Indian pincode assignments, payment methods, and return events are **synthetic** (`seed = 42`) and tagged in `data_origin`. Simulated metrics demonstrate analytical workflow only and must **not** be interpreted as actual Myntra company performance.

## Table of Contents

- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Project Objectives](#project-objectives)
- [Dataset Overview](#dataset-overview)
- [Methodology and Workflow](#methodology-and-workflow)
- [Technical Implementation](#technical-implementation)
- [Key Findings and Results](#key-findings-and-results)
- [Business Recommendations](#business-recommendations)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [How to Run the Project](#how-to-run-the-project)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Conclusion](#conclusion)

---

## Project Overview

Product returns represent one of the largest controllable margin drains in online fashion retail. Beyond refunded revenue, every return incurs reverse pickup, quality-check handling, inventory lockup, and customer friction.

**E-Commerce Returns Anomaly Intelligence** provides a structured, repeatable analytical workflow designed to answer the core questions faced by a Customer Experience (CX) and Returns team:

1. Which brands, categories, and SKUs contribute most to total returns?
2. Which entities are experiencing statistically unusual increases compared with their own historical baseline?
3. What return reasons drive those spikes (`Size/Fit`, `Quality/Defect`, `Image Mismatch`, `Wrong Product`, `Damaged in Transit`, `Changed Mind`, `Late Delivery`)?
4. How do return behaviors differ across new vs. repeat customers, return-frequency cohorts, payment methods (COD vs. prepaid), cities/pincodes, and seasonal sale events?
5. Which anomalies should be investigated first, and how should post-intervention outcomes be tracked?

*Scope note:* This is a **business intelligence, SQL, Excel, and statistical analytics** project. It does **not** implement machine learning models, predictive fraud classifiers, or web applications.

---

## Business Problem

Relying solely on platform-wide or annual brand return averages creates three operational blind spots:

- **Low-volume distortion:** A brand with `1` return out of `1` delivered order shows a `100%` return rate, crowding alert queues with statistical noise.
- **Portfolio dilution:** A severe quality or sizing issue inside a single category (for example, *Topwear*) can appear normal when rolled up across a brand's full product catalog.
- **Misattributed regional failures:** When dozens of brands experience elevated transit damage in the same city during the same window, investigating individual brands wastes time that belongs with logistics and carrier operations.

A reliable returns intelligence system must enforce strict denominator discipline (separating order-level returns, unit-level returns, return requests, and RTO), apply minimum-volume guardrails, and isolate the specific category, SKU, reason, or hub behind every alert.

---

## Project Objectives

1. **Build a clean, referentially intact relational database** separating real catalog dimensions from synthetic order/return facts, validated with automated SQL integrity checks.
2. **Quantify return performance consistently** across orders, units, and requests using documented KPI denominators (excluding `Cancelled` and `RTO` orders from post-delivery return rates).
3. **Detect unusual return-rate spikes** at three distinct monitoring grains: Brand × Month, Brand × Category × Month, and City/Hub × Month.
4. **Perform structured root-cause investigation** comparing each flagged window against the same entity's non-window baseline across reasons, SKUs, payment methods, cohorts, and hubs.
5. **Deliver stakeholder-ready reporting** centered on an interview-defensible SQL query suite, a 10-sheet formula-driven Excel workbook, and an operational action tracker.

---

## Dataset Overview

### Raw Public Catalog Sources (`data/raw/`) — Real Data

| File | Rows × Cols | Populated Rows | Key Raw Fields | Role in Project |
| :--- | :---: | :---: | :--- | :--- |
| `data/raw/myntra_products_gatech.csv` | `2,594 × 6` | `2,594` | `URL`, `Product_id`, `BrandName`, `price`, `name`, `description` | Primary product & brand catalog (14 URL category slugs, 0 nulls) |
| `data/raw/myntra_catalog_raw.csv` | `15,000 × 24` | `1,000` | `product_id`, `variant_sku`, `size`, `brand`, `product_type`, `variant_price`, `variant_compare_at_price`, `dominant_material`, `ideal_for` | Size/SKU/MRP enrichment (`14,000` empty trailing rows dropped during ETL) |
| `data/raw/myntra_fashion_catalog.json` | `308 × 10` | `308` | `name`, `sku`, `price`, `brand`, `description`, `gender` | Additional `Men`, `Unisex`, and `Kids` catalog diversity |

Cross-file overlap across all three sources is `0` product IDs, yielding `3,861` unique real product IDs (`3,902` unique variant SKUs) across `499` unique real brands. Full source URLs and provenance are documented in [docs/dataset_documentation.md](docs/dataset_documentation.md).

### Processed Star-Schema Tables (`data/processed/`)

| Table / CSV | Rows × Cols | Data Origin | Description |
| :--- | :---: | :--- | :--- |
| `dim_brand.csv` | `499 × 8` | Real (+ derived tier) | Unique normalized brands, SKU counts, price tier (`Premium`, `Mid-Market`, `Value`) |
| `dim_product.csv` | `3,902 × 18` | Real (+ derived taxonomy) | Cleaned SKU catalog mapped to 7 standardized macro categories |
| `dim_location.csv` | `140 × 6` | Real city/pincode formats | 28 Indian Tier 1/2/3 cities (5 pincodes each) and fulfillment hubs |
| `dim_date.csv` | `365 × 11` | Derived calendar | `2025-01-01` to `2025-12-31` with ISO weeks and Indian retail event flags |
| `dim_customer.csv` | `18,000 × 7` | Synthetic (`seed = 42`) | Age band, gender preference, home pincode, acquisition channel, neutral behavioral prior |
| `fact_orders.csv` | `62,937 × 17` | Synthetic (`seed = 42`) | `50,000` unique orders (`order_line_id` grain) linked to real catalog SKUs & INR prices |
| `fact_returns.csv` | `13,830 × 17` | Synthetic (`seed = 42`) | Return requests (`return_id` grain), `days_to_return`, status, reason, refund & reverse-logistics cost |
| `dq_audit_summary.csv` | `16 × 5` | Computed audit | Output of `sql/03_data_quality_checks.sql` (`16 / 16 PASS`) |

### Target / Analytical Flag Definitions
There is no supervised ML target variable. Core analytical outcome columns are:
- `order_status` (`Delivered`, `Cancelled`, `RTO`) — only `Delivered` rows enter return-rate denominators.
- `return_status` (`Completed`, `Pending`, `Rejected`) — completed unit returns drive primary return rates.
- `is_flagged_anomaly` (`0` / `1`) and `priority_level` (`Critical`, `High`, `Watch`, `Normal`) — generated by rule-based statistical monitoring.

### Preprocessing & Key Data Limitations
- Dropped `14,000` completely empty rows and ignored overflow column `Unnamed: 23` in `myntra_catalog_raw.csv`.
- Stripped HTML `<br>` tags from `myntra_products_gatech.csv` descriptions and extracted category slugs from URLs.
- Classified `myntra_fashion_catalog.json` items into 7 macro categories via keyword rules (`Bottomwear`, `Ethnic Wear`, `Topwear`, `Dresses & Jumpsuits`, `Accessories & Beauty`, `Footwear`, `Home & Lifestyle`).
- Capped rare records where selling price exceeded MRP so `mrp_inr >= selling_price_inr`.
- **Limitation:** Because orders, customers, payments, and return events are synthetic, findings validate methodology and analytical reasoning rather than real-world Myntra behavior. Five operational anomaly scenarios are documented in `data/processed/simulation_ground_truth.json` solely to evaluate detector recall — they are never read by the anomaly detector.

---

## Methodology and Workflow

1. **Raw Data Profiling (`python/01_assess_raw_catalogs.py`):** Audited row counts, missingness, duplicate keys, HTML markup, price-vs-MRP inconsistencies, and category distributions → [reports/stage2_raw_assessment.md](reports/stage2_raw_assessment.md).
2. **Schema Design, ETL & Validation (`sql/01_schema.sql`, `python/02_build_database.py`, `sql/02_analytical_views.sql`, `sql/03_data_quality_checks.sql`):** Cleaned the 3 catalogs, generated synthetic 2025 events, enforced SQLite primary/foreign/CHECK constraints (`PRAGMA foreign_keys = ON`), created 3 reusable views, ran 16 SQL DQ checks + 5 negative constraint tests → [reports/data_quality_report.md](reports/data_quality_report.md).
3. **SQL Business Analysis (`sql/04`–`08`, `python/03_run_sql_queries.py`):** Executed 22 documented queries covering executive KPIs, brand/category/SKU Pareto, WoW/MoM trends, rolling averages, customer cohorts, COD vs. prepaid, location hotspots, and case drill-downs → `data/processed/sql_outputs/Q01.csv`–`Q22.csv`.
4. **Statistical Anomaly Detection (`python/04_statistical_anomaly_detection.py`):** Evaluated Brand × Month (`240` series-months), Brand × Category × Month, and City/Hub × Month (`216` series-months) using leave-one-out baselines, IQR fences, Z-scores, and volume guardrails.
5. **Supporting Charts & Notebook (`python/05_eda_and_supporting_charts.py`, `python/analysis_walkthrough.ipynb`):** Generated 7 Matplotlib PNG charts in `reports/charts/`.
6. **Excel Business Reporting (`python/06_build_excel_workbook.py`):** Built a 10-sheet workbook (`excel/Myntra_Returns_Anomaly_Intelligence.xlsx`) with live formulas referencing all `62,937` cleaned transaction rows.
7. **Root-Cause Investigations & Action Tracking (`reports/`):** Produced 5 case studies separating observed data evidence from physical hypotheses, a recommendation matrix, and an action tracker with blank post-intervention columns.
8. **Verification (`python/07_verify_project.py`):** Audited SQLite row counts, 16/16 DQ checks, 22 SQL output CSVs, 7 charts, 10 Excel sheets, `189,573` formula strings (`0` static errors), required docs, and unfabricated action-tracker blanks.

---

## Technical Implementation

### 1. Relational Star Schema & SQL Layer (`sql/`)
- **Why star schema:** Separates slowly changing catalog/location attributes (`Dim_*`) from high-volume transaction grains (`Fact_Orders` at `order_line_id`, `Fact_Returns` at `return_id`), preventing double counting and simplifying BI joins.
- **Data-quality proof:** Negative SQLite constraint tests confirm the database actively blocks negative quantities, `delivery_date < order_date`, orphan `Fact_Returns.order_line_id`, invalid categories, and negative refunds. During initial ETL testing, `CHECK (delivery_date >= order_date)` caught and forced correction of a year-end date-clamping edge case on `2025-12-31`.
- **SQL techniques used across `Q01`–`Q22`:**
  - `LEFT JOIN` (preserves non-returned delivered orders in return-rate denominators).
  - CTEs (`WITH`) and `CASE WHEN` conditional aggregation (prevents join fan-out).
  - `HAVING` volume filters (avoids ranking low-volume noise).
  - `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()` (brand rankings, first-order cohorts, top-5 SKUs per window).
  - `LAG()` / `LEAD()` (WoW & MoM changes in percentage points and relative %).
  - Cumulative `SUM() OVER` (category Pareto share) and `ROWS BETWEEN` rolling 7-day / 4-week averages.
  - SQL-native Z-score (`SQRT(MAX(0, AVG(x*x) - AVG(x)*AVG(x)))`) in `Q13` because SQLite has no built-in `STDDEV()`.

### 2. Statistical Anomaly Detection (`python/04_statistical_anomaly_detection.py`)
- **Leave-one-out brand baseline:** Computes mean, median, sample standard deviation, P90, and Tukey IQR upper fence (`Q3 + 1.5 * IQR`) using *all other months* so a large spike does not inflate its own baseline.
- **Minimum volume guardrails:** Requires `>= 35` delivered units/month (`>= 25` for Brand × Category) and `>= 6` active months, filtering out noisy micro-samples (documented in `data/processed/sql_outputs/anomaly_small_volume_demo.csv`).
- **Dual absolute + statistical flagging rules:**
  - `Critical`: `diff >= +10 pp` AND (`Z >= 2.5` OR above IQR fence) AND `delivered_units >= 50`
  - `High`: `diff >= +6 pp` AND (`Z >= 2.0` OR above IQR fence) AND `delivered_units >= 40`
  - `Watch`: `diff >= +4 pp` AND `Z >= 1.5`
- **Multi-grain design:** Adding Brand × Category monitoring catches category-specific spikes diluted at brand rollup (`SASSAFRAS | Topwear`), while City/Hub monitoring catches multi-brand logistics issues (`Jaipur` and `Lucknow`).
- **Excess impact calculation:** `MAX(0, returned_units - delivered_units * baseline_mean) * avg_unit_value` estimates excess refund exposure per flagged month (alongside excess reverse-logistics cost).

### 3. Formula-Driven Excel Workbook (`excel/Myntra_Returns_Anomaly_Intelligence.xlsx`)
Built via `openpyxl` (`10.27 MB`, `189,573` live formulas checked, `0` static errors):

| Sheet | Contents & Excel Features |
| :--- | :--- |
| `Executive Summary` | Live KPI cards (`SUMIFS`, `COUNTIFS`, `IFERROR`), `INDEX/MATCH`, `VLOOKUP`, and `XLOOKUP` spotlight lookups, key findings, 2 embedded bar charts |
| `Raw Data` | All `62,937` order-line rows formatted as Excel Table `tbl_OrdersReturns` with date, text, `IF/AND`, and net-revenue helper columns |
| `Brand Performance` | Top `26` volume-qualified brands (`>= 200` delivered units), baseline variance, volume-gated `RANK`, conditional formatting |
| `Category Analysis` | Unit share vs. return share, Contribution Index, refund/logistics impact, bar chart |
| `Return Reason Analysis` | Reason share vs. rate contribution + interactive brand dropdown (`Data Validation` + `SUMIFS`/`AVERAGEIFS`) |
| `Customer Cohort Analysis` | New vs. Repeat live formulas + neutral Zero/Low/Moderate/High-Return cohorts (`Q15`) |
| `Payment Analysis` | COD vs. Prepaid summary + sub-method RTO/return comparison + bar chart |
| `Anomaly Monitoring` | Editable blue threshold cells dynamically re-flagging `Critical`/`High`/`Watch`/`Normal` via `IF`/`AND`/`OR` |
| `Root-Cause Analysis` | 5-case matrix distinguishing observed evidence from root-cause hypotheses |
| `Brand Action Tracker` | Priority & Status dropdowns; `after_intervention_rate_pct` left blank so delta displays `"Pending"` |

Guides: [excel/excel_formula_guide.md](excel/excel_formula_guide.md) and [excel/power_query_steps.md](excel/power_query_steps.md).

---

## Key Findings and Results

*Note: All numerical figures below are verified from `data/processed/sql_outputs/` and represent results on the hybrid real-catalog + synthetic-2025-event dataset. No predictive ML accuracy/AUC metrics apply because no ML model is trained.*

### Executive Platform Scorecard (`Q01` & `Q02`)

| Metric | Value | Definition / Context |
| :--- | ---: | :--- |
| Total Orders Placed | `50,000` | `46,827` Delivered, `1,700` Cancelled, `1,473` RTO (`2.95%`) |
| Delivered Units | `64,154` | Excludes Cancelled & RTO orders |
| Order-Level Return Rate | **`25.46%`** | `11,921 / 46,827` delivered orders with a completed return |
| Unit-Level Return Rate | **`20.06%`** | `12,870 / 64,154` delivered units completed as returns |
| Line Return-Request Rate | `23.48%` | Includes Pending (`5.00%`) and Rejected (`4.33%`) requests |
| Gross Delivered GMV | `₹11.05 Cr` | `₹11,04,85,645.35` |
| Refund Exposure (`Q01`) | `₹2.34 Cr` | `21.21%` of gross GMV (`₹2.22 Cr` Completed + `₹12.44 L` Pending; Rejected = `₹0`) |
| Reverse-Logistics Cost | `₹23.34 L` | `₹21.15 L` Completed + `₹1.16 L` Pending + `₹1.03 L` Rejected |

*Why Order Return Rate (`25.46%`) is higher than Unit Return Rate (`20.06%`):* Returning 1 item out of a 3-item order counts the entire order as returned (`100%`) while only `33%` of units are returned.

### Category Pareto (`Q06`) & Top Return Reasons (`Q03`)

| Category | Delivered Units | Returned Units | Return Rate | Share of Returns | Contribution Index | Cumulative Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Bottomwear` | `22,274` | `4,679` | `21.01%` | `36.36%` | `1.05` | `36.36%` |
| `Ethnic Wear` | `20,542` | `4,410` | `21.47%` | `34.27%` | `1.07` | `70.62%` |
| `Topwear` | `10,304` | `1,875` | `18.20%` | `14.57%` | `0.91` | `85.19%` |
| `Dresses & Jumpsuits` | `5,800` | `1,271` | `21.91%` | `9.88%` | `1.09` | `95.07%` |
| `Accessories & Beauty` | `3,325` | `310` | `9.32%` | `2.41%` | `0.46` | `97.47%` |
| `Footwear` | `1,336` | `263` | `19.69%` | `2.04%` | `0.98` | `99.52%` |
| `Home & Lifestyle` | `573` | `62` | `10.82%` | `0.48%` | `0.54` | `100.00%` |

- `Bottomwear` + `Ethnic Wear` generate **`70.62%`** of all completed returned units (`Top 3 = 85.19%`).
- **`Size/Fit`** is the #1 return reason (`5,436` requests, **`39.28%`** of returns, `8.69%` of delivered units, **`₹92.10 L`** refund exposure), followed by `Changed Mind` (`15.01%`), `Quality/Defect` (`14.36%`), `Image Mismatch` (`12.31%`), `Late Delivery` (`7.10%`), `Wrong Product` (`6.50%`), and `Damaged in Transit` (`5.45%`). Average initiation time is consistent (`4.26–4.69` days post-delivery).

### Payment Methods (`Q17`), Customer Cohorts (`Q14`, `Q15`) & Trends (`Q04`, `Q11`, `Q12`)

- **COD vs. Prepaid:** `COD` (`17,935` orders) records **`5.53%` RTO** vs. `1.30%–1.72%` for Prepaid methods (`Wallet/NetBanking`, `UPI`, `Credit Card`, `Debit Card`), and **`22.78%` unit return rate** vs. `18.43%–18.82%` Prepaid (`+4.0` to `+4.4 pp`) at comparable delivered AOV (`₹2,341.70–₹2,372.59`).
- **New vs. Repeat:** `New` first-time orders return at **`20.82%`** vs. **`19.71%`** for `Repeat` orders (`+1.11 pp`).
- **Return-Frequency Cohorts (`>= 3` delivered orders, neutral labels):** `Zero-Return (0%)` = `29.15%`, `Low-Return (1–25%)` = `39.14%` (highest loyalty: `5.19` avg orders, `₹2,495.62` avg AOV), `Moderate-Return (26–50%)` = `27.02%`, and `High-Return (>50%)` = **`4.70%`** (`355` customers, `37.95%` COD share, `41.18%` `Size/Fit` share of returns). High-return customers are **never** labeled fraudulent on return rate alone.
- **Temporal range:** Monthly return rates ranged from `19.05%` (`2025-04`) to `21.81%` (`2025-06`); weekly rates ranged from `18.25%` (ISO Week `31`) to `23.53%` (ISO Week `22`). `EOSS Summer` posted the highest event return rate (`22.59%`), while peak-volume `Festive/Diwali Sale` (`10,166` delivered units) operated at `19.15%`.

### Top Brands & Anomaly Detection Results (`Q05`, `Q08`, `Q19`, `Q20`, `Q21`)

- Among `26` volume-qualified brands (`>= 200` delivered units), annual return rates sit between `18.6%` and `22.5%` — led by `STREET 9` (`22.53%`), `Shree` (`22.22%`), `Sangria` (`21.83%`), `Libas` (`21.39%`), and `Anouk` (`21.09%`, #1 by return volume with `2,071` units / `₹34.74 L` refunds).
- Top annual high-return SKUs (`>= 40` delivered units, `Q08`): `17417186_STD` (`Anouk`, `37.50%`), `16607340_STD` (`Tokyo Talkies`, `36.84%`), and `16190778_STD` (`Anouk`, `36.84%`), each led by `Size/Fit`.
- Top annual high-return pincodes (`>= 250` delivered units, `Q19`): `302004` (`Jaipur`, `25.21%`, `4.03%` transit damage), `226001` (`Lucknow`, `24.13%`, `2.51%` damage), and `302038` (`Jaipur`, `23.52%`, `3.44%` damage).

**Detection Summary:**
- **Brand × Month:** `10` flagged out of `240` evaluated (`3` Critical, `7` High).
- **Brand × Category × Month:** `13` flagged (`6` Critical, `7` High).
- **City / Hub × Month:** `5` flagged out of `216` evaluated (`Jaipur` 2025-05/06, `Lucknow` 2025-05, plus `Surat` 2025-01 and `Nagpur` 2025-07 requiring manual triage).
- **Validation recall against documented scenarios:** `5 / 5 (100%)` detected without hardcoding brands or dates inside the detector.

| Case | Entity | Window | Baseline → Window Rate | Dominant Reason Shift | Est. Excess Exposure (Flagged Month) | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| Case 1 | `Tokyo Talkies \| Bottomwear` | W32–W40 | `21.07%` → `39.81%` (`+18.74 pp`) | `Size/Fit`: `9.82%` → `27.45%` | `₹1.86 L` refunds + `₹19.8k` rev. logistics (Aug–Sep) | Critical |
| Case 2 | `SASSAFRAS \| Topwear` | W41–W46 | `17.00%` → `31.98%` (`+14.98 pp`) | `Quality/Defect`: `2.98%` → `19.84%` | `₹35.0k` refunds + `₹5.6k` rev. logistics (Oct) | Critical |
| Case 3 | `Anouk \| Ethnic Wear` | W22–W28 | `19.77%` → `37.95%` (`+18.18 pp`) | `Image Mismatch`: `2.44%` → `22.03%` | `₹2.65 L` refunds + `₹28.6k` rev. logistics (Jun–Jul) | Critical |
| Case 4 | `Roadster \| Bottomwear` | W47–W51 | `19.17%` → `39.19%` (`+20.02 pp`) | `Wrong Product`: `1.48%` → `24.15%` | `₹1.28 L` refunds + `₹10.8k` rev. logistics (Dec) | Critical |
| Case 5 | `Jaipur & Lucknow Hubs` | W18–W25 | JAI `19.39%` → `38.00%`; LKO `19.73%` → `30.58%` | `Damaged in Transit` (`54` brands each) | Regional 3PL hub audit required | High |

### Visualizations

![Weekly Order Volume and Return Rate Trend](reports/charts/01_weekly_return_trend.png)

| Category Pareto Contribution | Return Reason Mix |
| :---: | :---: |
| ![Category Pareto](reports/charts/02_category_pareto.png) | ![Return Reasons](reports/charts/03_return_reasons.png) |

![Statistical Brand Control Charts](reports/charts/04_brand_anomaly_control_charts.png)

*In the brand-wide control chart above, `SASSAFRAS` (top right) remains close to its baseline — illustrating visually why Brand × Category monitoring (`33.70%`, `Z = 4.76` in October) is required to prevent portfolio dilution.*

![Root-Cause Isolation](reports/charts/06_root_cause_isolation.png)

| Payment & Customer Cohorts | Regional Hub Transit Damage |
| :---: | :---: |
| ![Payment and Customer Cohorts](reports/charts/05_payment_and_customer_cohorts.png) | ![Location Transit Damage](reports/charts/07_location_transit_damage.png) |

---

## Business Recommendations

No post-intervention savings or return-rate reductions are claimed; `after_intervention_rate_pct` remains blank across all 6 rows of [reports/brand_action_tracker.csv](reports/brand_action_tracker.csv).

### Recommendations Directly Derived from Project Findings
1. **Audit sizing charts & fit labels (`Tokyo Talkies | Bottomwear`, P0 — Catalog Quality & Sizing):** Physically re-measure high-return Bottomwear SKUs (`16607290_STD`, `16337736_STD`, `16607340_STD`, `17442836_STD`), update PDP charts, and test a *"Runs Small"* fit cue while monitoring conversion rate as a guardrail.
2. **Quarantine suspect vendor batch (`SASSAFRAS | Topwear`, P0 — Sourcing & Vendor QC):** Pull inbound AQL inspection logs for October PO lots, isolate remaining suspect stock, and initiate vendor CAPA before restock.
3. **Refresh catalog photography (`Anouk | Ethnic Wear`, P0 — Catalog Studio):** Re-shoot flagged ethnic SKUs under neutral calibrated lighting and add unedited close-up fabric swatches.
4. **Verify FC pick-pack accuracy (`Roadster | Bottomwear`, P0 — Fulfillment Ops):** Audit bin slots for similarly titled denim SKUs (`11930870_STD`, `15441200_STD`, `11688404_STD`) and enforce scan-to-pack barcode checks.
5. **Audit North Tier-2 hubs (`JAI-Hub` & `LKO-Hub`, P1 — Logistics & Last-Mile):** Review 3PL carrier damage claims and upgrade mailer durability on affected routes.
6. **Test COD-to-prepaid nudges (P2 — Payments & CX Growth):** Run a controlled A/B test on UPI/prepaid incentives and order confirmation flows in high-return categories (`Bottomwear`, `Ethnic Wear`, `Dresses`), tracking checkout conversion alongside RTO and net margin.

### General Operational Suggestions (Beyond Current Dataset Scope)
- Incorporate automated alerts into a weekly CX digest targeting shorter detection lag (vs. monthly review).
- Collect structured garment-measurement and customer-review text feedback so sizing and quality flags can be corroborated automatically before vendor escalation.

---

## Technology Stack

- **Query & Database:** SQL (SQLite dialect), SQLite 3 (`PRAGMA foreign_keys = ON`)
- **Reporting & Business Modeling:** Microsoft Excel (`.xlsx`, native formulas, Excel Tables, Data Validation, Conditional Formatting, charts; generated via `openpyxl`)
- **Programming Language:** Python 3.9+
- **Data Analysis & Visualization Libraries:** `pandas`, `numpy`, `matplotlib`
- **Python Standard Library:** `sqlite3`, `json`, `re`, `datetime`, `pathlib`
- **Documentation & Notebook:** Markdown, Jupyter Notebook (`python/analysis_walkthrough.ipynb`), Git

---

## Project Structure

```text
E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE/
├── data/
│   ├── raw/                        # 3 real downloaded Myntra catalog files
│   └── processed/                  # SQLite DB (myntra_returns.db), clean CSVs, simulation_ground_truth.json
│       └── sql_outputs/            # Q01.csv-Q22.csv and 6 anomaly detection CSVs
├── sql/
│   ├── 01_schema.sql               # 7-table star schema + DQ_Audit_Log + constraints
│   ├── 02_analytical_views.sql     # Reusable views (vw_order_returns_flat, vw_brand_weekly, vw_category_monthly)
│   ├── 03_data_quality_checks.sql  # 16 automated integrity checks
│   ├── 04_core_business_kpis.sql   # Q01-Q04: Scorecard, return status, reasons, retail events
│   ├── 05_brand_category_sku_analysis.sql  # Q05-Q09: Brand, Pareto, sub-category, SKU, reason matrix
│   ├── 06_trends_and_anomalies.sql # Q10-Q13: Daily/weekly/monthly, LAG/LEAD, rolling avg, SQL Z-score
│   ├── 07_customer_payment_location.sql    # Q14-Q19: Cohorts, ROW_NUMBER, COD/prepaid, cities/pincodes
│   └── 08_root_cause_investigations.sql    # Q20-Q22: Window vs. baseline & SKU concentration
├── excel/
│   ├── Myntra_Returns_Anomaly_Intelligence.xlsx  # 10-sheet formula-driven workbook
│   ├── excel_formula_guide.md      # Syntax and business examples for Excel formulas used
│   └── power_query_steps.md        # Power Query M-code and PivotTable setup guide
├── python/
│   ├── 01_assess_raw_catalogs.py   # Raw file profiling -> reports/stage2_raw_assessment.md
│   ├── 02_build_database.py        # ETL, simulation, SQLite load, DQ & negative constraint tests
│   ├── 03_run_sql_queries.py       # Runs Q01-Q22 and exports CSVs
│   ├── 04_statistical_anomaly_detection.py # Multi-grain statistical monitoring
│   ├── 05_eda_and_supporting_charts.py     # Generates 7 PNG charts in reports/charts/
│   ├── 06_build_excel_workbook.py  # Generates 10-sheet Excel workbook
│   ├── 07_verify_project.py        # Integrity and deliverable verification script
│   └── analysis_walkthrough.ipynb  # Walkthrough notebook (unexecuted template)
├── reports/
│   ├── charts/                     # 7 supporting Matplotlib PNG figures
│   ├── stage2_raw_assessment.md
│   ├── data_quality_report.md
│   ├── business_analysis_report.md
│   ├── root_cause_investigations.md
│   ├── business_recommendations.md
│   └── brand_action_tracker.csv
├── docs/
│   ├── dataset_documentation.md
│   ├── data_dictionary.md
│   ├── kpi_definitions.md
│   ├── methodology_and_assumptions.md
│   └── interview_prep_guide.md
├── LICENSE
├── requirements.txt
└── README.md
```

---

## How to Run the Project

### Prerequisites
- Python 3.9+
- Git
- Microsoft Excel (optional, to open/recalculate the `.xlsx` workbook and add PivotTables)

### Setup & Execution

```bash
git clone https://github.com/gitanshgarg25/E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE.git
cd E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run pipeline end-to-end
python python/01_assess_raw_catalogs.py
python python/02_build_database.py
python python/03_run_sql_queries.py
python python/04_statistical_anomaly_detection.py
python python/05_eda_and_supporting_charts.py
python python/06_build_excel_workbook.py
python python/07_verify_project.py
```

*Note:* The three raw catalog files are already committed in `data/raw/`, and generated outputs (`myntra_returns.db`, `sql_outputs/`, charts, and the Excel workbook) are also present for immediate inspection without re-running the pipeline.

### Accessing Outputs
- **SQLite database:** `data/processed/myntra_returns.db` (query directly with `sqlite3` or DB Browser for SQLite).
- **Excel workbook:** Open `excel/Myntra_Returns_Anomaly_Intelligence.xlsx` in Excel Desktop and press Save once to populate cached formula previews.
- **Reports & charts:** Browse `reports/` and `docs/`.

---

## Limitations and Future Improvements

- **Synthetic transactional events:** Return trends, cohorts, and INR excess estimates are simulated (`seed = 42`) and cannot be generalized as real Myntra KPIs.
- **Late-year left-censoring:** Because customer order history starts on `2025-01-01`, the share of `"New"` customer orders declines mechanically in late-year months (`Q20`). Cohort comparisons should control for calendar month.
- **Small-sample SKU counts:** Individual SKU window counts (`n = 8–16` in `Q22`) guide where to inspect first rather than establishing statistically definitive SKU-level rates.
- **Excel cache & Power Query limitation:** `openpyxl` cannot execute Power Query connections or build refreshed PivotTable caches. See [excel/power_query_steps.md](excel/power_query_steps.md) for manual Excel Desktop steps.
- **Notebook status:** `python/analysis_walkthrough.ipynb` is saved as an unexecuted walkthrough template (no pre-rendered cell outputs).
- **Realistic future improvements:** Add a multi-year historical baseline for YoY seasonal decomposition, add formal two-proportion hypothesis tests (`z-test` / Fisher exact) on low-count SKUs, parse customer return comments if text data becomes available, and track actual post-intervention metrics once live pilot data exists.

---

## Conclusion

This project demonstrates how structured relational modeling, denominator-disciplined SQL, interpretable statistics, and formula-driven Excel reporting turn noisy e-commerce return logs into clear, prioritized operational investigations. By isolating failure modes across sizing, product quality, catalog imagery, fulfillment accuracy, and regional logistics — while keeping real catalog facts strictly separate from synthetic events — it reflects the practical decision-support workflow of a Business Analyst in an e-commerce Customer Experience team.
