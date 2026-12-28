"""
03_run_sql_queries.py
Executes all numbered SELECT queries in sql/04..08 against myntra_returns.db,
saves every output table to data/processed/sql_outputs/Qxx_*.csv, and prints
concise verification highlights.
"""
import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "processed" / "myntra_returns.db"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "data" / "processed" / "sql_outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def parse_named_queries(sql_path: Path) -> list:
    """Split a .sql file into (query_id, sql_text) pairs using '-- QUERY Qxx:' headers."""
    text = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(--\s*QUERY\s+(Q\d+):.*?)(?=(?:--\s*QUERY\s+Q\d+:)|\Z)", re.DOTALL)
    pairs = []
    for match in pattern.finditer(text):
        qid = match.group(2)
        block = match.group(1)
        # Strip comment-only lines for clean execution
        clean_lines = [ln for ln in block.splitlines() if not ln.strip().startswith("--")]
        sql = "\n".join(clean_lines).strip().rstrip(";")
        if sql:
            pairs.append((qid, sql))
    return pairs


def main():
    conn = sqlite3.connect(DB_PATH)
    sql_files = sorted(SQL_DIR.glob("0[4-8]_*.sql"))
    summary = []
    for sf in sql_files:
        for qid, sql in parse_named_queries(sf):
            df = pd.read_sql_query(sql, conn)
            out_file = OUT_DIR / f"{qid}.csv"
            df.to_csv(out_file, index=False)
            summary.append((sf.name, qid, len(df), len(df.columns)))
            print(f"[{sf.name}] {qid}: {len(df)} rows x {len(df.columns)} cols -> {out_file.name}")

    conn.close()
    print("\n--- EXECUTIVE KPI SNAPSHOT (Q01) ---")
    print(pd.read_csv(OUT_DIR / "Q01.csv").T.to_string(header=False))
    print("\n--- CATEGORY PARETO (Q06) ---")
    print(pd.read_csv(OUT_DIR / "Q06.csv").to_string(index=False))
    print("\n--- RETURN REASONS (Q03) ---")
    print(pd.read_csv(OUT_DIR / "Q03.csv").to_string(index=False))
    print("\n--- COD VS PREPAID (Q17) ---")
    print(pd.read_csv(OUT_DIR / "Q17.csv").to_string(index=False))
    print("\n--- CASE WINDOW VS BASELINE (Q20) ---")
    print(pd.read_csv(OUT_DIR / "Q20.csv").to_string(index=False))
    print("\n--- JAIPUR & LUCKNOW (Q21) ---")
    print(pd.read_csv(OUT_DIR / "Q21.csv").to_string(index=False))


if __name__ == "__main__":
    main()
