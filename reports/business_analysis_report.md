# Executive Business Analysis Report — E-Commerce Returns & Anomaly Intelligence

**Prepared for:** Customer Experience & Returns Analytics Portfolio (Myntra BA Intern Target Role)  
**Data Scope:** 2025 Full Year (`2025-01-01` to `2025-12-31`) | **REAL** Myntra public catalog (`3,902 SKUs`, `499 brands`) + **SYNTHETIC** order/return events (`50,000 orders`, `62,937 lines`, seed `42`).  
> *Note: Simulated event findings demonstrate analytical methodology and MUST NOT be presented as actual Myntra operational results.*

---

## 1. Executive Summary & Platform Scorecard (`SQL Q01`)

| Metric | Value | Definition / Denominator |
| :--- | ---: | :--- |
| Total Orders Placed | **50,000** | All unique `order_id` |
| Delivered Orders | **46,827** | Excludes 1,700 Cancelled & 1,473 RTO (**2.95% RTO**) |
| Delivered Units | **64,154** | Primary unit-level denominator |
| Completed Returned Orders | **11,921** | Orders with ≥1 completed return |
| **Order-Level Return Rate** | **25.46%** | `11,921 / 46,827` delivered orders |
| **Unit-Level Return Rate** | **20.06%** | `12,870 / 64,154` delivered units |
| Line Return-Request Rate | **23.48%** | Includes Pending (5.00%) & Rejected (4.33%) requests |
| Gross Delivered GMV | **₹11.05 Cr** | `₹11,04,85,645` |
| Completed Refunds | **₹2.34 Cr** | **21.21%** of gross delivered GMV |
| Reverse Logistics Cost | **₹23.34 L** | Pickup + QC handling cost across return requests |

**Why is Order Return Rate (25.46%) higher than Unit Return Rate (20.06%)?** Multi-item orders! If a customer buys 3 items and returns 1, the *order* counts as returned (100%), while only 1 of 3 *units* (33.3%) is returned. Both metrics belong on executive scorecards for different owners (CX tracks order experience; Finance/Ops track unit margin & shipping cost).

![Weekly Trend](charts/01_weekly_return_trend.png)

---

## 2. Category Pareto Contribution (`SQL Q06`)

![Category Pareto](charts/02_category_pareto.png)

- **Top 2 categories = 70.6% of all returns:** `Bottomwear` (4,679 units, **36.36%**, 21.01% rate) and `Ethnic Wear` (4,410 units, **34.27%**, 21.47% rate).
- **Top 3 = 85.2%:** Adding `Topwear` (1,875 units, 14.57%, 18.20% rate) covers **85.19%** of total returns.
- **Highest return rate:** `Dresses & Jumpsuits` (**21.91%**, contribution index **1.09**).
- **Lowest return rate:** `Accessories & Beauty` (**9.32%**, contribution index **0.46**) & `Home & Lifestyle` (**10.82%**, index **0.54**).

**Business takeaway:** Prioritizing return-reduction pilots in `Bottomwear` + `Ethnic Wear` addresses **>70%** of reverse-logistics volume and **₹1.77 Cr** of refund leakage.

---

## 3. Return Reasons Breakdown (`SQL Q03`)

![Return Reasons](charts/03_return_reasons.png)

- **`Size/Fit` (#1):** **5,436 requests** — **39.28%** of returns, **8.69%** of all delivered units, **₹92.10 L** refunds, **₹9.20 L** reverse logistics.
- **`Changed Mind` (#2):** 15.01% of returns (3.32% of delivered).
- **`Quality/Defect` (#3):** 14.36% of returns (3.18% of delivered, ₹33.55 L refunds).
- **`Image Mismatch` (#4):** 12.31% of returns (2.72% of delivered, ₹28.18 L refunds).
- **`Late Delivery` / `Wrong Product` / `Damaged in Transit`:** 7.10% / 6.50% / 5.45% — **collectively 19.05%**, heavily operational and directly preventable!

Average days to return is remarkably consistent (**4.3–4.7 days** post-delivery across all reasons).

---

## 4. Brand Performance & Small-Volume Guardrails (`SQL Q05` + Anomaly Stats)

Among the 26 volume-qualified brands (`≥ 200` delivered units), annual return rates cluster tightly around 19–22.5% (`STREET 9`: 22.53%, `Shree`: 22.22%, `Sangria`: 21.83%, `Libas`: 21.39%, `Anouk`: 21.09%, `Tokyo Talkies`: 20.84%).

**Why annual averages alone mislead CX teams:**
1. **Tiny-brand noise:** Without volume guardrails (`≥ 35` monthly units), small brands with `1/1 = 100%` returns dominate alerts (see `anomaly_small_volume_demo.csv`: *Moda Rapido, Inddus, KALINI, Soch, IMARA*).
2. **Portfolio dilution:** `SASSAFRAS` looked unremarkable annually, yet `SASSAFRAS | Topwear` surged **+16.03 pp** (`Z = 4.76`) in Oct 2025!
3. **Window smoothing:** `Anouk` averaged 21.09% annually yet spiked to **36.98%** in June (**₹1.96 L** excess refunds in a single month!).

![Brand Anomaly Control Charts](charts/04_brand_anomaly_control_charts.png)

---

## 5. Customer Cohorts & Payment Methods (`SQL Q14, Q15, Q16, Q17`)

![Payment & Customer Cohorts](charts/05_payment_and_customer_cohorts.png)

- **New vs. Repeat (`Q14`):** `New` first-time orders return at **20.82%** vs `Repeat` at **19.71%** (**+1.11 pp** higher — higher sizing/fit uncertainty on first purchase).
- **Return-Frequency Cohorts (`Q15`, ≥ 3 delivered orders, neutral terminology):**
  - `Zero-Return (0%)`: 29.15% of multi-order customers (avg 3.97 orders, 33.4% COD)
  - `Low-Return (1–25%)`: 39.14% (highest loyalty: **5.19 avg orders**, **₹2,496 AOV**!)
  - `Moderate-Return (26–50%)`: 27.02% (36.62% return rate, 36.1% COD)
  - `High-Return (>50%)`: **4.70%** (355 customers, 65.86% return rate, **37.95% COD**, 41.2% Size/Fit) — treated strictly as a *behavioral UX/sizing review cohort*, **never labeled fraudulent**.
- **COD vs. Prepaid (`Q17`):**
  - `COD` (**35.9%** of orders): **5.53% RTO** and **22.78% unit return rate** (**₹10.42 L** reverse logistics!)
  - `Prepaid` (`UPI`, `Credit Card`, `Debit Card`, `Wallet/NetBanking`): **1.30–1.72% RTO** and **18.43–18.82% unit return rate**
  - **Delta:** COD carries **+4.0 pp higher RTO** and **+4.1–4.4 pp higher post-delivery returns** at identical AOV (`~₹2,360`).

---

## 6. Seasonal Retail Events (`SQL Q04`)
- `EOSS Summer` posted the highest return rate (**22.59%**, overlapping `Anouk` Image Mismatch + `JAI/LKO` hub damage!).
- `Festive/Diwali Sale` processed peak volume (10,166 delivered units) at **19.15%** — showing **volume surges alone did NOT cause higher return rates**!

---

## 7. Prioritization Framework (Impact × Confidence × Speed-to-Fix)

| Priority | Issue | Est. Monthly Excess Impact | Confidence | Speed to Fix | Primary Owner |
| :---: | :--- | ---: | :---: | :---: | :--- |
| **P0** | `Anouk | Ethnic Wear` Image Mismatch | ~₹2.93 L (Jun–Jul) | High (Z=4.69) | Medium (2–3 wks) | Catalog Content & Studio |
| **P0** | `Tokyo Talkies | Bottomwear` Size/Fit | ~₹2.06 L (Aug–Sep) | High (Z=3.04) | Fast (1–2 wks) | Catalog Quality & Sizing |
| **P0** | `Roadster | Bottomwear` Wrong Product | ~₹1.39 L (Dec) | High (Z=4.29) | Very Fast (1 wk) | Fulfillment Center Ops |
| **P0** | `SASSAFRAS | Topwear` Quality/Defect | ~₹40.5k (Oct) | High (Z=4.76) | Fast (1–2 wks) | Sourcing & Vendor QC |
| **P1** | `JAI/LKO` Hubs Transit Damage | High (54 brands hit) | High (Z=4.79) | Medium (2–4 wks) | Logistics & Last-Mile |
| **P2** | Platform COD vs Prepaid Gap | Ongoing structural drag | High | Medium (A/B test) | Payments & CX Growth |

*(Detailed action tracker & post-intervention governance in [business_recommendations.md](business_recommendations.md) and [brand_action_tracker.csv](brand_action_tracker.csv).)*
