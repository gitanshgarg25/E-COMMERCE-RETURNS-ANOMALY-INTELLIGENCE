# KPI Definitions & Analytics Contract

Every return-rate KPI in this project uses an explicit **numerator, denominator, grain, and owner**. Never mix order-level returns, unit-level returns, and return requests.

| KPI | Formula | Denominator | Exclusion Rules | Primary Owner |
| :--- | :--- | :--- | :--- | :--- |
| **Order-Level Return Rate** | `COUNT(DISTINCT order_id with ≥1 Completed return) / COUNT(DISTINCT Delivered order_id)` | Delivered orders | Excludes `Cancelled` & `RTO` | Customer Experience |
| **Unit-Level Return Rate** | `SUM(completed_returned_qty) / SUM(delivered_qty)` | Delivered units | Excludes `Cancelled` & `RTO` | Finance / Supply Chain |
| **Return-Request Rate** | `COUNT(return_id) / COUNT(Delivered order_line_id)` | Delivered lines | Includes `Pending` & `Rejected` | Returns Ops / Support |
| **RTO Rate** | `COUNT(DISTINCT RTO order_id) / COUNT(DISTINCT total order_id)` | All placed orders | None | Logistics / Payments |
| **Reason Share (%)** | `returned_qty(reason=X) / total_returned_qty` | Returned units | Only return requests | Diagnostics |
| **Reason-Attributed Return Rate (%)** | `returned_qty(reason=X) / total_delivered_qty` | Delivered units | Excludes `Cancelled` & `RTO` | Root-Cause Owner |
| **Category Contribution Index** | `(% Share of Returns) / (% Share of Delivered Units)` | Platform ratio (`1.0` = neutral) | Delivered only | Merchandising |
| **Refund % of Gross GMV** | `SUM(refund_amount_inr) / SUM(delivered_order_line_value_inr)` | Gross delivered GMV | Rejected returns = ₹0 refund | Finance |
| **WoW / MoM Change (pp)** | `Current_Rate - Prior_Rate` (in percentage points) | Same grain | Report alongside relative % | Weekly Review |
| **Excess Refund Impact (INR)** | `MAX(0, returned_units - expected_units_at_baseline) × avg_unit_value` | Brand/category leave-one-out baseline | Only positive spikes | Prioritization |
