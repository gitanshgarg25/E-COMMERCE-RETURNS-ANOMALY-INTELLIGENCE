"""
06_build_excel_workbook.py
Priority 2 (Excel): Builds a professional, 10-sheet, formula-driven Business Analyst
Excel workbook (excel/Myntra_Returns_Anomaly_Intelligence.xlsx).

All analytical KPIs, brand tables, category tables, return-reason breakdowns,
payment comparisons, and dynamic anomaly flags are computed via LIVE EXCEL FORMULAS
referencing the cleaned transaction-level 'Raw Data' sheet — so Excel matches SQL 100%.

Note on XLOOKUP: openpyxl writes modern Excel 365 dynamic functions as '_xlfn.XLOOKUP(...)'.
Microsoft Excel 365 / 2021 displays this cleanly as '=XLOOKUP(...)'. We also demonstrate
INDEX/MATCH and VLOOKUP cleanly for interview & compatibility coverage.
"""
import sqlite3
from pathlib import Path
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "processed" / "myntra_returns.db"
OUT_SQL = ROOT / "data" / "processed" / "sql_outputs"
EXCEL_DIR = ROOT / "excel"
EXCEL_DIR.mkdir(parents=True, exist_ok=True)
OUT_XLSX = EXCEL_DIR / "Myntra_Returns_Anomaly_Intelligence.xlsx"

# --- Styling Palette (Restrained Corporate Navy/Slate + Muted Status Accents) ---
NAVY = "1B365D"
SLATE = "3B5B84"
ICE = "F1F5F9"
WHITE = "FFFFFF"
BORDER_COLOR = "CBD5E1"
CRIT_BG, CRIT_FG = "FEE2E2", "991B1B"
WARN_BG, WARN_FG = "FEF3C7", "92400E"
OK_BG, OK_FG = "DCFCE7", "166534"
INPUT_BG = "EFF6FF"

THIN = Side(border_style="thin", color=BORDER_COLOR)
BORDER_ALL = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
BORDER_BOTTOM_NAVY = Border(bottom=Side(border_style="medium", color=NAVY))

FONT_TITLE = Font(name="Calibri", size=15, bold=True, color=WHITE)
FONT_SUBTITLE = Font(name="Calibri", size=9.5, italic=True, color="E2E8F0")
FONT_SEC = Font(name="Calibri", size=11, bold=True, color=NAVY)
FONT_HDR = Font(name="Calibri", size=10, bold=True, color=WHITE)
FONT_DATA = Font(name="Calibri", size=9.5, color="1E293B")
FONT_BOLD = Font(name="Calibri", size=9.5, bold=True, color="0F172A")
FONT_KPI_VAL = Font(name="Calibri", size=16, bold=True, color=NAVY)
FONT_KPI_LBL = Font(name="Calibri", size=8.5, bold=True, color="475569")
FONT_INPUT = Font(name="Calibri", size=10, bold=True, color="1D4ED8")

FILL_NAVY = PatternFill("solid", fgColor=NAVY)
FILL_SLATE = PatternFill("solid", fgColor=SLATE)
FILL_ICE = PatternFill("solid", fgColor=ICE)
FILL_WHITE = PatternFill("solid", fgColor=WHITE)
FILL_INPUT = PatternFill("solid", fgColor=INPUT_BG)
FILL_CRIT = PatternFill("solid", fgColor=CRIT_BG)
FILL_WARN = PatternFill("solid", fgColor=WARN_BG)
FILL_OK = PatternFill("solid", fgColor=OK_BG)


def add_banner(ws, max_col: int, title: str, subtitle: str):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(1, 1, title)
    c2 = ws.cell(2, 1, subtitle)
    c1.font, c2.font = FONT_TITLE, FONT_SUBTITLE
    c1.fill, c2.fill = FILL_NAVY, FILL_SLATE
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 18
    for col in range(1, max_col + 1):
        ws.cell(1, col).fill = FILL_NAVY
        ws.cell(2, col).fill = FILL_SLATE
    ws.views.sheetView[0].showGridLines = False


def style_header_row(ws, row: int, headers: list, start_col: int = 1):
    ws.row_dimensions[row].height = 26
    for i, h in enumerate(headers):
        c = ws.cell(row, start_col + i, h)
        c.font = FONT_HDR
        c.fill = FILL_NAVY
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER_ALL


def set_col_widths(ws, widths: dict):
    for col_idx, w in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = w


def setup_print(ws, landscape=True):
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def main():
    print("Loading cleaned dataset from SQLite...")
    conn = sqlite3.connect(DB_PATH)
    raw_df = pd.read_sql_query("""
        SELECT
            order_line_id, order_id, customer_id, sku_code, brand_name,
            category_name, sub_category, city, region, city_tier,
            order_date, year_month, iso_week, order_status,
            payment_group, payment_method, customer_order_type,
            ordered_qty, unit_price_inr, order_line_value_inr,
            has_return_request, is_completed_return, completed_returned_qty,
            returned_qty, return_status, reason_group, refund_amount_inr,
            reverse_logistics_cost_inr, days_to_return
        FROM vw_order_returns_flat
        ORDER BY order_date, order_line_id
    """, conn)
    q05_brands = pd.read_sql_query("""
        SELECT brand_name, brand_tier, SUM(ordered_qty) AS del_units
        FROM vw_order_returns_flat
        WHERE order_status = 'Delivered'
        GROUP BY brand_name, brand_tier
        HAVING SUM(ordered_qty) >= 200
        ORDER BY del_units DESC
        LIMIT 30
    """, conn)
    cat_list = pd.read_sql_query("""
        SELECT category_name, COUNT(DISTINCT sku_code) AS skus
        FROM Dim_Product GROUP BY category_name ORDER BY category_name
    """, conn)
    cohort_df = pd.read_csv(OUT_SQL / "Q15.csv")
    bc_flagged = pd.read_csv(OUT_SQL / "anomaly_brand_category_flagged.csv")
    bm_all = pd.read_csv(OUT_SQL / "anomaly_brand_monthly.csv")
    city_anom = pd.read_csv(OUT_SQL / "anomaly_city_monthly.csv")
    q01 = pd.read_csv(OUT_SQL / "Q01.csv").iloc[0]
    q20 = pd.read_csv(OUT_SQL / "Q20.csv")
    q21 = pd.read_csv(OUT_SQL / "Q21.csv")
    conn.close()

    n_raw = len(raw_df)
    last_raw_row = n_raw + 1  # Header at row 1 (clean Excel Table for Power Query & PivotTables!)

    wb = Workbook()
    # Create all 10 sheets in exact required order
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_raw = wb.create_sheet("Raw Data")
    ws_brand = wb.create_sheet("Brand Performance")
    ws_cat = wb.create_sheet("Category Analysis")
    ws_reason = wb.create_sheet("Return Reason Analysis")
    ws_cohort = wb.create_sheet("Customer Cohort Analysis")
    ws_pay = wb.create_sheet("Payment Analysis")
    ws_anom = wb.create_sheet("Anomaly Monitoring")
    ws_rc = wb.create_sheet("Root-Cause Analysis")
    ws_trk = wb.create_sheet("Brand Action Tracker")

    # ========================================================================
    # SHEET 2: Raw Data (All 62,937 clean rows + lightweight Excel helper formulas)
    # ========================================================================
    print(f"Writing Sheet 2: Raw Data ({n_raw:,} rows)...")
    raw_headers = list(raw_df.columns) + ["Order_Month_Text", "Is_Delivered_And_Returned", "Net_Line_Revenue_INR"]
    ws_raw.append(raw_headers)
    # Style header row
    for c_idx in range(1, len(raw_headers) + 1):
        cell = ws_raw.cell(1, c_idx)
        cell.font = FONT_HDR
        cell.fill = FILL_NAVY
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Append data tuples rapidly
    for row_idx, tup in enumerate(raw_df.itertuples(index=False, name=None), start=2):
        # Add clean formula helpers ONLY on last 3 columns for fast Excel recalc + formula transparency!
        # K = order_date, N = order_status, V = is_completed_return, T = order_line_value_inr, AA = refund_amount_inr
        f_month = f'=TEXT(DATE(VALUE(LEFT(K{row_idx},4)),VALUE(MID(K{row_idx},6,2)),VALUE(RIGHT(K{row_idx},2))),"mmm-yy")'
        f_flag = f'=IF(AND(N{row_idx}="Delivered",V{row_idx}=1),"Yes","No")'
        f_net = f'=IF(N{row_idx}="Delivered",T{row_idx}-AA{row_idx},0)'
        ws_raw.append(list(tup) + [f_month, f_flag, f_net])

    tbl_raw = Table(displayName="tbl_OrdersReturns", ref=f"A1:{get_column_letter(len(raw_headers))}{last_raw_row}")
    tbl_raw.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws_raw.add_table(tbl_raw)
    ws_raw.freeze_panes = "A2"
    set_col_widths(ws_raw, {
        1: 12, 2: 12, 3: 12, 4: 15, 5: 17, 6: 20, 7: 20, 8: 13, 9: 9, 10: 9,
        11: 12, 12: 10, 13: 9, 14: 11, 15: 12, 16: 17, 17: 12, 18: 10, 19: 12,
        20: 14, 21: 11, 22: 11, 23: 13, 24: 11, 25: 13, 26: 18, 27: 14, 28: 14,
        29: 11, 30: 13, 31: 16, 32: 15
    })

    # Shortcut column range references on 'Raw Data' (zero full-column slowness!)
    R_BRAND = f"'Raw Data'!$E$2:$E${last_raw_row}"
    R_CAT   = f"'Raw Data'!$F$2:$F${last_raw_row}"
    R_STATUS= f"'Raw Data'!$N$2:$N${last_raw_row}"
    R_PGRP  = f"'Raw Data'!$O$2:$O${last_raw_row}"
    R_PMETH = f"'Raw Data'!$P$2:$P${last_raw_row}"
    R_CTYPE = f"'Raw Data'!$Q$2:$Q${last_raw_row}"
    R_OQTY  = f"'Raw Data'!$R$2:$R${last_raw_row}"
    R_VAL   = f"'Raw Data'!$T$2:$T${last_raw_row}"
    R_REQ   = f"'Raw Data'!$U$2:$U${last_raw_row}"
    R_RET   = f"'Raw Data'!$V$2:$V${last_raw_row}"
    R_RQTY  = f"'Raw Data'!$W$2:$W${last_raw_row}"
    R_REASON= f"'Raw Data'!$Z$2:$Z${last_raw_row}"
    R_REF   = f"'Raw Data'!$AA$2:$AA${last_raw_row}"
    R_REV   = f"'Raw Data'!$AB$2:$AB${last_raw_row}"
    R_DAYS  = f"'Raw Data'!$AC$2:$AC${last_raw_row}"
    R_ALLRQ = f"'Raw Data'!$X$2:$X${last_raw_row}"

    # Pre-compute reference brand baselines (non-spike months) cleanly for Brand Performance lookup column
    brand_base_map = bm_all.groupby("brand_name")["brand_baseline_median_pct"].median().div(100.0).to_dict()

    # ========================================================================
    # SHEET 3: Brand Performance (Top 30 Brands, live SUMIFS/COUNTIFS/RANK/IF/XLOOKUP)
    # ========================================================================
    print("Writing Sheet 3: Brand Performance...")
    add_banner(ws_brand, 14, "BRAND RETURN PERFORMANCE & BASELINE COMPARISON",
               "Volume-qualified top 30 brands (≥ 200 delivered units) | All volumes, rates, ranks & variances driven by live Excel formulas referencing 'Raw Data'")
    bp_headers = [
        "Brand Name", "Tier", "Delivered Lines", "Delivered Units", "Returned Units",
        "Return Rate (%)", "Platform Avg (%)", "Diff vs Plat (pp)",
        "Brand Baseline (%)", "Diff vs Base (pp)", "Return Rate Rank",
        "Size/Fit Rate (%)", "Refund Impact (INR)", "Performance Signal"
    ]
    style_header_row(ws_brand, 4, bp_headers)

    for i, brow in q05_brands.iterrows():
        r = 5 + i
        bname = brow["brand_name"]
        ws_brand.cell(r, 1, bname)
        ws_brand.cell(r, 2, brow["brand_tier"])
        ws_brand.cell(r, 3, f'=COUNTIFS({R_BRAND},A{r},{R_STATUS},"Delivered")')
        ws_brand.cell(r, 4, f'=SUMIFS({R_OQTY},{R_BRAND},A{r},{R_STATUS},"Delivered")')
        ws_brand.cell(r, 5, f'=SUMIFS({R_RQTY},{R_BRAND},A{r},{R_STATUS},"Delivered")')
        ws_brand.cell(r, 6, f'=IFERROR(E{r}/D{r},0)')
        ws_brand.cell(r, 7, "='Executive Summary'!$C$9")
        ws_brand.cell(r, 8, f'=(F{r}-G{r})*100')
        # Reference median baseline from Anomaly Monitoring lookup table (via IFERROR + XLOOKUP!)
        b_base_val = round(brand_base_map.get(bname, 0.20), 4)
        ws_brand.cell(r, 9, f'=IFERROR(_xlfn.XLOOKUP(A{r},$P$5:$P$34,$Q$5:$Q$34),{b_base_val})')
        ws_brand.cell(r, 10, f'=(F{r}-I{r})*100')
        ws_brand.cell(r, 11, f'=IF(D{r}>=200,RANK(F{r},$F$5:$F$34,0),"Low Vol")')
        ws_brand.cell(r, 12, f'=IFERROR(SUMIFS({R_ALLRQ},{R_BRAND},A{r},{R_STATUS},"Delivered",{R_REASON},"Size/Fit")/D{r},0)')
        ws_brand.cell(r, 13, f'=SUMIFS({R_REF},{R_BRAND},A{r},{R_STATUS},"Delivered")')
        ws_brand.cell(r, 14, f'=IF(AND(D{r}>=200,J{r}>=2),"Above Baseline",IF(AND(D{r}>=200,H{r}>=2),"Watch vs Plat","Normal"))')
        for c in range(1, 15):
            cell = ws_brand.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        ws_brand.cell(r, 3).number_format = "#,##0"
        ws_brand.cell(r, 4).number_format = "#,##0"
        ws_brand.cell(r, 5).number_format = "#,##0"
        ws_brand.cell(r, 6).number_format = "0.00%"
        ws_brand.cell(r, 7).number_format = "0.00%"
        ws_brand.cell(r, 8).number_format = '+0.00;-0.00;0.00'
        ws_brand.cell(r, 9).number_format = "0.00%"
        ws_brand.cell(r, 10).number_format = '+0.00;-0.00;0.00'
        ws_brand.cell(r, 11).number_format = "0"
        ws_brand.cell(r, 12).number_format = "0.00%"
        ws_brand.cell(r, 13).number_format = "₹#,##0"

    # Lookup Reference Block (Cols P:Q) for transparent XLOOKUP / VLOOKUP / INDEX-MATCH demo
    ws_brand.cell(4, 16, "Lookup_Brand").font = FONT_HDR
    ws_brand.cell(4, 16).fill = FILL_SLATE
    ws_brand.cell(4, 17, "Hist_Median_Base").font = FONT_HDR
    ws_brand.cell(4, 17).fill = FILL_SLATE
    for i, brow in q05_brands.iterrows():
        r = 5 + i
        ws_brand.cell(r, 16, brow["brand_name"]).font = FONT_DATA
        c_val = ws_brand.cell(r, 17, round(brand_base_map.get(brow["brand_name"], 0.20), 4))
        c_val.font = FONT_DATA
        c_val.number_format = "0.00%"

    # Conditional formatting on Return Rate & Signal
    ws_brand.conditional_formatting.add("F5:F34", ColorScaleRule(start_type="percentile", start_value=10, start_color="DCFCE7", mid_type="percentile", mid_value=50, mid_color="FEF3C7", end_type="percentile", end_value=90, end_color="FEE2E2"))
    ws_brand.conditional_formatting.add("N5:N34", CellIsRule(operator="equal", formula=['"Above Baseline"'], fill=FILL_CRIT, font=Font(color=CRIT_FG, bold=True)))
    ws_brand.conditional_formatting.add("N5:N34", CellIsRule(operator="equal", formula=['"Watch vs Plat"'], fill=FILL_WARN, font=Font(color=WARN_FG, bold=True)))
    ws_brand.conditional_formatting.add("N5:N34", CellIsRule(operator="equal", formula=['"Normal"'], fill=FILL_OK, font=Font(color=OK_FG)))
    ws_brand.freeze_panes = "B5"
    set_col_widths(ws_brand, {1: 19, 2: 12, 3: 14, 4: 14, 5: 14, 6: 13, 7: 13, 8: 14, 9: 15, 10: 14, 11: 13, 12: 14, 13: 17, 14: 16, 15: 3, 16: 18, 17: 16})
    setup_print(ws_brand)

    # ========================================================================
    # SHEET 4: Category Analysis
    # ========================================================================
    print("Writing Sheet 4: Category Analysis...")
    add_banner(ws_cat, 10, "CATEGORY RETURN ANALYSIS & PARETO CONTRIBUTION",
               "Compares each category's share of delivered units vs. share of completed returns (Contribution Index > 1.0 = disproportionately high returns)")
    cat_headers = [
        "Category Name", "Catalog SKUs", "Delivered Units", "Returned Units",
        "Return Rate (%)", "Share of Units (%)", "Share of Returns (%)",
        "Contribution Index", "Refund Impact (INR)", "Reverse Logistics (INR)"
    ]
    style_header_row(ws_cat, 4, cat_headers)
    for i, crow in cat_list.iterrows():
        r = 5 + i
        ws_cat.cell(r, 1, crow["category_name"])
        ws_cat.cell(r, 2, int(crow["skus"]))
        ws_cat.cell(r, 3, f'=SUMIFS({R_OQTY},{R_CAT},A{r},{R_STATUS},"Delivered")')
        ws_cat.cell(r, 4, f'=SUMIFS({R_RQTY},{R_CAT},A{r},{R_STATUS},"Delivered")')
        ws_cat.cell(r, 5, f'=IFERROR(D{r}/C{r},0)')
        ws_cat.cell(r, 6, f'=IFERROR(C{r}/SUM($C$5:$C$11),0)')
        ws_cat.cell(r, 7, f'=IFERROR(D{r}/SUM($D$5:$D$11),0)')
        ws_cat.cell(r, 8, f'=IFERROR(G{r}/F{r},0)')
        ws_cat.cell(r, 9, f'=SUMIFS({R_REF},{R_CAT},A{r},{R_STATUS},"Delivered")')
        ws_cat.cell(r, 10, f'=SUMIFS({R_REV},{R_CAT},A{r},{R_STATUS},"Delivered")')
        for c in range(1, 11):
            cell = ws_cat.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        for col_c in (2, 3, 4):
            ws_cat.cell(r, col_c).number_format = "#,##0"
        for col_c in (5, 6, 7):
            ws_cat.cell(r, col_c).number_format = "0.00%"
        ws_cat.cell(r, 8).number_format = "0.00"
        ws_cat.cell(r, 9).number_format = "₹#,##0"
        ws_cat.cell(r, 10).number_format = "₹#,##0"

    # Total Row
    ws_cat.cell(12, 1, "TOTAL / PLATFORM").font = FONT_BOLD
    ws_cat.cell(12, 2, "=SUM(B5:B11)")
    ws_cat.cell(12, 3, "=SUM(C5:C11)")
    ws_cat.cell(12, 4, "=SUM(D5:D11)")
    ws_cat.cell(12, 5, "=IFERROR(D12/C12,0)")
    ws_cat.cell(12, 6, "=SUM(F5:F11)")
    ws_cat.cell(12, 7, "=SUM(G5:G11)")
    ws_cat.cell(12, 8, "=IFERROR(G12/F12,0)")
    ws_cat.cell(12, 9, "=SUM(I5:I11)")
    ws_cat.cell(12, 10, "=SUM(J5:J11)")
    for c in range(1, 11):
        cell = ws_cat.cell(12, c)
        cell.font = FONT_BOLD
        cell.fill = FILL_ICE
        cell.border = BORDER_BOTTOM_NAVY
    for col_c in (2, 3, 4): ws_cat.cell(12, col_c).number_format = "#,##0"
    for col_c in (5, 6, 7): ws_cat.cell(12, col_c).number_format = "0.00%"
    ws_cat.cell(12, 8).number_format = "0.00"
    ws_cat.cell(12, 9).number_format = "₹#,##0"
    ws_cat.cell(12, 10).number_format = "₹#,##0"

    ws_cat.conditional_formatting.add("H5:H11", CellIsRule(operator="greaterThan", formula=["1.04"], fill=FILL_CRIT, font=Font(color=CRIT_FG, bold=True)))
    ws_cat.conditional_formatting.add("D5:D11", DataBarRule(start_type="num", start_value=0, end_type="max", color="4A6FA5"))

    ch_cat = BarChart()
    ch_cat.type = "col"
    ch_cat.title = "Returned Units by Category (2025)"
    ch_cat.y_axis.title = "Returned Units"
    ch_cat.add_data(Reference(ws_cat, min_col=4, min_row=4, max_row=11), titles_from_data=True)
    ch_cat.set_categories(Reference(ws_cat, min_col=1, min_row=5, max_row=11))
    ch_cat.series[0].graphicalProperties.solidFill = NAVY
    ch_cat.legend = None
    ch_cat.width, ch_cat.height = 19, 10
    ws_cat.add_chart(ch_cat, "A14")
    set_col_widths(ws_cat, {1: 22, 2: 12, 3: 15, 4: 15, 5: 14, 6: 16, 7: 17, 8: 17, 9: 18, 10: 19})
    setup_print(ws_cat)

    # ========================================================================
    # SHEET 5: Return Reason Analysis (+ Interactive Brand Dropdown!)
    # ========================================================================
    print("Writing Sheet 5: Return Reason Analysis...")
    add_banner(ws_reason, 8, "RETURN REASON ANALYSIS & INTERACTIVE BRAND FILTER",
               "Separates 'Share of Returns' (among returned units) from 'Return-Rate Contribution' (% of delivered units) — use dropdown in cell B4 to filter by brand")
    ws_reason.cell(4, 1, "Select Brand Filter:").font = FONT_BOLD
    b_sel = ws_reason.cell(4, 2, "ALL BRANDS")
    b_sel.font = FONT_INPUT
    b_sel.fill = FILL_INPUT
    b_sel.border = BORDER_ALL

    # Build dropdown validation list in col K (hidden helper list)
    ws_reason.cell(1, 11, "ALL BRANDS")
    for idx_b, bn in enumerate(q05_brands["brand_name"].tolist(), start=2):
        ws_reason.cell(idx_b, 11, bn)
    dv_brand = DataValidation(type="list", formula1="=$K$1:$K$31", allow_blank=False)
    ws_reason.add_data_validation(dv_brand)
    dv_brand.add(b_sel)

    ws_reason.cell(4, 4, "Delivered Units (Selected):").font = FONT_BOLD
    c_del = ws_reason.cell(4, 5, f'=IF($B$4="ALL BRANDS",SUMIFS({R_OQTY},{R_STATUS},"Delivered"),SUMIFS({R_OQTY},{R_BRAND},$B$4,{R_STATUS},"Delivered"))')
    c_del.font = FONT_BOLD
    c_del.number_format = "#,##0"

    reasons = ["Size/Fit", "Changed Mind", "Quality/Defect", "Image Mismatch", "Late Delivery", "Wrong Product", "Damaged in Transit"]
    style_header_row(ws_reason, 6, [
        "Return Reason", "Requests", "Returned Units", "Share of Returns (%)",
        "Rate Contribution (%)", "Refund Impact (INR)", "Reverse Logistics (INR)", "Avg Days to Return"
    ])
    for i, rsn in enumerate(reasons):
        r = 7 + i
        ws_reason.cell(r, 1, rsn)
        ws_reason.cell(r, 2, f'=IF($B$4="ALL BRANDS",COUNTIFS({R_REASON},A{r},{R_STATUS},"Delivered"),COUNTIFS({R_REASON},A{r},{R_BRAND},$B$4,{R_STATUS},"Delivered"))')
        ws_reason.cell(r, 3, f'=IF($B$4="ALL BRANDS",SUMIFS({R_ALLRQ},{R_REASON},A{r},{R_STATUS},"Delivered"),SUMIFS({R_ALLRQ},{R_REASON},A{r},{R_BRAND},$B$4,{R_STATUS},"Delivered"))')
        ws_reason.cell(r, 4, f'=IFERROR(C{r}/SUM($C$7:$C$13),0)')
        ws_reason.cell(r, 5, f'=IFERROR(C{r}/$E$4,0)')
        ws_reason.cell(r, 6, f'=IF($B$4="ALL BRANDS",SUMIFS({R_REF},{R_REASON},A{r},{R_STATUS},"Delivered"),SUMIFS({R_REF},{R_REASON},A{r},{R_BRAND},$B$4,{R_STATUS},"Delivered"))')
        ws_reason.cell(r, 7, f'=IF($B$4="ALL BRANDS",SUMIFS({R_REV},{R_REASON},A{r},{R_STATUS},"Delivered"),SUMIFS({R_REV},{R_REASON},A{r},{R_BRAND},$B$4,{R_STATUS},"Delivered"))')
        ws_reason.cell(r, 8, f'=IFERROR(IF($B$4="ALL BRANDS",AVERAGEIFS({R_DAYS},{R_REASON},A{r},{R_STATUS},"Delivered"),AVERAGEIFS({R_DAYS},{R_REASON},A{r},{R_BRAND},$B$4,{R_STATUS},"Delivered")),0)')
        for c in range(1, 9):
            cell = ws_reason.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        ws_reason.cell(r, 2).number_format = "#,##0"
        ws_reason.cell(r, 3).number_format = "#,##0"
        ws_reason.cell(r, 4).number_format = "0.00%"
        ws_reason.cell(r, 5).number_format = "0.00%"
        ws_reason.cell(r, 6).number_format = "₹#,##0"
        ws_reason.cell(r, 7).number_format = "₹#,##0"
        ws_reason.cell(r, 8).number_format = "0.00"

    ws_reason.cell(14, 1, "TOTAL").font = FONT_BOLD
    for c_idx in (2, 3, 4, 5, 6, 7):
        col_l = get_column_letter(c_idx)
        ws_reason.cell(14, c_idx, f"=SUM({col_l}7:{col_l}13)")
    ws_reason.cell(14, 8, "=IFERROR(AVERAGE(H7:H13),0)")
    for c in range(1, 9):
        cell = ws_reason.cell(14, c)
        cell.font = FONT_BOLD
        cell.fill = FILL_ICE
        cell.border = BORDER_BOTTOM_NAVY
    ws_reason.cell(14, 2).number_format = "#,##0"
    ws_reason.cell(14, 3).number_format = "#,##0"
    ws_reason.cell(14, 4).number_format = "0.00%"
    ws_reason.cell(14, 5).number_format = "0.00%"
    ws_reason.cell(14, 6).number_format = "₹#,##0"
    ws_reason.cell(14, 7).number_format = "₹#,##0"
    ws_reason.cell(14, 8).number_format = "0.00"

    ch_rsn = BarChart()
    ch_rsn.type = "bar"
    ch_rsn.title = "Return Units by Reason Group"
    ch_rsn.add_data(Reference(ws_reason, min_col=3, min_row=6, max_row=13), titles_from_data=True)
    ch_rsn.set_categories(Reference(ws_reason, min_col=1, min_row=7, max_row=13))
    ch_rsn.series[0].graphicalProperties.solidFill = "D9534F"
    ch_rsn.legend = None
    ch_rsn.width, ch_rsn.height = 18, 9.5
    ws_reason.add_chart(ch_rsn, "A16")
    ws_reason.column_dimensions["K"].hidden = True
    set_col_widths(ws_reason, {1: 21, 2: 14, 3: 15, 4: 18, 5: 19, 6: 18, 7: 19, 8: 16})
    setup_print(ws_reason)

    # ========================================================================
    # SHEET 6: Customer Cohort Analysis (New vs Repeat + Return-Frequency Cohorts)
    # ========================================================================
    print("Writing Sheet 6: Customer Cohort Analysis...")
    add_banner(ws_cohort, 8, "CUSTOMER COHORT ANALYSIS (NEUTRAL ANALYTICAL TERMINOLOGY)",
               "Compares New vs. Repeat customer orders (live SUMIFS) and multi-order return-frequency cohorts (≥ 3 delivered orders, sourced from SQL Q15)")

    ws_cohort.cell(4, 1, "A. New vs. Repeat Order Behavior (Live Excel Formulas on 'Raw Data')").font = FONT_SEC
    style_header_row(ws_cohort, 5, [
        "Order Type", "Delivered Lines", "Delivered Units", "Returned Units",
        "Unit Return Rate (%)", "Avg Line Value (INR)", "COD Share (%)", "Size/Fit Rate (%)"
    ])
    for i, ctype in enumerate(["New", "Repeat"]):
        r = 6 + i
        ws_cohort.cell(r, 1, ctype)
        ws_cohort.cell(r, 2, f'=COUNTIFS({R_CTYPE},A{r},{R_STATUS},"Delivered")')
        ws_cohort.cell(r, 3, f'=SUMIFS({R_OQTY},{R_CTYPE},A{r},{R_STATUS},"Delivered")')
        ws_cohort.cell(r, 4, f'=SUMIFS({R_RQTY},{R_CTYPE},A{r},{R_STATUS},"Delivered")')
        ws_cohort.cell(r, 5, f'=IFERROR(D{r}/C{r},0)')
        ws_cohort.cell(r, 6, f'=IFERROR(AVERAGEIFS({R_VAL},{R_CTYPE},A{r},{R_STATUS},"Delivered"),0)')
        ws_cohort.cell(r, 7, f'=IFERROR(COUNTIFS({R_CTYPE},A{r},{R_PGRP},"COD",{R_STATUS},"Delivered")/B{r},0)')
        ws_cohort.cell(r, 8, f'=IFERROR(SUMIFS({R_ALLRQ},{R_CTYPE},A{r},{R_REASON},"Size/Fit",{R_STATUS},"Delivered")/C{r},0)')
        for c in range(1, 9):
            cell = ws_cohort.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        for col_c in (2, 3, 4): ws_cohort.cell(r, col_c).number_format = "#,##0"
        ws_cohort.cell(r, 5).number_format = "0.00%"
        ws_cohort.cell(r, 6).number_format = "₹#,##0"
        ws_cohort.cell(r, 7).number_format = "0.00%"
        ws_cohort.cell(r, 8).number_format = "0.00%"

    ws_cohort.cell(10, 1, "B. Customer Return-Frequency Cohorts (Customers with ≥ 3 Delivered Orders — SQL Q15)").font = FONT_SEC
    style_header_row(ws_cohort, 11, [
        "Return Cohort", "Customers", "% of Cohort Base", "Avg Orders/Cust",
        "Delivered Units", "Returned Units", "Return Rate (%)", "COD Share (%)"
    ])
    for i, crow in cohort_df.iterrows():
        r = 12 + i
        ws_cohort.cell(r, 1, crow["return_cohort"])
        ws_cohort.cell(r, 2, int(crow["customer_count"]))
        ws_cohort.cell(r, 3, f'=IFERROR(B{r}/SUM($B$12:$B$15),0)')
        ws_cohort.cell(r, 4, float(crow["avg_orders_per_customer"]))
        ws_cohort.cell(r, 5, int(crow["total_delivered_units"]))
        ws_cohort.cell(r, 6, int(crow["total_returned_units"]))
        ws_cohort.cell(r, 7, f'=IFERROR(F{r}/E{r},0)')
        ws_cohort.cell(r, 8, float(crow["cod_share_pct"]) / 100.0)
        for c in range(1, 9):
            cell = ws_cohort.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        ws_cohort.cell(r, 2).number_format = "#,##0"
        ws_cohort.cell(r, 3).number_format = "0.00%"
        ws_cohort.cell(r, 4).number_format = "0.00"
        ws_cohort.cell(r, 5).number_format = "#,##0"
        ws_cohort.cell(r, 6).number_format = "#,##0"
        ws_cohort.cell(r, 7).number_format = "0.00%"
        ws_cohort.cell(r, 8).number_format = "0.00%"

    ws_cohort.merge_cells("A17:H18")
    note_c = ws_cohort.cell(17, 1, "Analytical Ethics Note: High-return cohorts (>50%) are flagged strictly using neutral behavioral terminology for size-fit guidance and UX review — never labeled 'fraudulent' based solely on return percentage. First-order cohort metrics in 2025 are also subject to left-censoring (fewer 'New' orders late in the year).")
    note_c.font = Font(name="Calibri", size=9, italic=True, color="475569")
    note_c.fill = FILL_ICE
    note_c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    set_col_widths(ws_cohort, {1: 26, 2: 14, 3: 16, 4: 15, 5: 16, 6: 16, 7: 15, 8: 15})
    setup_print(ws_cohort)

    # ========================================================================
    # SHEET 7: Payment Analysis (COD vs Prepaid & Sub-Methods)
    # ========================================================================
    print("Writing Sheet 7: Payment Analysis...")
    add_banner(ws_pay, 9, "PAYMENT METHOD ANALYSIS: COD VS. PREPAID",
               "Compares RTO %, post-delivery unit return rate, average line value, and reverse-logistics cost using live SUMIFS/COUNTIFS/AVERAGEIFS")
    ws_pay.cell(4, 1, "A. Payment Group Summary (COD vs. Prepaid)").font = FONT_SEC
    style_header_row(ws_pay, 5, [
        "Payment Group", "Total Lines", "RTO Lines", "RTO Rate (%)",
        "Delivered Units", "Returned Units", "Return Rate (%)", "Avg Del. Line Value", "Reverse Logistics (INR)"
    ])
    for i, pg in enumerate(["COD", "Prepaid"]):
        r = 6 + i
        ws_pay.cell(r, 1, pg)
        ws_pay.cell(r, 2, f'=COUNTIF({R_PGRP},A{r})')
        ws_pay.cell(r, 3, f'=COUNTIFS({R_PGRP},A{r},{R_STATUS},"RTO")')
        ws_pay.cell(r, 4, f'=IFERROR(C{r}/B{r},0)')
        ws_pay.cell(r, 5, f'=SUMIFS({R_OQTY},{R_PGRP},A{r},{R_STATUS},"Delivered")')
        ws_pay.cell(r, 6, f'=SUMIFS({R_RQTY},{R_PGRP},A{r},{R_STATUS},"Delivered")')
        ws_pay.cell(r, 7, f'=IFERROR(F{r}/E{r},0)')
        ws_pay.cell(r, 8, f'=IFERROR(AVERAGEIFS({R_VAL},{R_PGRP},A{r},{R_STATUS},"Delivered"),0)')
        ws_pay.cell(r, 9, f'=SUMIFS({R_REV},{R_PGRP},A{r},{R_STATUS},"Delivered")')
        for c in range(1, 10):
            cell = ws_pay.cell(r, c)
            cell.font = FONT_BOLD if pg == "COD" else FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_WARN if pg == "COD" else FILL_WHITE
        for col_c in (2, 3, 5, 6): ws_pay.cell(r, col_c).number_format = "#,##0"
        ws_pay.cell(r, 4).number_format = "0.00%"
        ws_pay.cell(r, 7).number_format = "0.00%"
        ws_pay.cell(r, 8).number_format = "₹#,##0"
        ws_pay.cell(r, 9).number_format = "₹#,##0"

    ws_pay.cell(9, 1, "COD vs. Prepaid Difference (pp):").font = FONT_BOLD
    ws_pay.cell(9, 4, "=(D6-D7)*100").number_format = '+0.00;-0.00;0.00'
    ws_pay.cell(9, 7, "=(G6-G7)*100").number_format = '+0.00;-0.00;0.00'

    ws_pay.cell(11, 1, "B. Detailed Payment Method Breakdown").font = FONT_SEC
    style_header_row(ws_pay, 12, [
        "Payment Method", "Total Lines", "RTO Lines", "RTO Rate (%)",
        "Delivered Units", "Returned Units", "Return Rate (%)", "Avg Del. Line Value", "Reverse Logistics (INR)"
    ])
    for i, pm in enumerate(["COD", "UPI", "Credit Card", "Debit Card", "Wallet/NetBanking"]):
        r = 13 + i
        ws_pay.cell(r, 1, pm)
        ws_pay.cell(r, 2, f'=COUNTIF({R_PMETH},A{r})')
        ws_pay.cell(r, 3, f'=COUNTIFS({R_PMETH},A{r},{R_STATUS},"RTO")')
        ws_pay.cell(r, 4, f'=IFERROR(C{r}/B{r},0)')
        ws_pay.cell(r, 5, f'=SUMIFS({R_OQTY},{R_PMETH},A{r},{R_STATUS},"Delivered")')
        ws_pay.cell(r, 6, f'=SUMIFS({R_RQTY},{R_PMETH},A{r},{R_STATUS},"Delivered")')
        ws_pay.cell(r, 7, f'=IFERROR(F{r}/E{r},0)')
        ws_pay.cell(r, 8, f'=IFERROR(AVERAGEIFS({R_VAL},{R_PMETH},A{r},{R_STATUS},"Delivered"),0)')
        ws_pay.cell(r, 9, f'=SUMIFS({R_REV},{R_PMETH},A{r},{R_STATUS},"Delivered")')
        for c in range(1, 10):
            cell = ws_pay.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        for col_c in (2, 3, 5, 6): ws_pay.cell(r, col_c).number_format = "#,##0"
        ws_pay.cell(r, 4).number_format = "0.00%"
        ws_pay.cell(r, 7).number_format = "0.00%"
        ws_pay.cell(r, 8).number_format = "₹#,##0"
        ws_pay.cell(r, 9).number_format = "₹#,##0"

    ch_pay = BarChart()
    ch_pay.type = "col"
    ch_pay.title = "Return Rate (%) by Payment Method"
    ch_pay.add_data(Reference(ws_pay, min_col=7, min_row=12, max_row=17), titles_from_data=True)
    ch_pay.set_categories(Reference(ws_pay, min_col=1, min_row=13, max_row=17))
    ch_pay.series[0].graphicalProperties.solidFill = SLATE
    ch_pay.legend = None
    ch_pay.width, ch_pay.height = 17, 9
    ws_pay.add_chart(ch_pay, "A19")
    set_col_widths(ws_pay, {1: 20, 2: 13, 3: 12, 4: 13, 5: 15, 6: 15, 7: 14, 8: 18, 9: 20})
    setup_print(ws_pay)

    # ========================================================================
    # SHEET 8: Anomaly Monitoring (Interactive Threshold Controls + Live Flags!)
    # ========================================================================
    print("Writing Sheet 8: Anomaly Monitoring...")
    add_banner(ws_anom, 12, "STATISTICAL ANOMALY MONITORING (CONFIGURABLE THRESHOLDS)",
               "Change blue input cells below (B4:B8) to dynamically re-classify Critical / High / Watch / Normal signals via live Excel IF/AND/OR formulas")

    params = [
        ("Min Delivered Units Guardrail", 25, "0"),
        ("High Flag: Min Diff vs Baseline (pp)", 6.0, "0.0"),
        ("High Flag: Min Z-Score", 2.0, "0.0"),
        ("Critical Flag: Min Diff vs Baseline (pp)", 10.0, "0.0"),
        ("Critical Flag: Min Z-Score", 2.5, "0.0"),
    ]
    for i, (lbl, val, fmt) in enumerate(params):
        rr = 4 + i
        ws_anom.cell(rr, 1, lbl).font = FONT_BOLD
        c_in = ws_anom.cell(rr, 2, val)
        c_in.font = FONT_INPUT
        c_in.fill = FILL_INPUT
        c_in.border = BORDER_ALL
        c_in.number_format = fmt
    ws_anom.cell(4, 4, "Dynamic Summary:").font = FONT_SEC
    ws_anom.cell(5, 4, "Critical Flags:").font = FONT_BOLD
    ws_anom.cell(5, 5, '=COUNTIF(K11:K60,"Critical")').font = Font(color=CRIT_FG, bold=True)
    ws_anom.cell(6, 4, "High Flags:").font = FONT_BOLD
    ws_anom.cell(6, 5, '=COUNTIF(K11:K60,"High")').font = Font(color=WARN_FG, bold=True)
    ws_anom.cell(7, 4, "Watch Flags:").font = FONT_BOLD
    ws_anom.cell(7, 5, '=COUNTIF(K11:K60,"Watch")').font = FONT_BOLD

    # Combine all Brand x Category flagged rows + representative normal rows from brand monthly so table is realistic & testable
    anom_rows = bc_flagged[["brand_name", "year_month", "delivered_units", "returned_units", "observed_rate_pct", "brand_baseline_mean_pct", "brand_baseline_std_pp", "iqr_upper_fence_pct", "main_return_reason", "est_excess_refund_inr"]].copy()
    norm_sample = bm_all[bm_all["is_flagged_anomaly"] == 0].sort_values("delivered_units", ascending=False).head(30)
    norm_sample = norm_sample[["brand_name", "year_month", "delivered_units", "returned_units", "observed_rate_pct", "brand_baseline_mean_pct", "brand_baseline_std_pp", "iqr_upper_fence_pct", "est_excess_refund_inr"]].copy()
    norm_sample["main_return_reason"] = "Baseline / Mixed"
    anom_combined = pd.concat([anom_rows, norm_sample], ignore_index=True).head(50)

    style_header_row(ws_anom, 10, [
        "Brand / Category", "Year-Month", "Delivered Units", "Returned Units",
        "Observed Rate (%)", "Hist Baseline (%)", "Diff (pp)", "Relative Δ (%)",
        "Z-Score", "Main Return Reason", "Dynamic Priority", "Est. Excess Refund (INR)"
    ])
    for i, arow in anom_combined.iterrows():
        r = 11 + i
        ws_anom.cell(r, 1, arow["brand_name"])
        ws_anom.cell(r, 2, arow["year_month"])
        ws_anom.cell(r, 3, int(arow["delivered_units"]))
        ws_anom.cell(r, 4, int(arow["returned_units"]))
        ws_anom.cell(r, 5, f'=IFERROR(D{r}/C{r},0)')
        ws_anom.cell(r, 6, float(arow["brand_baseline_mean_pct"]) / 100.0)
        ws_anom.cell(r, 7, f'=(E{r}-F{r})*100')
        ws_anom.cell(r, 8, f'=IFERROR((E{r}-F{r})/F{r},0)')
        std_val = max(float(arow["brand_baseline_std_pp"]) / 100.0, 0.005)
        ws_anom.cell(r, 9, f'=IFERROR((E{r}-F{r})/{std_val:.5f},0)')
        ws_anom.cell(r, 10, arow["main_return_reason"])
        ws_anom.cell(r, 11,
            f'=IF(C{r}<$B$4,"Low Volume",'
            f'IF(AND(G{r}>=$B$7,OR(I{r}>=$B$8,E{r}>{float(arow["iqr_upper_fence_pct"])/100.0:.4f})),"Critical",'
            f'IF(AND(G{r}>=$B$5,OR(I{r}>=$B$6,E{r}>{float(arow["iqr_upper_fence_pct"])/100.0:.4f})),"High",'
            f'IF(AND(G{r}>=4,I{r}>=1.5),"Watch","Normal"))))'
        )
        ws_anom.cell(r, 12, float(arow["est_excess_refund_inr"]))
        for c in range(1, 13):
            cell = ws_anom.cell(r, c)
            cell.font = FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
        ws_anom.cell(r, 3).number_format = "#,##0"
        ws_anom.cell(r, 4).number_format = "#,##0"
        ws_anom.cell(r, 5).number_format = "0.00%"
        ws_anom.cell(r, 6).number_format = "0.00%"
        ws_anom.cell(r, 7).number_format = '+0.00;-0.00;0.00'
        ws_anom.cell(r, 8).number_format = '+0.0%;-0.0%;0.0%'
        ws_anom.cell(r, 9).number_format = "0.00"
        ws_anom.cell(r, 12).number_format = "₹#,##0"

    ws_anom.conditional_formatting.add("K11:K60", CellIsRule(operator="equal", formula=['"Critical"'], fill=FILL_CRIT, font=Font(color=CRIT_FG, bold=True)))
    ws_anom.conditional_formatting.add("K11:K60", CellIsRule(operator="equal", formula=['"High"'], fill=FILL_WARN, font=Font(color=WARN_FG, bold=True)))
    ws_anom.conditional_formatting.add("K11:K60", CellIsRule(operator="equal", formula=['"Watch"'], fill=PatternFill("solid", fgColor="DBEAFE"), font=Font(color="1E40AF", bold=True)))
    ws_anom.conditional_formatting.add("K11:K60", CellIsRule(operator="equal", formula=['"Normal"'], fill=FILL_OK, font=Font(color=OK_FG)))
    ws_anom.freeze_panes = "C11"
    set_col_widths(ws_anom, {1: 30, 2: 12, 3: 14, 4: 13, 5: 15, 6: 15, 7: 11, 8: 13, 9: 10, 10: 18, 11: 14, 12: 19})
    setup_print(ws_anom)

    # ========================================================================
    # SHEET 9: Root-Cause Analysis (5 Detailed Evidence-Backed Cases)
    # ========================================================================
    print("Writing Sheet 9: Root-Cause Analysis...")
    add_banner(ws_rc, 8, "ROOT-CAUSE INVESTIGATION MATRIX (5 EVIDENCE-BACKED CASES)",
               "Traceable directly to SQL Q20–Q22 and Stage C anomaly monitoring | Distinguishes observed data evidence from root-cause hypotheses")
    style_header_row(ws_rc, 4, [
        "Case ID", "Affected Brand / Hub", "Window", "Baseline Rate", "Observed Rate",
        "Primary Evidence (Observed)", "Root-Cause Hypothesis (To Verify)", "Recommended Action & Priority"
    ])
    c1b = q20[(q20["case_label"].str.contains("Case 1")) & (q20["period_label"].str.contains("Baseline"))].iloc[0]
    c1w = q20[(q20["case_label"].str.contains("Case 1")) & (q20["period_label"].str.contains("Anomaly"))].iloc[0]
    c2b = q20[(q20["case_label"].str.contains("Case 2")) & (q20["period_label"].str.contains("Baseline"))].iloc[0]
    c2w = q20[(q20["case_label"].str.contains("Case 2")) & (q20["period_label"].str.contains("Anomaly"))].iloc[0]
    c3b = q20[(q20["case_label"].str.contains("Case 3")) & (q20["period_label"].str.contains("Baseline"))].iloc[0]
    c3w = q20[(q20["case_label"].str.contains("Case 3")) & (q20["period_label"].str.contains("Anomaly"))].iloc[0]
    c4b = q20[(q20["case_label"].str.contains("Case 4")) & (q20["period_label"].str.contains("Baseline"))].iloc[0]
    c4w = q20[(q20["case_label"].str.contains("Case 4")) & (q20["period_label"].str.contains("Anomaly"))].iloc[0]
    jb = q21[(q21["city"] == "Jaipur") & (q21["period_label"].str.contains("Baseline"))].iloc[0]
    jw = q21[(q21["city"] == "Jaipur") & (q21["period_label"].str.contains("Spike"))].iloc[0]

    cases_data = [
        ("CASE-01", "Tokyo Talkies | Bottomwear", "Weeks 32–40\n(Aug–Sep 2025)", c1b["return_rate_pct"]/100, c1w["return_rate_pct"]/100,
         f"Return rate +{c1w['return_rate_pct']-c1b['return_rate_pct']:.1f} pp. Size/Fit jumped {c1b['size_fit_pct']:.1f}% → {c1w['size_fit_pct']:.1f}% (COD flat: {c1b['cod_share_pct']:.1f}% vs {c1w['cod_share_pct']:.1f}%).",
         "Incorrect/outdated size chart or waist/hip measurement drift on new Bottomwear lot. Verify physical garment specs vs PDP chart.",
         "Audit size chart & add 'Runs Small' PDP badge; re-measure top SKUs. [Priority: Critical]"),
        ("CASE-02", "SASSAFRAS | Topwear", "Weeks 41–46\n(Oct–Nov 2025)", c2b["return_rate_pct"]/100, c2w["return_rate_pct"]/100,
         f"Hidden at brand rollup; caught at Brand×Category! Quality/Defect surged {c2b['quality_pct']:.1f}% → {c2w['quality_pct']:.1f}%.",
         "Production batch fabric/stitching/dye defect concentrated in Topwear SKUs; verify vendor lot IDs & QC logs.",
         "Freeze suspect vendor batch, run warehouse QC sampling, trigger vendor CAPA. [Priority: Critical]"),
        ("CASE-03", "Anouk | Ethnic Wear", "Weeks 22–28\n(Jun–Jul 2025)", c3b["return_rate_pct"]/100, c3w["return_rate_pct"]/100,
         f"Return rate +{c3w['return_rate_pct']-c3b['return_rate_pct']:.1f} pp (Z=4.69 in Jun). Image Mismatch jumped {c3b['image_mismatch_pct']:.1f}% → {c3w['image_mismatch_pct']:.1f}%.",
         "Studio lighting/color-grading mismatch or outdated catalog photos relative to shipped fabric color/print.",
         "Re-shoot affected Ethnic SKUs in neutral lighting, add unedited close-up swatch & fabric note. [Priority: Critical]"),
        ("CASE-04", "Roadster | Bottomwear", "Weeks 47–51\n(Nov–Dec 2025)", c4b["return_rate_pct"]/100, c4w["return_rate_pct"]/100,
         f"Return rate +{c4w['return_rate_pct']-c4b['return_rate_pct']:.1f} pp (Z=4.29 in Dec). Wrong Product surged {c4b['wrong_product_pct']:.1f}% → {c4w['wrong_product_pct']:.1f}%.",
         "Warehouse barcode/bin mislabeling or pick-pack mix-up during peak Winter EOSS dispatch surge.",
         "Audit FC bin mapping, enforce barcode scan-verification before packing on flagged SKUs. [Priority: Critical]"),
        ("CASE-05", "Jaipur & Lucknow Hubs\n(54 Brands Affected)", "Weeks 18–25\n(May–Jun 2025)", jb["return_rate_pct"]/100, jw["return_rate_pct"]/100,
         f"Jaipur: Damaged-in-Transit {jb['damaged_transit_rate_pct']:.2f}% → {jw['damaged_transit_rate_pct']:.2f}% ({jw['brands_affected']} brands). Multi-brand pattern rules out single brand!",
         "Regional line-haul/last-mile handling issue, rain/heat packaging degradation, or temporary courier partner issue at JAI/LKO hubs.",
         "Audit courier SLA & packaging integrity at JAI/LKO hubs; shift high-value shipments to tamper-proof mailers. [Priority: High]"),
    ]
    for i, row_vals in enumerate(cases_data):
        r = 5 + i
        ws_rc.row_dimensions[r].height = 66
        for c, val in enumerate(row_vals, start=1):
            cell = ws_rc.cell(r, c, val)
            cell.font = FONT_BOLD if c == 1 else FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws_rc.cell(r, 4).number_format = "0.00%"
        ws_rc.cell(r, 5).number_format = "0.00%"
    set_col_widths(ws_rc, {1: 11, 2: 23, 3: 15, 4: 13, 5: 13, 6: 35, 7: 34, 8: 33})
    setup_print(ws_rc)

    # ========================================================================
    # SHEET 10: Brand Action Tracker (Dropdown Validation + Post-Intervention Ready)
    # ========================================================================
    print("Writing Sheet 10: Brand Action Tracker...")
    add_banner(ws_trk, 11, "BRAND & HUB ACTION TRACKER (POST-INTERVENTION GOVERNANCE)",
               "Update Status (dropdown) and After-Intervention Return Rate when post-fix data arrives — Delta stays 'Pending' (never fabricated)")
    style_header_row(ws_trk, 4, [
        "Issue ID", "Brand / Hub", "Problem Summary", "Recommended Intervention",
        "Responsible Team", "Priority", "Status", "Target Date",
        "Before Rate (%)", "After Rate (%)", "Change (pp)"
    ])
    tracker_rows = [
        ("ISS-001", "Tokyo Talkies", "Bottomwear Size/Fit spike (+18.7 pp in W32–W40)", "Re-measure top Bottomwear SKUs; update size chart & PDP fit badge", "Catalog Quality & Sizing", "Critical", "Open", "2026-01-20", "='Root-Cause Analysis'!E5"),
        ("ISS-002", "SASSAFRAS", "Topwear Quality/Defect batch spike (+15.0 pp in W41–W46)", "Quarantine affected lot; vendor QC audit & CAPA", "Sourcing & Vendor QC", "Critical", "In Progress", "2026-01-15", "='Root-Cause Analysis'!E6"),
        ("ISS-003", "Anouk", "Ethnic Wear Image Mismatch (+18.2 pp in W22–W28)", "Re-shoot color-accurate photos & add close-up fabric swatches", "Catalog Content & Studio", "Critical", "Open", "2026-01-25", "='Root-Cause Analysis'!E7"),
        ("ISS-004", "Roadster", "Bottomwear Wrong Product spike (+20.0 pp in W47–W51)", "Audit FC bin labels; enforce scan-to-pack verification", "Fulfillment Center Ops", "Critical", "In Progress", "2026-01-12", "='Root-Cause Analysis'!E8"),
        ("ISS-005", "JAI/LKO Hubs", "Multi-brand transit damage spike (54 brands in W18–W25)", "Audit regional 3PL carrier handling; upgrade poly-mailers", "Logistics & Last-Mile", "High", "Monitoring", "2026-01-30", "='Root-Cause Analysis'!E9"),
        ("ISS-006", "Platform-Wide", "COD return rate +4.2 pp & RTO +4.0 pp vs Prepaid", "Prepaid nudge/UPI cashback pilot on high-return categories", "Payments & CX Growth", "Medium", "Open", "2026-02-15", "='Payment Analysis'!G6"),
    ]
    for i, trow in enumerate(tracker_rows):
        r = 5 + i
        ws_trk.row_dimensions[r].height = 38
        for c, val in enumerate(trow, start=1):
            cell = ws_trk.cell(r, c, val)
            cell.font = FONT_BOLD if c == 1 else FONT_DATA
            cell.border = BORDER_ALL
            cell.fill = FILL_ICE if i % 2 else FILL_WHITE
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws_trk.cell(r, 9).number_format = "0.00%"
        c_aft = ws_trk.cell(r, 10, None)
        c_aft.fill = FILL_INPUT
        c_aft.border = BORDER_ALL
        c_aft.number_format = "0.00%"
        c_chg = ws_trk.cell(r, 11, f'=IF(ISBLANK(J{r}),"Pending",(J{r}-I{r})*100)')
        c_chg.font = FONT_DATA
        c_chg.border = BORDER_ALL
        c_chg.number_format = '+0.00;-0.00;0.00'

    dv_pri = DataValidation(type="list", formula1='"Critical,High,Medium,Low"', allow_blank=False)
    dv_sta = DataValidation(type="list", formula1='"Open,In Progress,Monitoring,Blocked,Closed"', allow_blank=False)
    ws_trk.add_data_validation(dv_pri); dv_pri.add("F5:F25")
    ws_trk.add_data_validation(dv_sta); dv_sta.add("G5:G25")
    ws_trk.conditional_formatting.add("F5:F25", CellIsRule(operator="equal", formula=['"Critical"'], fill=FILL_CRIT, font=Font(color=CRIT_FG, bold=True)))
    ws_trk.conditional_formatting.add("F5:F25", CellIsRule(operator="equal", formula=['"High"'], fill=FILL_WARN, font=Font(color=WARN_FG, bold=True)))
    ws_trk.conditional_formatting.add("G5:G25", CellIsRule(operator="equal", formula=['"Closed"'], fill=FILL_OK, font=Font(color=OK_FG, bold=True)))
    ws_trk.conditional_formatting.add("G5:G25", CellIsRule(operator="equal", formula=['"In Progress"'], fill=PatternFill("solid", fgColor="DBEAFE"), font=Font(color="1E40AF", bold=True)))
    set_col_widths(ws_trk, {1: 11, 2: 16, 3: 32, 4: 34, 5: 22, 6: 11, 7: 13, 8: 13, 9: 14, 10: 14, 11: 13})
    setup_print(ws_trk)

    # ========================================================================
    # SHEET 1: Executive Summary (Dynamic Formula KPI Cards + Top Insights + Charts)
    # ========================================================================
    print("Writing Sheet 1: Executive Summary...")
    add_banner(ws_exec, 10, "E-COMMERCE RETURNS & ANOMALY INTELLIGENCE — EXECUTIVE SUMMARY",
               "Myntra CX Analytics Portfolio  |  REAL Public Myntra Catalog (3,902 SKUs, 499 Brands) + SYNTHETIC 2025 Events (Seed 42 — Demo Only)")

    # KPI Row 1 (Rows 4-6) & Row 2 (Rows 8-10)
    kpis_top = [
        (1, 2, "TOTAL ORDER LINES", f'=COUNTA(\'Raw Data\'!$A$2:$A${last_raw_row})', "#,##0"),
        (3, 4, "UNIQUE ORDERS (SQL Q01)", int(q01["total_orders"]), "#,##0"),
        (5, 6, "DELIVERED UNITS", f'=SUMIFS({R_OQTY},{R_STATUS},"Delivered")', "#,##0"),
        (7, 8, "RETURNED UNITS (COMPLETED)", f'=SUMIFS({R_RQTY},{R_STATUS},"Delivered")', "#,##0"),
        (9, 10, "GROSS DELIVERED GMV", f'=SUMIFS({R_VAL},{R_STATUS},"Delivered")', "₹#,##0"),
    ]
    for c1, c2, lbl, fml, fmt in kpis_top:
        ws_exec.merge_cells(start_row=4, start_column=c1, end_row=4, end_column=c2)
        ws_exec.merge_cells(start_row=5, start_column=c1, end_row=5, end_column=c2)
        cl, cv = ws_exec.cell(4, c1, lbl), ws_exec.cell(5, c1, fml)
        cl.font, cv.font = FONT_KPI_LBL, FONT_KPI_VAL
        cl.fill, cv.fill = FILL_ICE, FILL_ICE
        cl.alignment = Alignment(horizontal="center", vertical="bottom")
        cv.alignment = Alignment(horizontal="center", vertical="center")
        cv.number_format = fmt
        for cc in range(c1, c2 + 1):
            ws_exec.cell(4, cc).border = Border(top=Side(style="medium", color=NAVY), left=THIN if cc == c1 else None, right=THIN if cc == c2 else None)
            ws_exec.cell(5, cc).border = Border(bottom=THIN, left=THIN if cc == c1 else None, right=THIN if cc == c2 else None)
            ws_exec.cell(4, cc).fill = FILL_ICE
            ws_exec.cell(5, cc).fill = FILL_ICE
    ws_exec.row_dimensions[4].height = 17
    ws_exec.row_dimensions[5].height = 29

    kpis_bot = [
        (1, 2, "ORDER RETURN RATE (SQL)", float(q01["order_return_rate_pct"])/100, "0.00%"),
        (3, 4, "UNIT RETURN RATE (LIVE)", f'=IFERROR(G5/E5,0)', "0.00%"),
        (5, 6, "COMPLETED REFUNDS", f'=SUMIFS({R_REF},{R_STATUS},"Delivered")', "₹#,##0"),
        (7, 8, "REVERSE LOGISTICS COST", f'=SUMIFS({R_REV},{R_STATUS},"Delivered")', "₹#,##0"),
        (9, 10, "CRITICAL+HIGH ANOMALIES", "=SUM('Anomaly Monitoring'!E5:E6)", "0"),
    ]
    for c1, c2, lbl, fml, fmt in kpis_bot:
        ws_exec.merge_cells(start_row=8, start_column=c1, end_row=8, end_column=c2)
        ws_exec.merge_cells(start_row=9, start_column=c1, end_row=9, end_column=c2)
        cl, cv = ws_exec.cell(8, c1, lbl), ws_exec.cell(9, c1, fml)
        cl.font, cv.font = FONT_KPI_LBL, FONT_KPI_VAL
        cl.fill, cv.fill = FILL_ICE, FILL_ICE
        cl.alignment = Alignment(horizontal="center", vertical="bottom")
        cv.alignment = Alignment(horizontal="center", vertical="center")
        cv.number_format = fmt
        for cc in range(c1, c2 + 1):
            ws_exec.cell(8, cc).border = Border(top=Side(style="medium", color=SLATE), left=THIN if cc == c1 else None, right=THIN if cc == c2 else None)
            ws_exec.cell(9, cc).border = Border(bottom=THIN, left=THIN if cc == c1 else None, right=THIN if cc == c2 else None)
            ws_exec.cell(8, cc).fill = FILL_ICE
            ws_exec.cell(9, cc).fill = FILL_ICE
    ws_exec.row_dimensions[8].height = 17
    ws_exec.row_dimensions[9].height = 29

    # Dynamic Spotlight Lookup Box (Uses INDEX/MATCH, VLOOKUP & XLOOKUP!)
    ws_exec.cell(11, 1, "DYNAMIC SPOTLIGHT INDICATORS (Formula-Driven Lookups)").font = FONT_SEC
    style_header_row(ws_exec, 12, ["Metric", "", "Result (Formula)", "", "Value / Context", "", "Formula Demonstrated", "", "", ""])
    ws_exec.merge_cells("A12:B12"); ws_exec.merge_cells("C12:D12"); ws_exec.merge_cells("E12:F12"); ws_exec.merge_cells("G12:J12")

    spotlights = [
        ("Highest-Returning Brand (≥200u)", "=INDEX('Brand Performance'!A5:A34,MATCH(MAX('Brand Performance'!F5:F34),'Brand Performance'!F5:F34,0))", "=MAX('Brand Performance'!F5:F34)", "0.00%", "INDEX + MATCH + MAX"),
        ("Highest-Returning Category", "=INDEX('Category Analysis'!A5:A11,MATCH(MAX('Category Analysis'!E5:E11),'Category Analysis'!E5:E11,0))", "=MAX('Category Analysis'!E5:E11)", "0.00%", "INDEX + MATCH + MAX"),
        ("Top Return Reason (Volume)", "=INDEX('Return Reason Analysis'!A7:A13,MATCH(MAX('Return Reason Analysis'!C7:C13),'Return Reason Analysis'!C7:C13,0))", "=MAX('Return Reason Analysis'!D7:D13)", "0.00%", "INDEX + MATCH + MAX"),
        ("COD Return Rate (VLOOKUP)", "=VLOOKUP(\"COD\",'Payment Analysis'!A6:G7,7,FALSE)", "='Payment Analysis'!G9", '+0.00" pp vs Prepaid"', "VLOOKUP"),
        ("Tokyo Talkies Baseline (XLOOKUP)", "=_xlfn.XLOOKUP(\"Tokyo Talkies\",'Brand Performance'!A5:A34,'Brand Performance'!I5:I34)", "=_xlfn.XLOOKUP(\"Tokyo Talkies\",'Brand Performance'!A5:A34,'Brand Performance'!J5:J34)", '+0.00" pp vs Base"', "XLOOKUP"),
    ]
    for i, (m, res_f, val_f, vfmt, demo) in enumerate(spotlights):
        rr = 13 + i
        ws_exec.merge_cells(f"A{rr}:B{rr}"); ws_exec.merge_cells(f"C{rr}:D{rr}"); ws_exec.merge_cells(f"E{rr}:F{rr}"); ws_exec.merge_cells(f"G{rr}:J{rr}")
        ws_exec.cell(rr, 1, m).font = FONT_BOLD
        ws_exec.cell(rr, 3, res_f).font = FONT_BOLD
        cv = ws_exec.cell(rr, 5, val_f)
        cv.font = FONT_DATA; cv.number_format = vfmt
        ws_exec.cell(rr, 7, demo).font = Font(name="Calibri", size=9, italic=True, color="475569")
        for cc in range(1, 11):
            ws_exec.cell(rr, cc).border = BORDER_ALL
            ws_exec.cell(rr, cc).fill = FILL_ICE if i % 2 else FILL_WHITE
        ws_exec.row_dimensions[rr].height = 20

    # Key Findings Summary Box
    ws_exec.cell(19, 1, "KEY EXECUTIVE FINDINGS & PRIORITY ACTIONS").font = FONT_SEC
    findings = [
        "1. Bottomwear (36.4%) & Ethnic Wear (34.3%) drive 70.6% of all completed returns; adding Topwear covers 85.2% (Pareto concentration).",
        "2. Size/Fit is the #1 return reason (39.3% of all requests; ₹92.1L refunds), followed by Changed Mind (15.0%), Quality/Defect (14.4%) & Image Mismatch (12.3%).",
        "3. COD orders show 5.53% RTO (vs ~1.5% Prepaid) and +4.1 pp higher post-delivery unit return rate — significant margin & logistics drag.",
        "4. Brand × Category anomaly monitoring prevented portfolio dilution and isolated 4 brand spikes (Tokyo Talkies, SASSAFRAS, Anouk, Roadster) + 1 hub cluster (Jaipur/Lucknow).",
        "5. Transparency: Catalog products/brands/prices are REAL Myntra public data; orders, customers, pincodes & returns are SYNTHETIC (demo only — never cite as actual Myntra KPIs).",
    ]
    for i, line in enumerate(findings):
        rr = 20 + i
        ws_exec.merge_cells(f"A{rr}:J{rr}")
        cell = ws_exec.cell(rr, 1, line)
        cell.font = FONT_DATA
        cell.fill = FILL_ICE if i < 4 else PatternFill("solid", fgColor="FFFBEB")
        cell.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        ws_exec.row_dimensions[rr].height = 21

    # Add 2 clean Executive Summary Charts side by side
    c_exec1 = BarChart()
    c_exec1.type = "col"
    c_exec1.title = "Returns by Category"
    c_exec1.add_data(Reference(ws_cat, min_col=4, min_row=4, max_row=11), titles_from_data=True)
    c_exec1.set_categories(Reference(ws_cat, min_col=1, min_row=5, max_row=11))
    c_exec1.series[0].graphicalProperties.solidFill = NAVY
    c_exec1.legend = None
    c_exec1.width, c_exec1.height = 14.5, 8.5
    ws_exec.add_chart(c_exec1, "A26")

    c_exec2 = BarChart()
    c_exec2.type = "bar"
    c_exec2.title = "Return Share by Reason (%)"
    c_exec2.add_data(Reference(ws_reason, min_col=4, min_row=6, max_row=13), titles_from_data=True)
    c_exec2.set_categories(Reference(ws_reason, min_col=1, min_row=7, max_row=13))
    c_exec2.series[0].graphicalProperties.solidFill = "D9534F"
    c_exec2.legend = None
    c_exec2.width, c_exec2.height = 14.5, 8.5
    ws_exec.add_chart(c_exec2, "F26")

    set_col_widths(ws_exec, {i: 14.5 for i in range(1, 11)})
    setup_print(ws_exec)

    print("Saving workbook to disk...")
    wb.save(OUT_XLSX)
    size_mb = OUT_XLSX.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: Saved {OUT_XLSX} ({size_mb:.2f} MB) with 10 sheets!")


if __name__ == "__main__":
    main()
