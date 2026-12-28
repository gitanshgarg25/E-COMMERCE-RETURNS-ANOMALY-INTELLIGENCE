# Excel Formula Guide & Interview Teaching Reference

This guide explains every key formula implemented inside [Myntra_Returns_Anomaly_Intelligence.xlsx](file:///Users/gitanshgarg/Downloads/return%20anamoly/excel/Myntra_Returns_Anomaly_Intelligence.xlsx) — its syntax, how it works, why we used it, and a practical Myntra CX interview example.

---

## 1. `SUMIFS` (Conditional Sum)
- **Syntax:** `=SUMIFS(sum_range, criteria_range1, criteria1, [criteria_range2, criteria2], ...)`
- **Project Example (`Brand Performance`, Col D):**
  `=SUMIFS('Raw Data'!$R$2:$R$62938, 'Raw Data'!$E$2:$E$62938, A5, 'Raw Data'!$N$2:$N$62938, "Delivered")`
- **How It Works:** Sums ordered units (`Col R`) **only** where `brand_name` matches `A5` **and** `order_status = "Delivered"`.
- **Why Useful:** Enforces our **denominator discipline** (never includes Cancelled or RTO orders in return-rate denominators).
- **Interview Tip:** Always remember `SUMIFS` puts `sum_range` **first** (opposite of legacy `SUMIF`).

## 2. `COUNTIFS` (Conditional Count)
- **Syntax:** `=COUNTIFS(criteria_range1, criteria1, [criteria_range2, criteria2], ...)`
- **Project Example (`Payment Analysis`, Col C):**
  `=COUNTIFS('Raw Data'!$O$2:$O$62938, A6, 'Raw Data'!$N$2:$N$62938, "RTO")`
- **How It Works:** Counts how many order lines in payment group `COD` vs `Prepaid` resulted in `RTO`.
- **Interview Tip:** Mention that `COUNTIFS` counts *rows/lines*; if you need *distinct orders* in Excel, use PivotTables with Data Model "Distinct Count" or SQL `COUNT(DISTINCT order_id)`.

## 3. `AVERAGEIFS` (Conditional Average)
- **Syntax:** `=AVERAGEIFS(average_range, criteria_range1, criteria1, ...)`
- **Project Example (`Return Reason Analysis`, Col H):**
  `=AVERAGEIFS('Raw Data'!$AC$2:$AC$62938, 'Raw Data'!$Z$2:$Z$62938, A7, 'Raw Data'!$N$2:$N$62938, "Delivered")`
- **Why Useful:** Measures average `days_to_return` per reason while ignoring blank/non-returned rows and excluding non-delivered orders.

## 4. `XLOOKUP` (Modern Lookup — Excel 365 / 2021+)
- **Syntax:** `=XLOOKUP(lookup_value, lookup_array, return_array, [if_not_found])`
- **Project Example (`Brand Performance`, Col I):**
  `=IFERROR(_xlfn.XLOOKUP(A5, $P$5:$P$34, $Q$5:$Q$34), 0.20)` *(openpyxl writes `_xlfn.` prefix; Excel 365 displays it cleanly as `=XLOOKUP(...)`!)*
- **Why Better Than VLOOKUP:** No column-index number counting, works left-to-right **or** right-to-left, exact match by default, built-in fallback.

## 5. `VLOOKUP` (Legacy Exact Lookup)
- **Syntax:** `=VLOOKUP(lookup_value, table_array, col_index_num, FALSE)`
- **Project Example (`Executive Summary`, Row 16):**
  `=VLOOKUP("COD", 'Payment Analysis'!A6:G7, 7, FALSE)`
- **Interview Tip:** Always pass `FALSE` for exact match — omitting it defaults to approximate match and silently returns wrong values on unsorted text!

## 6. `INDEX` + `MATCH` (Universal Flexible Lookup)
- **Syntax:** `=INDEX(return_range, MATCH(lookup_value, lookup_range, 0))`
- **Project Example (`Executive Summary`, Row 13):**
  `=INDEX('Brand Performance'!A5:A34, MATCH(MAX('Brand Performance'!F5:F34), 'Brand Performance'!F5:F34, 0))`
- **How It Works:** `MAX` finds the highest return rate; `MATCH(..., 0)` finds its row position; `INDEX` returns the brand name from that exact row! Works in **every** version of Excel and Google Sheets.

## 7. `IF`, `AND`, `OR`, `IFERROR` (Business Logic & Error Guardrails)
- **Project Example (`Anomaly Monitoring`, Col K):**
  `=IF(C11<$B$4,"Low Volume",IF(AND(G11>=$B$7,OR(I11>=$B$8,E11>0.30)),"Critical", ...))`
- **How It Works:** First blocks low-volume rows (`C11 < $B$4`), then checks whether **both** absolute pp delta exceeds threshold **AND** either Z-score **OR** IQR upper fence is breached.
- **`IFERROR`:** Wraps divisions like `=IFERROR(E5/D5, 0)` to prevent `#DIV/0!` errors on empty brand/reason filter slices.

## 8. `RANK` (Volume-Gated Ranking)
- **Project Example (`Brand Performance`, Col K):**
  `=IF(D5>=200, RANK(F5, $F$5:$F$34, 0), "Low Vol")`
- **Note:** `0` = descending (highest return rate = Rank 1). Paired with volume gate so tiny brands don't hijack Rank 1.

## 9. Text & Date Functions (`Raw Data`, Helper Columns AD–AF)
- **Example:** `=TEXT(DATE(VALUE(LEFT(K2,4)),VALUE(MID(K2,6,2)),VALUE(RIGHT(K2,2))),"mmm-yy")`
- **How It Works:** Safely parses ISO text dates (`YYYY-MM-DD`) into true Excel serial dates formatted as `Jan-25`, `Feb-25`, etc. — immune to US/UK locale date-parsing bugs!
