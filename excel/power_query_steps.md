# Power Query & PivotTable Setup Guide

> **Technical Transparency Note:** Python's `openpyxl` library creates 100% live native Excel formulas, Tables, Data Validation dropdowns, Conditional Formatting, and Charts — **but it cannot generate refreshed Power Query connections or interactive PivotTable caches without Microsoft Excel Desktop.**
> Follow the 5-minute steps below inside Excel Desktop to add interactive PivotTables, PivotCharts, and a live SQLite/CSV Power Query refresh pipeline.

---

## A. Power Query M-Code (Import Clean Flat CSV Directly)

1. Open Excel → **Data** → **Get Data** → **From Text/CSV** (or **From Other Sources → Blank Query → Advanced Editor**).
2. Paste this M-code (update path to your local folder):

```powerquery
let
    Source = Csv.Document(
        File.Contents("C:\path\to\return anamoly\data\processed\fact_orders.csv"),
        [Delimiter=",", Columns=17, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_date", type date},
        {"delivery_date", type date},
        {"quantity", Int64.Type},
        {"unit_price_inr", type number},
        {"order_line_value_inr", type number},
        {"is_repeat_customer_order", Int64.Type}
    }),
    FilteredDelivered = Table.SelectRows(ChangedTypes, each ([order_status] = "Delivered")),
    AddedYearMonth = Table.AddColumn(FilteredDelivered, "YearMonth", each Date.ToText([order_date], "yyyy-MM"), type text)
in
    AddedYearMonth
```

*(For full star-schema joins, connect Excel to `data/processed/myntra_returns.db` via the SQLite ODBC driver and select `vw_order_returns_flat`.)*

---

## B. Recommended Interactive PivotTables (Built from `tbl_OrdersReturns` on `Raw Data`)

Click anywhere inside `Raw Data` → **Insert** → **PivotTable** → **New Worksheet** (check *"Add this data to the Data Model"* for Distinct Order Count!).

1. **Pivot 1 — Brand × Month Return Heatmap**
   - Rows: `brand_name` | Columns: `year_month` | Values: Sum of `completed_returned_qty` / Sum of `ordered_qty` (Calculated Field: `=completed_returned_qty / ordered_qty`)
   - Filter: `order_status = Delivered`
   - Slicer: `category_name`, `payment_group`
2. **Pivot 2 — Category × Return Reason Matrix**
   - Rows: `category_name` | Columns: `reason_group` | Values: Sum of `returned_qty` (Show Values As → **% of Row Total**)
   - Filter: `order_status = Delivered`, `has_return_request = 1`
3. **Pivot 3 — Hub / City Return & Transit Damage Drill-Down**
   - Rows: `region` → `city` → `pincode` | Columns: `year_month` | Values: Sum of `returned_qty`
   - Filter: `reason_group = Damaged in Transit` (immediately surfaces Jaipur & Lucknow May–Jun 2025!)
4. **PivotChart Pairing:** Add a **Combo Chart** (Clustered Column for Delivered Units + Line on Secondary Axis for Return Rate %) tied to a **Timeline Slicer** on `order_date`.
