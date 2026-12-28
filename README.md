# E-Commerce Returns & Anomaly Intelligence
### Myntra Customer Experience — Business Analyst Portfolio Project

A complete, end-to-end **SQL → Advanced Excel → Business & Root-Cause Analysis → Python** analytical project investigating product return spikes across **499 real Myntra brands and 3,902 real SKUs**.

> **Analytical Transparency Notice**
> - **REAL DATA:** Product IDs, SKUs, brand names, categories, descriptions, sizes, materials, and INR prices are sourced from 3 real public Myntra catalog datasets on HuggingFace (see [docs/dataset_documentation.md](docs/dataset_documentation.md)).
> - **SYNTHETIC DATA (`seed=42`):** Because real customer-level Myntra transactions and return logs are confidential, orders (`50,000` orders / `62,937` lines), customers (`18,000`), Indian pincodes (`140` across 28 cities), payment methods, and return events (`13,830` requests) are reproducibly simulated and explicitly tagged in `data_origin`.
> - **Never present simulated return findings as actual Myntra operational results.**

---

## Project Priorities & Deliverables

| Priority | Capability | Primary Deliverable |
| :---: | :--- | :--- |
| **1** | **SQL Analysis & Star Schema** | `sql/01_schema.sql` – `sql/08_root_cause_investigations.sql` (22 interview-grade queries, 3 views, 16 DQ checks) |
| **2** | **Advanced Excel Reporting** | [excel/Myntra_Returns_Anomaly_Intelligence.xlsx](excel/Myntra_Returns_Anomaly_Intelligence.xlsx) (**10 sheets**, 62,937 clean rows, live `SUMIFS`/`COUNTIFS`/`AVERAGEIFS`/`XLOOKUP`/`VLOOKUP`/`INDEX+MATCH`/`RANK`/`IF`/`AND`/`OR`, conditional formatting, dropdowns, charts) |
| **3** | **Business & Root-Cause Analysis** | [reports/business_analysis_report.md](reports/business_analysis_report.md), [reports/root_cause_investigations.md](reports/root_cause_investigations.md) (**5 full case studies**), [reports/business_recommendations.md](reports/business_recommendations.md), [reports/brand_action_tracker.csv](reports/brand_action_tracker.csv) |
| **4** | **Python Cleaning & Supporting Stats** | Modular scripts in `python/` (`01`–`07`) + [python/analysis_walkthrough.ipynb](python/analysis_walkthrough.ipynb) (Pandas, NumPy, Matplotlib — zero ML bloat) |

---

## Headline Findings (From SQL `Q01`–`Q22` on Hybrid Dataset)

| KPI | Result | Denominator / Note |
| :--- | ---: | :--- |
| Total Orders Placed | **50,000** | 46,827 Delivered, 1,700 Cancelled, 1,473 RTO (**2.95%**) |
| **Order-Level Return Rate** | **25.46%** | `11,921 / 46,827` delivered orders |
| **Unit-Level Return Rate** | **20.06%** | `12,870 / 64,154` delivered units |
| Gross Delivered GMV / Refunds | **₹11.05 Cr / ₹2.34 Cr** | Refunds = **21.21%** of gross delivered GMV |
| Reverse Logistics Cost | **₹23.34 L** | Pickup + QC handling cost |
| Top 2 Categories (Pareto) | **70.62%** of returns | `Bottomwear` (36.36%) + `Ethnic Wear` (34.27%) |
| #1 Return Reason | **Size/Fit (39.28%)** | 8.69% of delivered units; **₹92.10 L** refunds |
| COD vs. Prepaid Gap | **+4.15 pp** returns, **+4.0 pp** RTO | COD: 22.78% return, 5.53% RTO vs Prepaid ~18.6%, ~1.5% RTO |

### Supporting Visuals

![Weekly Trend](reports/charts/01_weekly_return_trend.png)

| Category Pareto | Return Reasons |
| :---: | :---: |
| ![Category Pareto](reports/charts/02_category_pareto.png) | ![Return Reasons](reports/charts/03_return_reasons.png) |

![Brand Control Charts](reports/charts/04_brand_anomaly_control_charts.png)

![Root-Cause Isolation](reports/charts/06_root_cause_isolation.png)

| Payment & Customer Cohorts | Regional Hub Signal |
| :---: | :---: |
| ![Payment & Cohorts](reports/charts/05_payment_and_customer_cohorts.png) | ![Transit Damage](reports/charts/07_location_transit_damage.png) |

---

## 5 Detected Operational Anomalies (100% Recall — No Hardcoding in Detector)

| Case | Entity | Window | Baseline → Observed | Dominant Reason | Est. Excess Impact | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **Case 1** | `Tokyo Talkies \| Bottomwear` | W32–W40 | 21.07% → **39.81%** (+18.74 pp) | Size/Fit (+17.63 pp) | ~₹2.06 L (Aug–Sep) | Critical |
| **Case 2** | `SASSAFRAS \| Topwear` | W41–W46 | 17.00% → **31.98%** (+14.98 pp) | Quality/Defect (+16.86 pp)* | ~₹40.5k (Oct) | Critical |
| **Case 3** | `Anouk \| Ethnic Wear` | W22–W28 | 19.77% → **37.95%** (+18.18 pp) | Image Mismatch (+19.59 pp) | ~₹2.93 L (Jun–Jul) | Critical |
| **Case 4** | `Roadster \| Bottomwear` | W47–W51 | 19.17% → **39.19%** (+20.02 pp) | Wrong Product (+22.67 pp) | ~₹1.39 L (Dec) | Critical |
| **Case 5** | `Jaipur & Lucknow Hubs` | W18–W25 | 19.39% → **38.00%** (JAI, 54 brands) | Damaged in Transit | Hub-wide 3PL SLA | High |

*\*Case 2 was diluted at brand-wide rollup and caught specifically by **Brand × Category** monitoring (`Z = 4.76`).*

---

## Repository Structure

```text
├── data/
│   ├── raw/                  # 3 real downloaded Myntra catalog files
│   └── processed/            # SQLite DB (myntra_returns.db), clean CSVs, sql_outputs/
├── sql/                      # Priority 1: Schema, views, DQ audit, 22 analytical queries
├── excel/                    # Priority 2: 10-sheet workbook + formula & Power Query guides
├── reports/                  # Priority 3: Business report, 5 case studies, recommendations, tracker, charts/
├── python/                   # Priority 4: Modular ETL, SQL runner, stats, charts, Excel builder, notebook
├── docs/                     # Dataset lineage, data dictionary, KPIs, methodology, interview prep guide
└── README.md
```

---

## Reproducible Setup & Execution

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas numpy scipy matplotlib seaborn openpyxl requests

python python/01_assess_raw_catalogs.py          # Stage 2: Profile 3 real catalogs
python python/02_build_database.py               # Stage 3: Build SQLite star schema + DQ audit (16/16 PASS)
python python/03_run_sql_queries.py              # Stage 4: Run all 22 SQL queries -> sql_outputs/
python python/04_statistical_anomaly_detection.py # Stage 5: Brand, Brand×Cat & Hub anomaly monitoring
python python/05_eda_and_supporting_charts.py    # Generate 7 Matplotlib figures -> reports/charts/
python python/06_build_excel_workbook.py         # Build 10-sheet formula-driven Excel workbook (~10 MB)
python python/07_verify_project.py               # End-to-end integrity & artifact verification
```

---

## Key Documentation & Interview Prep
- [Dataset Documentation](docs/dataset_documentation.md) | [Data Dictionary](docs/data_dictionary.md) | [KPI Definitions](docs/kpi_definitions.md)
- [Methodology & Assumptions](docs/methodology_and_assumptions.md) | [Data Quality Report](reports/data_quality_report.md)
- [Excel Formula Guide](excel/excel_formula_guide.md) | [Power Query & PivotTable Steps](excel/power_query_steps.md)
- [Myntra CX Interview Prep Guide](docs/interview_prep_guide.md)
