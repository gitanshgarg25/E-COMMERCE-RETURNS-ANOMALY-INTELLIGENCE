"""
04_statistical_anomaly_detection.py
Priority 4 (Python supporting stats): Brand & Hub Return-Rate Anomaly Monitoring

Statistical Methods Used (transparent, interpretable, non-ML):
  - Mean, Median, Standard Deviation
  - Percentiles (P25, P75, P90, P95) & Interquartile Range (IQR) Tukey Upper Fence (Q3 + 1.5*IQR)
  - Z-score (standardized distance from brand's OWN historical baseline)
  - 4-week rolling mean & rolling standard deviation
  - Percentage-point (pp) change AND relative % change (both reported!)
  - Minimum volume guardrails to prevent noisy false positives on small brands

Outputs saved to data/processed/sql_outputs/:
  - anomaly_brand_monthly.csv   (all evaluated brand-months with stats)
  - anomaly_flagged_events.csv  (flagged brand-month anomalies + root reason + ₹ impact)
  - anomaly_brand_weekly.csv    (4-week rolling view for focus brands)
  - anomaly_city_monthly.csv    (regional hub monitoring — catches multi-brand transit issues)
  - anomaly_small_volume_demo.csv (examples of noisy low-volume brands EXCLUDED by guardrail)
"""
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "processed" / "myntra_returns.db"
OUT_DIR = ROOT / "data" / "processed" / "sql_outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_delivered_data(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        order_line_id, order_id, brand_id, brand_name, brand_tier,
        category_name, sub_category, sku_code, product_name,
        city, state, region, city_tier, fulfillment_zone, pincode,
        year_month, month_num, iso_week, week_start_date, retail_event_flag,
        payment_group, customer_order_type, ordered_qty, completed_returned_qty,
        has_return_request, returned_qty, reason_group, return_reason,
        order_line_value_inr, refund_amount_inr, reverse_logistics_cost_inr
    FROM vw_order_returns_flat
    WHERE order_status = 'Delivered'
    """
    return pd.read_sql_query(sql, conn)


def compute_brand_monthly_anomalies(df: pd.DataFrame, min_month_units: int = 35, min_active_months: int = 6):
    """Evaluate every brand-month against the brand's own baseline using Z-score + IQR + pp thresholds."""
    plat_rate = df["completed_returned_qty"].sum() / df["ordered_qty"].sum()

    bm = (
        df.groupby(["brand_id", "brand_name", "brand_tier", "year_month", "month_num"], as_index=False)
        .agg(
            delivered_orders=("order_id", "nunique"),
            delivered_units=("ordered_qty", "sum"),
            returned_units=("completed_returned_qty", "sum"),
            gross_gmv_inr=("order_line_value_inr", "sum"),
            refund_inr=("refund_amount_inr", "sum"),
            reverse_logistics_inr=("reverse_logistics_cost_inr", "sum"),
        )
    )
    bm["return_rate"] = bm["returned_units"] / bm["delivered_units"]
    bm["avg_unit_value_inr"] = bm["gross_gmv_inr"] / bm["delivered_units"]

    # Demonstrate small-volume noise before filtering
    small_vol = bm[bm["delivered_units"] < min_month_units].copy()
    small_vol["diff_vs_platform_pp"] = (small_vol["return_rate"] - plat_rate) * 100
    small_vol_demo = (
        small_vol[small_vol["return_rate"] >= 0.45]
        .sort_values(["return_rate", "delivered_units"], ascending=[False, True])
        .head(20)
        [["brand_name", "year_month", "delivered_units", "returned_units", "return_rate", "diff_vs_platform_pp"]]
    )
    small_vol_demo["return_rate_pct"] = (small_vol_demo["return_rate"] * 100).round(2)
    small_vol_demo["diff_vs_platform_pp"] = small_vol_demo["diff_vs_platform_pp"].round(2)
    small_vol_demo["guardrail_reason"] = f"Excluded: delivered_units < {min_month_units} (high binomial variance)"

    # Filter to statistically stable brand-months
    valid_bm = bm[bm["delivered_units"] >= min_month_units].copy()

    # Robust leave-one-out style brand baseline (median/mean/std/IQR across OTHER months avoids self-contamination!)
    records = []
    for bid, grp in valid_bm.groupby("brand_id"):
        if len(grp) < min_active_months:
            continue
        grp = grp.sort_values("month_num")
        all_rates = grp["return_rate"].to_numpy()
        for idx, row in grp.iterrows():
            other_rates = grp.loc[grp.index != idx, "return_rate"].to_numpy()
            mean_r = float(np.mean(other_rates))
            med_r = float(np.median(other_rates))
            std_r = float(np.std(other_rates, ddof=1)) if len(other_rates) > 1 else 0.0
            q1, q3 = np.percentile(other_rates, [25, 75])
            p90 = float(np.percentile(other_rates, 90))
            iqr = float(q3 - q1)
            iqr_upper = float(q3 + 1.5 * iqr)

            obs = float(row["return_rate"])
            diff_pp = (obs - mean_r) * 100.0
            rel_pct = ((obs - mean_r) / mean_r * 100.0) if mean_r > 0 else np.nan
            z_score = (obs - mean_r) / std_r if std_r > 0.005 else np.nan
            above_iqr = obs > iqr_upper

            # Composite practical monitoring rule (avoids flagging tiny noisy deviations)
            is_critical = (diff_pp >= 10.0) and ((z_score >= 2.5) or above_iqr) and (row["delivered_units"] >= 50)
            is_high = (not is_critical) and (diff_pp >= 6.0) and ((z_score >= 2.0) or above_iqr) and (row["delivered_units"] >= 40)
            is_watch = (not is_critical) and (not is_high) and (diff_pp >= 4.0) and (z_score >= 1.5)

            if is_critical:
                priority = "Critical"
                flag = 1
            elif is_high:
                priority = "High"
                flag = 1
            elif is_watch:
                priority = "Watch"
                flag = 0
            else:
                priority = "Normal"
                flag = 0

            # Estimated excess returns & financial impact vs brand's own baseline
            expected_ret = row["delivered_units"] * mean_r
            excess_units = max(0.0, row["returned_units"] - expected_ret)
            excess_refund_inr = excess_units * row["avg_unit_value_inr"]
            est_avg_rev_cost = (row["reverse_logistics_inr"] / row["returned_units"]) if row["returned_units"] > 0 else 150.0
            excess_rev_cost_inr = excess_units * est_avg_rev_cost

            reasons_list = []
            if diff_pp >= 6.0:
                reasons_list.append(f"+{diff_pp:.1f} pp above brand baseline")
            if pd.notna(z_score) and z_score >= 2.0:
                reasons_list.append(f"Z={z_score:.2f}")
            if above_iqr:
                reasons_list.append(f"Above IQR fence ({iqr_upper*100:.1f}%)")
            why_flagged = "; ".join(reasons_list) if reasons_list else "Within normal variation"

            records.append({
                "brand_id": int(bid),
                "brand_name": row["brand_name"],
                "brand_tier": row["brand_tier"],
                "year_month": row["year_month"],
                "month_num": int(row["month_num"]),
                "delivered_orders": int(row["delivered_orders"]),
                "delivered_units": int(row["delivered_units"]),
                "returned_units": int(row["returned_units"]),
                "observed_rate_pct": round(obs * 100, 2),
                "brand_baseline_mean_pct": round(mean_r * 100, 2),
                "brand_baseline_median_pct": round(med_r * 100, 2),
                "brand_baseline_std_pp": round(std_r * 100, 2),
                "baseline_p90_pct": round(p90 * 100, 2),
                "iqr_upper_fence_pct": round(iqr_upper * 100, 2),
                "platform_baseline_pct": round(plat_rate * 100, 2),
                "diff_vs_brand_pp": round(diff_pp, 2),
                "relative_increase_pct": round(rel_pct, 1) if pd.notna(rel_pct) else None,
                "z_score": round(z_score, 2) if pd.notna(z_score) else None,
                "above_iqr_fence": int(above_iqr),
                "excess_returned_units": round(excess_units, 1),
                "est_excess_refund_inr": round(excess_refund_inr, 2),
                "est_excess_rev_logistics_inr": round(excess_rev_cost_inr, 2),
                "is_flagged_anomaly": flag,
                "priority_level": priority,
                "why_flagged": why_flagged,
            })

    res_df = pd.DataFrame(records)

    # Enrich flagged events with dominant category & dominant return reason inside that brand-month
    flagged = res_df[res_df["is_flagged_anomaly"] == 1].copy()
    dom_cats, dom_reasons, dom_reason_shares = [], [], []
    for _, frow in flagged.iterrows():
        sub = df[(df["brand_id"] == frow["brand_id"]) & (df["year_month"] == frow["year_month"])]
        sub_ret = sub[sub["has_return_request"] == 1]
        d_cat = sub_ret.groupby("category_name")["returned_qty"].sum().idxmax() if len(sub_ret) else "Unknown"
        if len(sub_ret):
            rs = sub_ret.groupby("reason_group")["returned_qty"].sum().sort_values(ascending=False)
            d_reason = rs.index[0]
            d_share = round(100.0 * rs.iloc[0] / rs.sum(), 1)
        else:
            d_reason, d_share = "Unknown", 0.0
        dom_cats.append(d_cat)
        dom_reasons.append(d_reason)
        dom_reason_shares.append(d_share)

    flagged["dominant_category"] = dom_cats
    flagged["main_return_reason"] = dom_reasons
    flagged["main_reason_share_pct"] = dom_reason_shares
    flagged = flagged.sort_values(["priority_level", "diff_vs_brand_pp"], ascending=[True, False])

    return res_df, flagged, small_vol_demo


def compute_brand_weekly_rolling(df: pd.DataFrame, focus_brands: list) -> pd.DataFrame:
    wk = (
        df[df["brand_name"].isin(focus_brands)]
        .groupby(["brand_name", "iso_week", "week_start_date"], as_index=False)
        .agg(delivered_units=("ordered_qty", "sum"), returned_units=("completed_returned_qty", "sum"))
        .sort_values(["brand_name", "iso_week"])
    )
    wk["return_rate_pct"] = (wk["returned_units"] / wk["delivered_units"] * 100).round(2)
    wk["rolling_4w_mean_pct"] = wk.groupby("brand_name")["return_rate_pct"].transform(lambda s: s.rolling(4, min_periods=2).mean()).round(2)
    wk["rolling_4w_std_pp"] = wk.groupby("brand_name")["return_rate_pct"].transform(lambda s: s.rolling(4, min_periods=2).std()).round(2)
    return wk


def compute_city_monthly_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Catch multi-brand geographic / logistics hub spikes (e.g., transit damage)."""
    cm = (
        df.groupby(["city", "state", "region", "city_tier", "fulfillment_zone", "year_month", "month_num"], as_index=False)
        .agg(
            delivered_units=("ordered_qty", "sum"),
            returned_units=("completed_returned_qty", "sum"),
            damaged_units=("returned_qty", lambda s: s[df.loc[s.index, "reason_group"] == "Damaged in Transit"].sum()),
        )
    )
    cm["return_rate"] = cm["returned_units"] / cm["delivered_units"]
    cm["damaged_rate"] = cm["damaged_units"] / cm["delivered_units"]

    rows = []
    for city, grp in cm.groupby("city"):
        if grp["delivered_units"].median() < 80 or len(grp) < 6:
            continue
        for idx, row in grp.iterrows():
            other = grp.loc[grp.index != idx]
            mean_r = float(other["return_rate"].mean())
            std_r = float(other["return_rate"].std(ddof=1))
            dmg_base = float(other["damaged_rate"].mean())
            diff_pp = (row["return_rate"] - mean_r) * 100
            dmg_diff_pp = (row["damaged_rate"] - dmg_base) * 100
            z = (row["return_rate"] - mean_r) / std_r if std_r > 0.005 else 0.0
            flagged = int((diff_pp >= 8.0 and z >= 2.0) or (dmg_diff_pp >= 6.0 and row["delivered_units"] >= 80))
            rows.append({
                "city": city, "region": row["region"], "city_tier": row["city_tier"],
                "fulfillment_zone": row["fulfillment_zone"], "year_month": row["year_month"],
                "delivered_units": int(row["delivered_units"]),
                "return_rate_pct": round(row["return_rate"] * 100, 2),
                "city_baseline_pct": round(mean_r * 100, 2),
                "diff_pp": round(diff_pp, 2),
                "z_score": round(z, 2),
                "damaged_transit_pct": round(row["damaged_rate"] * 100, 2),
                "damaged_baseline_pct": round(dmg_base * 100, 2),
                "is_hub_anomaly": flagged,
            })
    return pd.DataFrame(rows).sort_values(["is_hub_anomaly", "damaged_transit_pct", "diff_pp"], ascending=[False, False, False])


def main():
    conn = sqlite3.connect(DB_PATH)
    df = load_delivered_data(conn)
    conn.close()

    bm_all, flagged, small_demo = compute_brand_monthly_anomalies(df)

    # Also run Brand x Category monitor to prevent portfolio dilution (catches category-specific spikes like SASSAFRAS Topwear!)
    bc_df = df.copy()
    bc_df["brand_name"] = bc_df["brand_name"] + " | " + bc_df["category_name"]
    bc_df["brand_id"] = bc_df.groupby("brand_name").ngroup() + 1
    bc_all, bc_flagged, _ = compute_brand_monthly_anomalies(bc_df, min_month_units=25, min_active_months=6)
    bc_flagged.to_csv(OUT_DIR / "anomaly_brand_category_flagged.csv", index=False)

    focus = ["Tokyo Talkies", "SASSAFRAS", "Anouk", "Roadster", "Biba", "Libas", "MANGO", "URBANIC", "DressBerry"]
    wk_roll = compute_brand_weekly_rolling(df, focus)
    city_anom = compute_city_monthly_anomalies(df)

    bm_all.to_csv(OUT_DIR / "anomaly_brand_monthly.csv", index=False)
    flagged.to_csv(OUT_DIR / "anomaly_flagged_events.csv", index=False)
    wk_roll.to_csv(OUT_DIR / "anomaly_brand_weekly.csv", index=False)
    city_anom.to_csv(OUT_DIR / "anomaly_city_monthly.csv", index=False)
    small_demo.to_csv(OUT_DIR / "anomaly_small_volume_demo.csv", index=False)

    print(f"Evaluated brand-months (units >= 35, >= 6 months): {len(bm_all)}")
    print(f"Flagged brand-month anomalies (Critical/High): {len(flagged)}")
    print(f"Flagged brand x category anomalies (Critical/High): {len(bc_flagged)}")
    print("\n--- TOP FLAGGED BRAND x CATEGORY ANOMALIES ---")
    cols_bc = ["brand_name", "year_month", "delivered_units", "observed_rate_pct", "brand_baseline_mean_pct", "diff_vs_brand_pp", "z_score", "main_return_reason", "priority_level"]
    print(bc_flagged[cols_bc].head(15).to_string(index=False))
    print("\n--- TOP FLAGGED BRAND ANOMALIES ---")
    cols = ["brand_name", "year_month", "dominant_category", "delivered_units", "observed_rate_pct", "brand_baseline_mean_pct", "diff_vs_brand_pp", "z_score", "main_return_reason", "priority_level", "est_excess_refund_inr"]
    print(flagged[cols].to_string(index=False))
    print("\n--- FLAGGED CITY/HUB ANOMALIES ---")
    print(city_anom[city_anom["is_hub_anomaly"] == 1].head(10).to_string(index=False))
    print("\n--- EXCLUDED SMALL-VOLUME EXAMPLES (FIRST 8) ---")
    print(small_demo.head(8).to_string(index=False))


if __name__ == "__main__":
    main()
