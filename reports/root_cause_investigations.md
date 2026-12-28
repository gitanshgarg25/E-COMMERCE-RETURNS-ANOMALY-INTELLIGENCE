# Root-Cause Investigation Report — 5 Evidence-Backed Business Cases

> **Analytical Transparency:** All product SKUs, brands, categories, and INR prices come from **REAL** publicly scraped Myntra catalog files. All order transactions, customer cohorts, locations, payments, and return events are **SYNTHETIC** (`seed=42`) to demonstrate an end-to-end Myntra CX investigation workflow.
>
> Every number below traces directly to SQL queries `Q01`–`Q22` (`data/processed/sql_outputs/`) and `python/04_statistical_anomaly_detection.py`. **Observed evidence** is strictly separated from **root-cause hypotheses**.

![Root-Cause Isolation Chart](charts/06_root_cause_isolation.png)

---

## CASE 1 — `Tokyo Talkies | Bottomwear` (Size/Fit Return Surge)
**Priority:** Critical | **Window:** Weeks 32–40 (Aug–Sep 2025) | **SQL Trace:** `Q05`, `Q08`, `Q20`, `Q22`

1. **Is the increase statistically unusual?** **Yes.** At Brand × Category grain, `Tokyo Talkies | Bottomwear` spiked to **38.08%** in Aug 2025 (**+15.30 pp**, `Z = 2.57`) and **39.53%** in Sep 2025 (**+16.89 pp**, `Z = 3.04`) vs. a leave-one-out baseline of ~**22.7%**. Over the full W32–W40 window (`Q20`), unit return rate rose from **21.07% → 39.81% (+18.74 pp)** on **736 delivered units**.
2. **Is it caused by one particular category?** **Yes.** Concentrated in `Bottomwear` (whereas `Topwear` / `Dresses` remained stable).
3. **Are specific SKUs driving it?** (`Q22`) High-velocity Bottomwear SKUs surged well past 60–75% inside W32–W40:
   - `16607290_STD` — *Tokyo Talkies Women Green Jogger Stretchable Jeans*: **77.78%** (7/9 units)
   - `16337736_STD` — *Tokyo Talkies Women Yellow Regular Fit Trousers*: **75.00%** (9/12 units)
   - `13641432_STD` — *Tokyo Talkies Women Blue Boyfriend Fit Jeans*: high window rate
   - Annual top SKUs (`Q08`): `16607340_STD` (36.84%), `17442836_STD` (36.73%), `17602874_STD` (34.15%) all have `Size/Fit` as #1 reason.
4. **Return reason evidence:** `Size/Fit` surged **9.82% → 27.45% (+17.63 pp)** of delivered units (**61.8–63.1%** of all returns in Aug–Sep!), explaining **~94%** of the total jump. Other reasons (`Quality/Defect` 3.50% vs 3.26%, `Image Mismatch` 2.40% vs 2.72%) stayed flat.
5. **Location check:** Distributed across cities (no single-pincode skew).
6. **New vs. Repeat customers:** `New` share dropped from **32.96% → 18.23%** — **note:** this reflects *late-year left-censoring* (fewer customers placing their very first 2025 order in Aug–Sep), NOT proof that repeat buyers drove the spike.
7. **COD association:** **No.** COD share was unchanged (**34.89%** baseline vs **34.44%** window).
8. **Estimated business impact (Aug–Sep excess only):** **₹1,86,247.67** excess refunds (`₹91,314` Aug + `₹94,933` Sep) + **₹19,845.39** excess reverse-logistics cost (**~₹2.06 L** across 2 months).
9. **Observed Evidence vs. Root-Cause Hypothesis:**
   - *Observed:* Step-change increase isolated to `Bottomwear` and `Size/Fit` (predominantly *Too Small*).
   - *Hypothesis (to verify physically):* Incorrect/outdated PDP size chart, inconsistent waist/hip grading in a new production lot, or missing stretchability guidance.
10. **Recommended Action & Success Metric:**
    - *Owner:* Catalog Quality & Sizing Team + Brand Partner.
    - *Action:* Re-measure physical garments on flagged SKUs, correct size chart, add a *"Runs Small — Size Up"* PDP fit banner.
    - *Success Metric:* Track `Tokyo Talkies | Bottomwear` `Size/Fit` return rate over 4–6 post-fix weeks (target: back toward **≤ 10–11%** of delivered units).

---

## CASE 2 — `SASSAFRAS | Topwear` (Quality/Defect Batch Spike — Hidden at Brand Rollup!)
**Priority:** Critical | **Window:** Weeks 41–46 (Oct–Nov 2025) | **SQL Trace:** `Q20`, `Q22`

1. **Is the increase statistically unusual?** **Yes — and it proves why Brand × Category monitoring is mandatory.** At overall brand grain, `SASSAFRAS` looked normal (diluted across Dresses/Bottomwear). At **Brand × Category** grain, `SASSAFRAS | Topwear` hit **33.70%** in Oct 2025 (**+16.03 pp**, `Z = 4.76`) vs. **17.67%** baseline! Full W41–W46 window (`Q20`): **17.00% → 31.98% (+14.98 pp)** across **247 delivered units**.
2. **Category isolation:** Strictly `Topwear`.
3. **Top affected SKUs (`Q22`):**
   - `13668984_STD` — *SASSAFRAS Black & Beige Animal Printed Sweetheart Neck Top*: **58.33%** (7/12)
   - `13581118_STD` — *SASSAFRAS Pink & Orange Floral Printed Puff Sleeves Blouse*: **55.56%** (5/9)
   - `13936010_STD` — *SASSAFRAS Enthralling Pink Solid Ruched Crop Top*: **50.00%** (5/10)
   - `16044132_STD` — *SASSAFRAS Black Ribbed Solid Winter Top*: **50.00%** (5/10)
   - `14498202_STD` — *SASSAFRAS White Solid Crop Top*: **43.75%** (7/16; also #5 highest annual SKU in `Q08` with `Quality/Defect` #1!)
4. **Return reason evidence:** `Quality/Defect` jumped **2.98% → 19.84% (+16.86 pp)** — **52.8%** of all Oct returns.
5. **Location / COD / Customer checks:** No COD spike (**33.62% → 35.81%**); `Size/Fit` stayed flat (**7.46% → 8.10%**).
6. **Estimated business impact (Oct flagged month):** **₹34,959.83** excess refunds + **₹5,570.71** excess reverse logistics (**~₹40.5k** — note lower unit ASP of Topwear vs Bottomwear/Ethnic Wear, plus brand-trust risk!).
7. **Observed vs. Hypothesis:**
   - *Observed:* Sharp Oct–Nov spike exclusively in `Topwear` and `Quality/Defect`.
   - *Hypothesis (to verify):* Suspect vendor batch defect (stitching, fabric tearing, color bleed, or sizing-independent finish defect) entering inventory around Oct 2025.
8. **Recommended Action & Success Metric:**
   - *Owner:* Sourcing & Vendor Quality Control (QC).
   - *Action:* Pull inbound QC inspection records by PO/lot ID, quarantine affected warehouse stock for physical audit, issue vendor CAPA.
   - *Success Metric:* Post-quarantine `Quality/Defect` return rate on `SASSAFRAS | Topwear` returning to **≤ 3.5%** of delivered units.

---

## CASE 3 — `Anouk | Ethnic Wear` (Catalog Image Mismatch)
**Priority:** Critical | **Window:** Weeks 22–28 (Jun–Jul 2025) | **SQL Trace:** `Q05`, `Q20`, `Q22`

1. **Is the increase statistically unusual?** **Yes — highest single-month ₹ impact across all brand anomalies.** `Anouk | Ethnic Wear` jumped to **36.98%** in Jun 2025 (**+15.93 pp**, `Z = 4.69`) and stayed elevated at **29.72%** in Jul 2025 (**+8.01 pp**). Full W22–W28 window (`Q20`): **19.77% → 37.95% (+18.18 pp)** on **1,062 delivered units**!
2. **Category isolation:** Concentrated in `Ethnic Wear` (also pushed `Anouk` to **₹34.74 L** annual refunds — #1 highest-refund brand in `Q05`).
3. **Top affected SKUs (`Q22`):**
   - `17093788_STD` — *Anouk Women Black Solid Pleated Round Neck Pure Cotton Kurta*: **75.00%** (6/8)
   - `14884736_STD` — *Anouk Women Multicoloured Floral Printed Sequinned Kurta*: **66.67%** (8/12)
   - `10777548_STD` — *Anouk Women Navy Blue & Off-White Checked Straight Kurta*: **66.67%** (6/9)
   - `1425443_XL` — *Anouk Women Black & Red Ikat Woven Design Straight Kurta*: **66.67%** (6/9)
   - `1781546_XXL` — *Anouk Women Pink Printed Straight Kurta*: **53.85%** (7/13)
4. **Return reason evidence:** `Image Mismatch` surged **2.44% → 22.03% (+19.59 pp)** — **52.6%** of all Jun returns and **42.2%** in Jul. `Size/Fit` slightly *fell* (**8.67% → 7.91%**).
5. **COD check:** Flat (**33.97% → 34.62%**).
6. **Estimated business impact (Jun–Jul excess):** **₹2,64,663.88** excess refunds (`₹1,95,770` Jun + `₹68,894` Jul) + **₹28,636.13** excess reverse logistics (**~₹2.93 L** — **largest financial hit** of the 4 brand cases!).
7. **Observed vs. Hypothesis:**
   - *Observed:* Large volume-weighted spike across `Ethnic Wear` tied almost purely to `Image Mismatch` during Summer EOSS launch.
   - *Hypothesis:* Over-processed studio lighting, inaccurate print/shade representation, or outdated catalog photography after fabric refresh.
8. **Recommended Action & Success Metric:**
   - *Owner:* Catalog Content & Studio Operations.
   - *Action:* Audit customer return comments + physical samples; re-shoot affected SKUs under neutral daylight, add unedited fabric close-up swatches and finish notes.
   - *Success Metric:* `Image Mismatch` rate on `Anouk | Ethnic Wear` returning to **≤ 3.0%**.

---

## CASE 4 — `Roadster | Bottomwear` (Wrong Product Delivered — Warehouse Error)
**Priority:** Critical | **Window:** Weeks 47–51 (Nov–Dec 2025) | **SQL Trace:** `Q20`, `Q22`

1. **Is the increase statistically unusual?** **Yes.** Brand-wide `Z = 5.35` in Dec 2025 (**27.91%** vs **18.87%**); at `Roadster | Bottomwear` grain, **34.14%** (**+13.88 pp**, `Z = 4.29`). Full W47–W51 window (`Q20`): **19.17% → 39.19% (+20.02 pp)** on **472 delivered units**.
2. **Category / SKU concentration (`Q22`):**
   - `11930870_STD` — *Roadster Women Blue Skinny Fit Mid-Rise Jeans*: **75.00%** (6/8)
   - `15441200_STD` — *Roadster Women Olive Green Solid Regular Fit Jeans*: **75.00%** (6/8)
   - `11688404_STD` — *Roadster Women Blue Skinny Fit Mid-Rise Jeans*: **70.00%** (7/10)
   - `15773298_STD` & `15773602_STD`: **45.45%** each (5/11)
3. **Return reason evidence:** `Wrong Product` exploded **1.48% → 24.15% (+22.67 pp)** — **54.5%** of Dec returns! All other reasons stayed flat or dropped.
4. **COD check:** Flat (**35.52% → 34.80%**).
5. **Estimated business impact (Dec flagged month):** **₹1,27,908.83** excess refunds + **₹10,835.12** excess reverse logistics (**~₹1.39 L** — preventable pure operational loss!).
6. **Observed vs. Hypothesis:**
   - *Observed:* Peak-season (Winter EOSS) jump in `Wrong Product` across look-alike denim SKUs (`Skinny Fit Mid-Rise Jeans` sharing nearly identical titles!).
   - *Hypothesis:* FC bin-slot mix-up, barcode/hang-tag mislabeling, or bypassed scan-to-pack verification during high dispatch load.
7. **Recommended Action & Success Metric:**
   - *Owner:* Fulfillment Center (FC) Operations.
   - *Action:* Immediate physical bin audit, separate visually similar denim styles across pick locations, mandate barcode scan verification before sealing packs.
   - *Success Metric:* `Wrong Product` return rate dropping from **24.15%** back to **≤ 1.5%** within 2 weeks of fix.

---

## CASE 5 — `Jaipur (JAI-Hub) & Lucknow (LKO-Hub)` (Multi-Brand Transit Damage Cluster)
**Priority:** High | **Window:** Weeks 18–25 (May–Jun 2025) | **SQL Trace:** `Q18`, `Q19`, `Q21`

![Location Transit Damage Chart](charts/07_location_transit_damage.png)

1. **Is the increase statistically unusual?** **Yes.** Regional monitoring flagged BOTH hubs simultaneously:
   - **Jaipur (`JAI-Hub`):** **42.20%** in May (**+21.25 pp**, `Z = 4.79`; `Damaged in Transit` = **19.08%** vs **2.14%** baseline!) and **32.08%** in Jun (**12.45%** damaged). Full W18–W25 window (`Q21`): **19.39% → 38.00% (+18.61 pp)** across **429 units**.
   - **Lucknow (`LKO-Hub`):** **30.51%** in May (**+9.51 pp**, `Z = 2.84`; `Damaged in Transit` = **14.69%** vs **1.88%** baseline!). Full W18–W25 window (`Q21`): **19.73% → 30.58% (+10.85 pp)** across **412 units**.
2. **Why this is NOT a brand problem:** **54 distinct brands** were affected in Jaipur AND **54 distinct brands** in Lucknow! Top pincodes in annual `Q19`: `302004` (Jaipur, 25.21%, 4.03% dmg), `226001` (Lucknow, 24.13%, 2.51% dmg), `302038` (Jaipur, 23.52%, 3.44% dmg).
3. **Observed vs. Hypothesis:**
   - *Observed:* Concurrent multi-brand `Damaged in Transit` surge localized strictly to two North Tier-2 hubs during May–Jun 2025.
   - *Hypothesis:* Third-party logistics (3PL) line-haul/sorting mishandling, temporary heat/monsoon outer-packaging degradation, or hub transfer station issue.
4. **Recommended Action & Success Metric:**
   - *Owner:* Logistics & Last-Mile Operations.
   - *Action:* Audit JAI/LKO 3PL carrier damage logs & hub CCTV/sorting SOPs, inspect mailer GSM specs, shift fragile/high-value orders to tamper-proof double-layer packaging.
   - *Success Metric:* `Damaged in Transit` return rate at `JAI-Hub` & `LKO-Hub` returning to **≤ 1.5%** of delivered units.

---

## Methodological & Censoring Caveats
- **Left-Censoring of "New Customer" Share:** Late-year windows show lower `new_cust_share_pct` (e.g., 8.12% in Dec for Roadster) because active shoppers placed earlier orders in Jan–Nov 2025. Always compare cohort rates **within the same calendar month**, never raw mix across months.
- **Correlation vs. Causation:** Statistical thresholds (`Z-score`, `IQR`, `pp jump`) are **investigation triggers**, not proof of root cause. Every hypothesis above requires physical inspection (garment measurements, QC lot logs, FC bins, carrier damage photos) before blaming a brand or carrier.
- **Small-Sample Caution on SKUs:** Individual SKU window counts (`n = 8–16` in `Q22`) guide **where to inspect first**, not statistically definitive standalone rates.
