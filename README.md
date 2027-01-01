# E-Commerce Returns Anomaly Intelligence

An end-to-end **SQL, Excel, Business Analysis, and Python** project for detecting and investigating abnormal product return-rate spikes in fashion e-commerce. It pairs **3 real public Myntra product catalogs** (`3,902` SKUs, `499` brands) with a reproducible, explicitly labeled **synthetic 2025 transaction layer** (`50,000` orders, `62,937` line items, `13,830` return requests) in a validated SQLite star schema.

> **Data Transparency:** Product IDs, SKUs, brands, categories, descriptions, sizes, materials, and INR prices come from real public Myntra catalogs on HuggingFace ([docs/dataset_documentation.md](docs/dataset_documentation.md)). Orders, customers, Indian pincodes, payments, and return events are **synthetic** (`seed = 42`, tagged in `data_origin`). Simulated metrics demonstrate analytical methodology only — not real Myntra company performance.

## Business Problem

Relying on annual or platform-wide return averages creates three blind spots for CX and Returns teams:

- **Low-volume noise:** A brand with `1` return out of `1` delivered order shows a `100%` return rate and crowds alert queues.
- **Portfolio dilution:** A category-specific spike (e.g., *Topwear*) can look normal when rolled up across an entire brand.
- **Misattributed regional failures:** Multi-brand transit damage in one city belongs with logistics/carrier ops, not individual brand reviews.

This project enforces strict denominator discipline (excluding `Cancelled` and `RTO` orders from post-delivery return rates), minimum-volume guardrails, and multi-grain anomaly detection (`Brand × Month`, `Brand × Category × Month`, `City/Hub × Month`).

## Key Findings (Hybrid Dataset, FY 2025)

### Platform Scorecard (`Q01`–`Q03`, `Q06`, `Q14`–`Q17`)

| Metric | Value | Context |
| :--- | ---: | :--- |
| Total Orders | `50,000` | `46,827` Delivered, `1,700` Cancelled, `1,473` RTO (`2.95%`) |
| Order-Level Return Rate | **`25.46%`** | `11,921 / 46,827` delivered orders with completed return |
| Unit-Level Return Rate | **`20.06%`** | `12,870 / 64,154` delivered units completed as returns |
| Gross Delivered GMV | `₹11.05 Cr` | `₹11,04,85,645.35` |
| Refund Exposure | `₹2.34 Cr` | `21.21%` of GMV (`₹2.22 Cr` Completed + `₹12.44 L` Pending) |
| Reverse-Logistics Cost | `₹23.34 L` | Completed + Pending + Rejected pickups |
| Top 2 Categories (Pareto) | **`70.62%`** | `Bottomwear` (`36.36%`) + `Ethnic Wear` (`34.27%`) |
| Top Return Reason | **`Size/Fit` (`39.28%`)** | `5,436` requests, `₹92.10 L` refund exposure |

*Note: Order return rate (`25.46%`) exceeds unit return rate (`20.06%`) because returning 1 item from a multi-item order marks the whole order returned.*

### Segment Highlights

- **Categories (`Q06`):** `Bottomwear` (`21.01%`), `Ethnic Wear` (`21.47%`), and `Topwear` (`18.20%`) account for **`85.19%`** of all returned units; `Accessories & Beauty` is lowest (`9.32%`).
- **Reasons (`Q03`):** `Size/Fit` (`39.28%`), `Changed Mind` (`15.01%`), `Quality/Defect` (`14.36%`), `Image Mismatch` (`12.31%`), `Late Delivery` (`7.10%`), `Wrong Product` (`6.50%`), `Damaged in Transit` (`5.45%`).
- **Payments (`Q17`):** `COD` shows **`5.53%` RTO** (vs. `1.30%–1.72%` prepaid) and **`22.78%` unit return rate** (vs. `18.43%–18.82%` prepaid) at comparable AOV (`₹2,341.70–₹2,372.59`).
- **Customer Cohorts (`Q14`, `Q15`):** `New` orders return at `20.82%` vs. `19.71%` `Repeat`. Among customers with `>= 3` delivered orders, `4.70%` (`355`) fall into `High-Return (>50%)` (neutral label — never treated as fraud on return rate alone).
- **Seasonality (`Q04`, `Q11`, `Q12`):** Monthly rates span `19.05%` (Apr) to `21.81%` (Jun); `EOSS Summer` is highest (`22.59%`), while peak-volume `Festive/Diwali Sale` runs at `19.15%`.

### Anomaly Detection & Root-Cause Cases (`Q20`–`Q22`)

Evaluated with leave-one-out baselines, Tukey IQR upper fences, Z-scores, and volume guardrails (`>= 35` units/month for Brand, `>= 25` for Brand × Category, `>= 6` active months):

- **Brand × Month:** `10 / 240` flagged (`3` Critical, `7` High)
- **Brand × Category × Month:** `13` flagged (`6` Critical, `7` High)
- **City/Hub × Month:** `5 / 216` flagged (`Jaipur` 2025-05/06, `Lucknow` 2025-05, plus `Surat` and `Nagpur` for triage)
- **Recall against documented scenarios:** `5 / 5 (100%)` detected without hardcoding brands or dates.

| Case | Entity | Window | Baseline → Window | Dominant Reason Shift | Est. Excess Exposure (Flagged Month) | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| 1 | `Tokyo Talkies \| Bottomwear` | W32–W40 | `21.07%` → `39.81%` | `Size/Fit`: `9.82%` → `27.45%` | `₹1.86 L` refunds + `₹19.8k` logistics | Critical |
| 2 | `SASSAFRAS \| Topwear` | W41–W46 | `17.00%` → `31.98%` | `Quality/Defect`: `2.98%` → `19.84%` | `₹35.0k` refunds + `₹5.6k` logistics | Critical |
| 3 | `Anouk \| Ethnic Wear` | W22–W28 | `19.77%` → `37.95%` | `Image Mismatch`: `2.44%` → `22.03%` | `₹2.65 L` refunds + `₹28.6k` logistics | Critical |
| 4 | `Roadster \| Bottomwear` | W47–W51 | `19.17%` → `39.19%` | `Wrong Product`: `1.48%` → `24.15%` | `₹1.28 L` refunds + `₹10.8k` logistics | Critical |
| 5 | `Jaipur & Lucknow Hubs` | W18–W25 | JAI `19.39%` → `38.00%`; LKO `19.73%` → `30.58%` | `Damaged in Transit` (`54` brands each) | Regional 3PL hub audit | High |

Full write-ups: [reports/business_analysis_report.md](reports/business_analysis_report.md) and [reports/root_cause_investigations.md](reports/root_cause_investigations.md).

## Visualizations

![Weekly Order Volume and Return Rate Trend](reports/charts/01_weekly_return_trend.png)

| Category Pareto Contribution | Return Reason Mix |
| :---: | :---: |
| ![Category Pareto](reports/charts/02_category_pareto.png) | ![Return Reasons](reports/charts/03_return_reasons.png) |

![Statistical Brand Control Charts](reports/charts/04_brand_anomaly_control_charts.png)

*`SASSAFRAS` (top right) stays close to its brand-wide baseline — demonstrating why Brand × Category monitoring (`33.70%`, `Z = 4.76` in October) is needed to avoid portfolio dilution.*

![Root-Cause Isolation](reports/charts/06_root_cause_isolation.png)

| Payment & Customer Cohorts | Regional Hub Transit Damage |
| :---: | :---: |
| ![Payment and Customer Cohorts](reports/charts/05_payment_and_customer_cohorts.png) | ![Location Transit Damage](reports/charts/07_location_transit_damage.png) |

## Technical Architecture

- **Data Layer (`sql/01_schema.sql`, `python/02_build_database.py`):** 7-table SQLite star schema (`Dim_Brand`, `Dim_Product`, `Dim_Location`, `Dim_Date`, `Dim_Customer`, `Fact_Orders`, `Fact_Returns`) with `PRAGMA foreign_keys = ON`, `CHECK` constraints, `16 / 16` automated DQ checks ([reports/data_quality_report.md](reports/data_quality_report.md)), and `5` negative constraint tests.
- **SQL Suite (`sql/04`–`08`):** `22` documented queries using CTEs, `LEFT JOIN`, `CASE WHEN`, `HAVING`, `RANK()`/`DENSE_RANK()`/`ROW_NUMBER()`, `LAG()`/`LEAD()`, Pareto cumulative `SUM() OVER`, rolling averages, and SQL-native Z-scores.
- **Excel Workbook (`excel/Myntra_Returns_Anomaly_Intelligence.xlsx`):** `10` sheets (`10.27 MB`, `189,573` live formulas, `0` static errors) with KPI cards (`SUMIFS`, `COUNTIFS`, `XLOOKUP`, `INDEX/MATCH`), interactive brand dropdown, editable anomaly thresholds, and conditional formatting. Guides: [excel/excel_formula_guide.md](excel/excel_formula_guide.md) | [excel/power_query_steps.md](excel/power_query_steps.md).
- **Anomaly Detection & Charts (`python/04`–`05`):** Multi-grain statistical flagging with `pandas`, `numpy`, and `matplotlib` (no ML models).
- **Verification (`python/07_verify_project.py`):** Validates DB row counts, `16/16` DQ checks, `22` SQL CSVs, `7` charts, `10` Excel sheets, formula integrity, and blank post-intervention tracker cells.

## Recommendations Summary

1. **Sizing charts (`Tokyo Talkies | Bottomwear`, P0):** Re-measure flagged SKUs, update PDP charts, and test a *"Runs Small"* cue.
2. **Vendor QC (`SASSAFRAS | Topwear`, P0):** Quarantine suspect October PO lots and initiate vendor CAPA.
3. **Catalog photography (`Anouk | Ethnic Wear`, P0):** Re-shoot flagged SKUs under neutral lighting with fabric close-ups.
4. **Pick-pack audit (`Roadster | Bottomwear`, P0):** Audit bin slots for similarly named denim SKUs and enforce barcode scan-to-pack.
5. **Regional hubs (`Jaipur` & `Lucknow`, P1):** Audit 3PL handling SLAs and upgrade mailer packaging.
6. **COD nudges (P2):** A/B test prepaid/UPI incentives in high-return categories, tracking conversion alongside RTO.

Post-intervention metrics remain intentionally blank in [reports/brand_action_tracker.csv](reports/brand_action_tracker.csv). Details: [reports/business_recommendations.md](reports/business_recommendations.md).

## Repository Structure

```text
E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE/
├── data/
│   ├── raw/          # 3 public Myntra catalog files
│   └── processed/    # myntra_returns.db, star-schema CSVs, sql_outputs/ (Q01-Q22 + anomalies)
├── sql/              # 01_schema.sql to 08_root_cause_investigations.sql
├── excel/            # 10-sheet .xlsx workbook + formula & Power Query guides
├── python/           # Modular pipeline (01-07) + analysis_walkthrough.ipynb
├── reports/          # Analysis reports, action tracker, and 7 PNG charts in charts/
├── docs/             # Dataset lineage, data dictionary, KPI definitions, methodology, interview prep
├── requirements.txt
└── LICENSE
```

## How to Run

```bash
git clone https://github.com/gitanshgarg25/E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE.git
cd E-COMMERCE-RETURNS-ANOMALY-INTELLIGENCE

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python python/01_assess_raw_catalogs.py
python python/02_build_database.py
python python/03_run_sql_queries.py
python python/04_statistical_anomaly_detection.py
python python/05_eda_and_supporting_charts.py
python python/06_build_excel_workbook.py
python python/07_verify_project.py
```

All generated outputs (`myntra_returns.db`, `sql_outputs/`, charts, and `.xlsx` workbook) are already included for direct inspection.

## Limitations

- **Synthetic event layer:** Order, customer, payment, and return figures are simulated (`seed = 42`) and cannot be generalized as real Myntra KPIs.
- **Left-censoring in 2025:** History begins `2025-01-01`, so the `"New"` customer share drops mechanically late in the year.
- **Small SKU counts:** Flagged window SKU counts (`n = 8–16` in `Q22`) guide inspection priority rather than definitive statistical rates.
- **Workbook / notebook notes:** Open `excel/Myntra_Returns_Anomaly_Intelligence.xlsx` in Excel Desktop once and save to cache formula previews; `python/analysis_walkthrough.ipynb` is saved without pre-executed outputs.

## License

MIT License — see [LICENSE](LICENSE).
