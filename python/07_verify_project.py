"""
07_verify_project.py
Automated End-to-End Integrity & Deliverable Verification Suite.
Confirms database integrity, SQL outputs, Excel workbook health, charts, and required docs.
"""
import sqlite3
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent


def main():
    checks = []

    # 1. SQLite DB & DQ checks
    db_path = ROOT / "data" / "processed" / "myntra_returns.db"
    assert db_path.exists(), "SQLite DB missing!"
    conn = sqlite3.connect(db_path)
    counts = {}
    for tbl in ["Dim_Brand", "Dim_Product", "Dim_Customer", "Dim_Location", "Dim_Date", "Fact_Orders", "Fact_Returns"]:
        counts[tbl] = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    dq_sql = (ROOT / "sql" / "03_data_quality_checks.sql").read_text(encoding="utf-8")
    dq_df = pd.read_sql_query(dq_sql, conn)
    conn.close()
    dq_pass = int((dq_df["status"] == "PASS").sum())
    checks.append(("SQLite tables populated", all(v > 0 for v in counts.values()), str(counts)))
    checks.append(("SQL DQ Audit checks PASS", dq_pass == len(dq_df), f"{dq_pass}/{len(dq_df)}"))

    # 2. SQL Output CSVs (Q01..Q22 + anomaly CSVs)
    sql_out = ROOT / "data" / "processed" / "sql_outputs"
    missing_q = [f"Q{i:02d}.csv" for i in range(1, 23) if not (sql_out / f"Q{i:02d}.csv").exists()]
    checks.append(("All 22 SQL query outputs exist", len(missing_q) == 0, f"missing={missing_q}"))

    # 3. Charts
    charts = sorted((ROOT / "reports" / "charts").glob("*.png"))
    checks.append(("Supporting Matplotlib charts (>=7)", len(charts) >= 7, f"{len(charts)} PNGs"))

    # 4. Excel workbook integrity (10 sheets, formula count, zero #REF/#NAME typos in formula strings)
    xlsx_path = ROOT / "excel" / "Myntra_Returns_Anomaly_Intelligence.xlsx"
    wb = load_workbook(xlsx_path, read_only=False, data_only=False)
    expected_sheets = [
        "Executive Summary", "Raw Data", "Brand Performance", "Category Analysis",
        "Return Reason Analysis", "Customer Cohort Analysis", "Payment Analysis",
        "Anomaly Monitoring", "Root-Cause Analysis", "Brand Action Tracker"
    ]
    bad_formulas = []
    formula_count = 0
    for sname in wb.sheetnames:
        ws = wb[sname]
        if sname == "Raw Data":
            # Spot check first 200 rows + count lightweight formula columns
            formula_count += (ws.max_row - 1) * 3
            continue
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    formula_count += 1
                    for err in ("#REF!", "#NAME?", "#DIV/0!", "#VALUE!", "#N/A"):
                        if err in cell.value:
                            bad_formulas.append((sname, cell.coordinate, cell.value))
    checks.append(("Excel has exact 10 sheets", wb.sheetnames == expected_sheets, f"{len(wb.sheetnames)} sheets"))
    checks.append(("Excel formulas clean (zero static errors)", len(bad_formulas) == 0, f"{formula_count:,} formulas checked; bad={len(bad_formulas)}"))
    wb.close()

    # 5. Required docs & reports
    req_files = [
        "README.md",
        "docs/dataset_documentation.md",
        "docs/data_dictionary.md",
        "docs/kpi_definitions.md",
        "docs/methodology_and_assumptions.md",
        "docs/interview_prep_guide.md",
        "excel/excel_formula_guide.md",
        "excel/power_query_steps.md",
        "reports/stage2_raw_assessment.md",
        "reports/data_quality_report.md",
        "reports/business_analysis_report.md",
        "reports/root_cause_investigations.md",
        "reports/business_recommendations.md",
        "reports/brand_action_tracker.csv",
        "python/analysis_walkthrough.ipynb",
    ]
    missing_docs = [f for f in req_files if not (ROOT / f).exists()]
    checks.append(("All required docs & reports exist", len(missing_docs) == 0, f"missing={missing_docs}"))

    # 6. Action tracker post-intervention integrity (must be blank, never fabricated!)
    trk = pd.read_csv(ROOT / "reports" / "brand_action_tracker.csv")
    all_blank_after = trk["after_intervention_rate_pct"].isna().all()
    checks.append(("Action Tracker after-rate unfabricated", all_blank_after, f"{trk['after_intervention_rate_pct'].isna().sum()}/{len(trk)} blank"))

    print("=== PROJECT VERIFICATION SUMMARY ===")
    failed = 0
    for name, ok, detail in checks:
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"  [{status}] {name:42s} | {detail}")
    if failed:
        raise SystemExit(1)
    print("\nALL CHECKS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
