# Myntra CX Business Analyst Interview Prep Guide

Use these questions and concise talking points to defend every technical and business decision in this project.

---

## A. SQL Interview Questions (From Our Scripts)

1. **Why is Order Return Rate (25.46%) higher than Unit Return Rate (20.06%)?**
   - *Answer:* Multi-item orders. If a customer buys 3 items and returns 1, the *order* is 100% counted as returned, while only 33% of *units* are returned. Both metrics matter: CX cares about order friction; Finance/Supply Chain care about unit refund & shipping cost.
2. **Why exclude `Cancelled` and `RTO` orders from the return-rate denominator?**
   - *Answer:* Return rate measures *post-delivery* dissatisfaction. Cancelled/RTO orders never reached the customer; mixing them in either inflates or dilutes post-delivery CX metrics. Track RTO separately (`2.95%`, `5.53%` on COD vs `~1.5%` Prepaid).
3. **Why use `LEFT JOIN` instead of `INNER JOIN` when combining `Fact_Orders` with `Fact_Returns`?**
   - *Answer:* `INNER JOIN` drops all non-returned orders, leaving only returned rows (making return rate look like 100%!). `LEFT JOIN` preserves the full delivered denominator.
4. **How did you avoid fan-out (double-counting) when calculating GMV alongside returns?**
   - *Answer:* `vw_order_returns_flat` keeps grain at `order_line_id` (verified unique via DQ check `DQ_07` — 0 duplicate returns per line). Even safer in production: pre-aggregate `Fact_Returns` by `order_line_id` before joining.
5. **Difference between `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()`?**
   - *Answer:* Ties get the same rank in `RANK()` (next skips: 1,1,3) and `DENSE_RANK()` (no skip: 1,1,2); `ROW_NUMBER()` always assigns unique integers (used in `Q16` to isolate each customer's exact first order and `Q22` for top-5 SKUs per brand).
6. **How did you compute standard deviation in SQLite when `STDDEV()` doesn't exist?**
   - *Answer:* Population variance identity `SQRT(MAX(0, AVG(x*x) - AVG(x)*AVG(x)))` inside `Q13`. *Alternative in PostgreSQL/BigQuery:* `STDDEV_SAMP()`.
7. **Why use `LAG()` for WoW instead of self-joining on `week - 1`?**
   - *Answer:* `LAG()` is cleaner, single-pass, handles missing weeks safely when sorted, and avoids extra join conditions.

---

## B. Excel Interview Questions (From Our Workbook)

1. **`XLOOKUP` vs `VLOOKUP` vs `INDEX/MATCH`?**
   - *Answer:* `XLOOKUP` (Excel 365) is modern, exact-by-default, works left/right, and handles missing values natively. `INDEX/MATCH` works in every Excel version and handles dynamic columns safely. `VLOOKUP` is legacy and breaks when columns are inserted unless wrapped carefully. *(We demonstrated all three!)*
2. **Why `SUMIFS` with `"Delivered"` criteria instead of plain `SUMIF`?**
   - *Answer:* Return KPIs need multiple simultaneous filters (`brand_name`, `order_status = "Delivered"`, optionally `reason_group`).
3. **Why wrap divisions in `IFERROR(..., 0)`?**
   - *Answer:* Prevents ugly `#DIV/0!` cascading across `Executive Summary` KPI cards when a brand filter has zero orders in a reason category.
4. **How does your `Anomaly Monitoring` sheet support stakeholders?**
   - *Answer:* Blue input cells (`B4:B8`) hold configurable thresholds (`Min Units`, `pp Delta`, `Z-Score`). Stakeholders can adjust sensitivity live and Conditional Formatting immediately re-colors Critical/High/Watch/Normal.

---

## C. Statistics & Anomaly Detection Questions

1. **Why not flag every brand with a return rate > 25%?**
   - *Answer:* Two flaws: (1) Category baselines differ (`Dresses` ~22% vs `Accessories` ~9%); (2) Small brands (`1/1 = 100%`) create false-positive storms. Compare each brand-category against **its own leave-one-out baseline** with volume guardrails.
2. **Why leave-one-out baselines instead of including the spike month?**
   - *Answer:* A huge spike inflates both the mean and standard deviation, **masking itself** (making its own Z-score look smaller).
3. **What did Brand × Category monitoring catch that brand-wide monitoring missed?**
   - *Answer:* `SASSAFRAS | Topwear` in Oct 2025 (`33.70%` vs `17.67%` baseline, `Z = 4.76`). At brand-wide rollup, other categories diluted the signal!
4. **Why monitor by City/Hub too?**
   - *Answer:* If 54 brands spike simultaneously in `Jaipur` and `Lucknow` with `Damaged in Transit`, it's a **regional logistics/carrier problem**, not a brand problem.

---

## D. Business Sense & Ethics Questions (Myntra CX)

1. **A customer returns 65% of their orders. Should we block them immediately?**
   - *Answer:* **No.** Never equate high return rate with fraud. In our cohort table (`Q15`), `Size/Fit` accounts for 41% of returns even in the `>50%` cohort. Investigate neutral drivers first (fit uncertainty, gifting, category mix), and separate genuine *sizing guidance* from true policy-abuse investigations.
2. **Which anomaly would you fix FIRST if you only had resources for one?**
   - *Answer:* Compare **₹ impact × speed-to-fix**: `Roadster | Bottomwear` wrong-SKU FC error (`~₹1.39 L/mo`, pure controllable ops bug, 1-week bin/scan fix) for fastest ROI, alongside `Anouk | Ethnic Wear` (`~₹2.93 L` across 2 months, highest total ₹ impact).
3. **How would you measure whether fixing Tokyo Talkies' size chart worked?**
   - *Answer:* Track `Size/Fit` return rate over 4–6 post-fix weeks vs. the pre-fix baseline **and** monitor PDP conversion rate as a guardrail (a warning banner shouldn't tank sales unnecessarily). Compare against similar unaffected Bottomwear brands (difference-in-differences framing).
