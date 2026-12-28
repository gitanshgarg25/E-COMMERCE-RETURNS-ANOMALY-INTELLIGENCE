# Methodology, Statistical Framework & Assumptions

## 1. Hybrid Real + Synthetic Data Architecture

| Layer | Provenance | Exact Scope |
| :--- | :--- | :--- |
| Product & Brand Catalog (`Dim_Brand`, `Dim_Product`) | **REAL** (public Myntra scrapes from HuggingFace) | 3,902 unique SKUs across 499 real brands, real INR prices, real URL categories, and real size/material fields where available |
| Locations & Calendar (`Dim_Location`, `Dim_Date`) | **Derived / Real-format** | 28 real Indian Tier-1/2/3 cities (140 6-digit pincode records) & 2025 calendar with Indian retail events |
| Orders, Customers, Returns (`Dim_Customer`, `Fact_Orders`, `Fact_Returns`) | **SYNTHETIC** (fixed seed `42`) | 18,000 customers, 50,000 orders (62,937 line items), 13,830 return requests, explicitly tagged in `data_origin` |

**Disclosure Rule:** Never cite synthetic return rates, GMV, or case findings as actual Myntra operational performance.

---

## 2. Statistical Anomaly Detection Methods (Plain-English Teaching Guide)

| Method | Mathematical Concept | When to Use | Interpretation | Key Limitation |
| :--- | :--- | :--- | :--- | :--- |
| **Mean vs. Median** | Average vs. middle value across baseline periods | Establish historical baseline | Use **median** when 1–2 past spikes skew the mean | Mean alone hides skewness |
| **Standard Deviation (σ)** | Typical spread around the mean | Measure natural period-to-period volatility | High-volume brands have tighter σ than small brands | Assumes roughly symmetric spread |
| **Percentiles & IQR Upper Fence** | `IQR = Q3 − Q1`; Fence = `Q3 + 1.5 × IQR` | Non-parametric outlier detection | Values above fence are statistically unusual **even without normality** | Needs ≥6 baseline periods |
| **Z-Score (Leave-One-Out)** | `(Observed − Mean_other) / Std_other` | Standardize deviations across brands with different variances | `Z ≥ 2.0` ≈ top ~2.3% tail under normality; `Z ≥ 2.5` = strong signal | **Leave-one-out** prevents a giant spike from inflating its own baseline mean/std! |
| **4-Week Rolling Mean** | Average of current + prior 3 weeks (`ROWS BETWEEN 3 PRECEDING AND CURRENT ROW`) | Smooth daily/weekly noise | Separates sustained shifts from 1-week blips | Slight lag on sudden onset |
| **pp Change vs. Relative %** | `Rate2 − Rate1` vs `(Rate2 − Rate1)/Rate1` | Executive reporting | Always report **both**! Going `2% → 4%` is `+2 pp` but `+100%` relative | Relative % alone exaggerates low baselines |

### Guardrails Built Into Our Detector
1. **Minimum Volume Guardrail:** `delivered_units >= 35/month` (brand-level) and `>= 25/month` (brand × category) + `>= 6 active months`. Stops `1/1 = 100%` noise from flooding alerts.
2. **Dual Threshold Rule (Absolute + Statistical):** A brand-month is only flagged **High/Critical** when **both** percentage-point increase (`≥ 6 pp` High / `≥ 10 pp` Critical) **AND** statistical extremity (`Z ≥ 2.0 / 2.5` **OR** above IQR upper fence) hold.
3. **Brand × Category Monitoring Grain:** Prevents portfolio dilution (proved by `SASSAFRAS | Topwear`: missed at brand rollup, caught at `Z = 4.76` at Brand × Category grain!).
4. **Regional Hub Monitoring:** Separate city/hub detector catches multi-brand carrier issues (proved by `Jaipur` & `Lucknow` affecting 54 brands simultaneously!).

---

## 3. Documented Simulation Ground Truth (Validation Only — Never Used by Detector)
Saved in `data/processed/simulation_ground_truth.json` solely to verify detector recall:
- `ANOM_1`: Tokyo Talkies | Bottomwear (W32–W40) — Size/Fit - Too Small (**Detected: Critical, Z=3.04**)
- `ANOM_2`: SASSAFRAS | Topwear (W41–W46) — Quality/Defect (**Detected: Critical, Z=4.76 at Brand×Category**)
- `ANOM_3`: Anouk | Ethnic Wear (W22–W28) — Image Mismatch (**Detected: Critical, Z=4.69**)
- `ANOM_4`: Roadster | Bottomwear (W47–W51) — Wrong Product (**Detected: Critical, Z=4.29**)
- `ANOM_5`: Jaipur & Lucknow Hubs (W18–W25) — Damaged in Transit (**Detected: Hub Alert, Z=4.79 & Z=2.84**)

*(Detector recall on injected scenarios: **5 / 5 = 100%**.)*

---

## 4. Key Assumptions & Limitations
- No real customer-level Myntra data is public; simulated distributions approximate Indian fashion e-commerce benchmarks.
- `is_repeat_customer_order` starts fresh on `2025-01-01`, causing **left-censoring** of the "New" share in late-year months (documented explicitly in Case 1 & Case 4).
- **Zero post-intervention data exists:** `after_intervention_rate_pct` is intentionally left blank.
- Reverse-logistics costs are modeled estimates (`₹115–₹195/return + ₹35 COD handling`).
