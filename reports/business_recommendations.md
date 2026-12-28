# Business Recommendations & Measurement Framework

> **Important Discipline:** Every recommendation below links directly to verified SQL/statistical evidence. **No post-intervention improvement is claimed** — `after_intervention_rate` remains intentionally blank in [brand_action_tracker.csv](brand_action_tracker.csv) and Sheet 10 of the Excel workbook until real post-fix measurement occurs.

---

## Recommendation Matrix

### REC-01 — Size Chart Audit & Fit Badges (`Tokyo Talkies | Bottomwear` + High-Return Apparel)
- **Evidence:** `Tokyo Talkies | Bottomwear` jumped **21.07% → 39.81% (+18.74 pp)** in W32–W40; `Size/Fit` jumped **9.82% → 27.45%** (`Z=3.04`, ~₹2.06 L excess impact). Platform-wide, `Size/Fit` causes **39.28%** of returns (**₹92.10 L** refunds).
- **Intervention:** Physically re-measure top Bottomwear SKUs (`16607290_STD`, `16337736_STD`, `16607340_STD`, `17442836_STD`); align PDP size chart; add dynamic *"Runs Small — Consider Sizing Up"* badge and customer-reviewed fit slider.
- **Owner:** Catalog Quality & Sizing Team + Brand Account Manager.
- **Priority:** Critical (P0).
- **Expected Measurable Outcome:** Return `Tokyo Talkies | Bottomwear` `Size/Fit` rate toward baseline (**~9–11%**) without depressing conversion rate.
- **Follow-Up Metric & Guardrail:** 4-week rolling `Size/Fit` return rate + Add-to-Cart → Order conversion rate.

### REC-02 — Vendor Batch Quarantine & QC Audit (`SASSAFRAS | Topwear`)
- **Evidence:** `SASSAFRAS | Topwear` surged **17.00% → 31.98% (+14.98 pp)** in W41–W46 (`Z=4.76`), with `Quality/Defect` climbing **2.98% → 19.84%** across SKUs like `13668984_STD`, `13581118_STD`, `14498202_STD`.
- **Intervention:** Quarantine remaining inventory from suspect Oct PO batches, conduct inbound AQL sampling across stitching/dye/finish, require vendor CAPA (Corrective and Preventive Action) before restock.
- **Owner:** Sourcing & Vendor QC.
- **Priority:** Critical (P0).
- **Success Metric:** `Quality/Defect` return rate on restocked Topwear lots **≤ 3.5%**.

### REC-03 — Neutral-Lighting Re-Shoot & Swatch Transparency (`Anouk | Ethnic Wear`)
- **Evidence:** `Anouk | Ethnic Wear` jumped **19.77% → 37.95% (+18.18 pp)** in W22–W28 (`Z=4.69`), generating **₹2.93 L** excess impact across Jun–Jul. `Image Mismatch` soared **2.44% → 22.03%**.
- **Intervention:** Re-shoot affected ethnic SKUs (`17093788_STD`, `14884736_STD`, `10777548_STD`, `1425443_XL`) under standardized color-calibrated lighting; publish unedited fabric texture close-ups and disclaimer notes on subtle dye variations.
- **Owner:** Catalog Content & Studio Operations.
- **Priority:** Critical (P0).
- **Success Metric:** `Image Mismatch` return rate back to **≤ 3.0%**.

### REC-04 — FC Bin Audit & Scan-to-Pack Verification (`Roadster | Bottomwear`)
- **Evidence:** `Roadster | Bottomwear` hit **39.19%** vs **19.17%** (+20.02 pp, `Z=4.29` in Dec); `Wrong Product` exploded **1.48% → 24.15%** on visually similar denim SKUs (`11930870_STD`, `15441200_STD`, `11688404_STD`).
- **Intervention:** Conduct immediate physical bin verification, separate near-identical SKU titles into non-adjacent pick slots, enforce mandatory barcode scan-to-pack verification during peak EOSS dispatch.
- **Owner:** Fulfillment Center (FC) Operations.
- **Priority:** Critical (P0).
- **Success Metric:** `Wrong Product` return rate dropping to **≤ 1.5%** within 2 weeks (purely controllable ops win!).

### REC-05 — Hub SLA Audit & Packaging Upgrade (`Jaipur` & `Lucknow` Hubs)
- **Evidence:** Multi-brand `Damaged in Transit` spike across **54 brands** simultaneously in both `JAI-Hub` (**0.88% → 16.32%**) and `LKO-Hub` (**1.23% → 11.65%**) during W18–W25 (`Q21`).
- **Intervention:** Audit 3PL courier damage-claim rates, inspect monsoon/heat packaging durability at hub transfer points, pilot higher-GSM tamper-proof mailers for affected routes.
- **Owner:** Logistics & Last-Mile Operations.
- **Priority:** High (P1).
- **Success Metric:** `Damaged in Transit` rate at `JAI-Hub` & `LKO-Hub` **≤ 1.5%**.

### REC-06 — Prepaid Incentive & Confirmation Flow Pilot (Platform COD Gap)
- **Evidence:** COD orders (`35.9%` of volume) incur **5.53% RTO** vs **~1.5%** Prepaid and **22.78%** post-delivery return rate vs **~18.6%** Prepaid (**+4.2 pp** higher, **₹10.42 L** reverse logistics).
- **Intervention:** Run a controlled **A/B test** offering small UPI/Prepaid checkout nudges (e.g., instant ₹25–₹50 cashback or faster refund guarantee) on high-return categories (`Bottomwear`, `Ethnic Wear`, `Dresses`) + WhatsApp/IVR confirmation for high-RTO pincodes.
- **Owner:** Payments & CX Growth Team.
- **Priority:** Medium (P2).
- **Guardrail Metric:** Monitor checkout conversion rate alongside COD share, RTO %, and net contribution margin (avoid losing genuine COD customers who convert profitably).

### REC-07 — Operationalize Weekly Brand × Category Anomaly Monitoring
- **Intervention:** Adopt our SQL (`Q13`) + statistical guardrails (`min_units`, `Z-score`, `IQR`, leave-one-out baseline) as an automated weekly CX digest so spikes are caught in **Week 1–2** instead of after 6–8 weeks of excess refunds.
- **Owner:** CX Analytics Team.
- **Priority:** High (P1).
- **Success Metric:** Mean Time to Detect (MTTD) reduced from ~4–6 weeks to **≤ 10 days**.
