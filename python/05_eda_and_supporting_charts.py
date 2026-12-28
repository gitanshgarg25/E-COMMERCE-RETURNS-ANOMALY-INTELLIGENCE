"""
05_eda_and_supporting_charts.py
Generates clean, executive-grade Matplotlib supporting figures in reports/charts/.
Visual Design: Restrained slate/navy + muted coral accent, direct labels, clean gridlines,
transparent real-vs-synthetic footnote on every chart.
"""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = Path(__file__).resolve().parent.parent
OUT_SQL = ROOT / "data" / "processed" / "sql_outputs"
CHART_DIR = ROOT / "reports" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#1B365D"
SLATE = "#4A6FA5"
MUTED = "#94A3B8"
CORAL = "#D9534F"
AMBER = "#E08E2B"
TEAL = "#2A9D8F"
BG = "#FFFFFF"
FOOTNOTE = "Source: Real Myntra public catalog (3,902 SKUs, 499 brands) + synthetic 2025 order/return events (seed=42) for portfolio demonstration."

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "axes.edgecolor": "#CBD5E1",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
})


def add_footnote(fig, text=FOOTNOTE):
    fig.text(0.015, 0.012, text, fontsize=7.5, color="#64748B", style="italic")


def chart_01_weekly_trend():
    df = pd.read_csv(OUT_SQL / "Q11.csv")
    fig, ax1 = plt.subplots(figsize=(10.5, 4.8))
    ax1.bar(df["iso_week"], df["delivered_units"], color="#CBD5E1", alpha=0.55, label="Delivered Units (bars)", width=0.72)
    ax1.set_ylabel("Delivered Units", color="#475569")
    ax1.set_xlabel("ISO Week (2025)")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(df["iso_week"], df["wk_return_rate_pct"], color=SLATE, alpha=0.45, lw=1.2, marker="o", markersize=2.8, label="Weekly Return Rate (%)")
    ax2.plot(df["iso_week"], df["rolling_4w_avg_pct"], color=NAVY, lw=2.3, label="4-Week Rolling Avg (%)")
    ax2.axhline(df["wk_return_rate_pct"].mean(), color=CORAL, ls="--", lw=1.1, label=f"Annual Avg ({df['wk_return_rate_pct'].mean():.1f}%)")
    ax2.set_ylabel("Unit Return Rate (%)", color=NAVY)
    ax2.set_ylim(14, 28)

    # Highlight operational anomaly bands softly
    bands = [(18, 25, "Hub Damage\n(JAI/LKO)"), (22, 28, "Anouk\nImage"), (32, 40, "Tokyo Talkies\nSize/Fit"), (41, 46, "SASSAFRAS\nQuality"), (47, 51, "Roadster\nWrong SKU")]
    for i, (ws, we, lbl) in enumerate(bands):
        ax2.axvspan(ws - 0.3, we + 0.3, color=CORAL, alpha=0.07)
        y_pos = 26.7 if i % 2 == 0 else 25.0
        ax2.text((ws + we) / 2, y_pos, lbl, ha="center", va="center", fontsize=6.8, color="#991B1B", fontweight="bold")

    ax1.set_title("Weekly Order Volume & Unit Return Rate Trend (2025)", loc="left", pad=12)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "01_weekly_return_trend.png", dpi=180)
    plt.close(fig)


def chart_02_category_pareto():
    df = pd.read_csv(OUT_SQL / "Q06.csv")
    fig, ax1 = plt.subplots(figsize=(9.8, 4.7))
    x = np.arange(len(df))
    bars = ax1.bar(x, df["returned_units"], color=[NAVY if i < 2 else SLATE for i in range(len(df))], width=0.62)
    for b, rr in zip(bars, df["return_rate_pct"]):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 90, f"{rr:.1f}%\nrate", ha="center", va="bottom", fontsize=7.8, color=NAVY, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["category_name"], rotation=18, ha="right")
    ax1.set_ylabel("Completed Returned Units")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax1.set_ylim(0, df["returned_units"].max() * 1.24)
    ax1.grid(axis="y")

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(x, df["cumulative_return_share_pct"], color=CORAL, marker="D", lw=2.1, markersize=5, label="Cumulative Return Share (%)")
    ax2.axhline(80, color=AMBER, ls=":", lw=1.2, label="80% Pareto Threshold")
    for xi, cum in zip(x, df["cumulative_return_share_pct"]):
        ax2.text(xi, cum + 3.2, f"{cum:.1f}%", ha="center", fontsize=7.3, color=CORAL,
                 fontweight="bold", bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.82))
    ax2.set_ylabel("Cumulative Share of Returns (%)", color=CORAL)
    ax2.set_ylim(0, 112)
    ax2.legend(loc="center right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8)

    ax1.set_title("Category Return Volume & Pareto Contribution (Top 3 = 85.2% of Returns)", loc="left", pad=12)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "02_category_pareto.png", dpi=180)
    plt.close(fig)


def chart_03_return_reasons():
    df = pd.read_csv(OUT_SQL / "Q03.csv").sort_values("returned_units", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    colors = [CORAL if r == "Size/Fit" else (AMBER if r in ("Quality/Defect", "Image Mismatch") else SLATE) for r in df["reason_group"]]
    bars = ax.barh(df["reason_group"], df["share_of_returns_pct"], color=colors, height=0.62)
    for b, rate, ref in zip(bars, df["return_rate_contribution_pct"], df["refund_impact_inr"]):
        ax.text(b.get_width() + 0.6, b.get_y() + b.get_height() / 2,
                f"{b.get_width():.1f}% of returns  |  {rate:.2f}% of delivered  |  ₹{ref/1e5:.1f}L",
                va="center", fontsize=7.9, color="#1E293B")
    ax.set_xlabel("Share of All Return Requests (%)")
    ax.set_xlim(0, 62)
    ax.grid(axis="x")
    ax.set_title("Return Reasons: Share of Returns vs. Delivered Rate & Refund Impact", loc="left", pad=12)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "03_return_reasons.png", dpi=180)
    plt.close(fig)


def chart_04_brand_anomaly_control():
    wk = pd.read_csv(OUT_SQL / "anomaly_brand_weekly.csv")
    targets = [
        ("Tokyo Talkies", 32, 40, "Size/Fit - Too Small"),
        ("SASSAFRAS", 41, 46, "Quality/Defect"),
        ("Anouk", 22, 28, "Image Mismatch"),
        ("Roadster", 47, 51, "Wrong Product"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 6.6), sharex=True, sharey=True)
    for ax, (brand, ws, we, cause) in zip(axes.flat, targets):
        sub = wk[wk["brand_name"] == brand].sort_values("iso_week")
        base_sub = sub[~sub["iso_week"].between(ws, we)]
        base_mean = base_sub["return_rate_pct"].mean()
        base_std = base_sub["return_rate_pct"].std()
        ax.axvspan(ws, we, color=CORAL, alpha=0.14, label="Flagged Window")
        ax.plot(sub["iso_week"], sub["return_rate_pct"], color=SLATE, lw=1.2, alpha=0.6, label="Weekly Rate")
        ax.plot(sub["iso_week"], sub["rolling_4w_mean_pct"], color=NAVY, lw=2.0, label="4W Rolling Mean")
        ax.axhline(base_mean, color=TEAL, ls="--", lw=1.1, label=f"Baseline ({base_mean:.1f}%)")
        ax.axhline(base_mean + 2 * base_std, color=CORAL, ls=":", lw=1.1, label="+2σ Control Limit")
        ax.set_title(f"{brand} — Spike Driver: {cause} (W{ws}–W{we})", loc="left", fontsize=10)
        if brand == "SASSAFRAS":
            ax.text(0.50, 0.87, "Diluted brand-wide!\nTopwear alone: 33.7% (Z=4.76)", transform=ax.transAxes,
                    ha="center", va="top", fontsize=7.2, color="#991B1B", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#FEE2E2", ec=CORAL, lw=0.7))
        ax.grid(axis="y")
        ax.set_ylim(5, 55)
        ax.legend(loc="upper left", fontsize=6.8, frameon=True, facecolor="white", edgecolor="#E2E8F0")
    for ax in axes[1, :]:
        ax.set_xlabel("ISO Week (2025)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Unit Return Rate (%)")
    fig.suptitle("Statistical Brand Control Charts — 4 Flagged Operational Anomalies", x=0.02, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0.04, 1, 0.955])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "04_brand_anomaly_control_charts.png", dpi=180)
    plt.close(fig)


def chart_05_cod_vs_prepaid_and_cohorts():
    pay = pd.read_csv(OUT_SQL / "Q17.csv")
    coh = pd.read_csv(OUT_SQL / "Q15.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.5))

    x1 = np.arange(len(pay))
    colors1 = [CORAL if pg == "COD" else SLATE for pg in pay["payment_group"]]
    b1 = ax1.bar(x1, pay["unit_return_rate_pct"], color=colors1, width=0.58)
    for b, rto in zip(b1, pay["rto_rate_pct"]):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.4, f"{b.get_height():.1f}%\n(RTO {rto:.1f}%)", ha="center", fontsize=7.6, color="#1E293B")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(pay["payment_method"], rotation=16, ha="right", fontsize=8.3)
    ax1.set_ylim(0, 29)
    ax1.set_ylabel("Unit Return Rate (%)")
    ax1.grid(axis="y")
    ax1.set_title("COD vs. Prepaid: Return Rate & RTO %", loc="left", fontsize=11)

    x2 = np.arange(len(coh))
    colors2 = [TEAL, SLATE, AMBER, CORAL]
    b2 = ax2.bar(x2, coh["pct_of_multi_order_customers"], color=colors2, width=0.56)
    for b, rr in zip(b2, coh["cohort_return_rate_pct"]):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.9, f"{b.get_height():.1f}% cust\n({rr:.1f}% ret)", ha="center", fontsize=7.6, color="#1E293B")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(coh["return_cohort"], rotation=16, ha="right", fontsize=8.2)
    ax2.set_ylim(0, 56)
    ax2.set_ylabel("Share of Multi-Order Customers (%)")
    ax2.grid(axis="y")
    ax2.set_title("Customer Return Cohorts (≥3 Delivered Orders)", loc="left", fontsize=11)

    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "05_payment_and_customer_cohorts.png", dpi=180)
    plt.close(fig)


def chart_06_root_cause_before_after():
    rc = pd.read_csv(OUT_SQL / "Q20.csv")
    cases = rc["case_label"].unique()
    reason_map = {
        "Case 1: Tokyo Talkies Bottomwear": ("size_fit_pct", "Size/Fit Rate (%)"),
        "Case 2: SASSAFRAS Topwear": ("quality_pct", "Quality/Defect Rate (%)"),
        "Case 3: Anouk Ethnic Wear": ("image_mismatch_pct", "Image Mismatch Rate (%)"),
        "Case 4: Roadster Bottomwear": ("wrong_product_pct", "Wrong Product Rate (%)"),
    }
    labels, base_tot, win_tot, base_drv, win_drv = [], [], [], [], []
    for c in cases:
        b = rc[(rc["case_label"] == c) & (rc["period_label"].str.contains("Baseline"))].iloc[0]
        w = rc[(rc["case_label"] == c) & (rc["period_label"].str.contains("Anomaly"))].iloc[0]
        col, rname = reason_map[c]
        short = c.replace("Case ", "C").replace(" Bottomwear", "\nBottomwear").replace(" Topwear", "\nTopwear").replace(" Ethnic Wear", "\nEthnic Wear")
        labels.append(f"{short}\n[{rname.replace(' Rate (%)','')}]")
        base_tot.append(b["return_rate_pct"])
        win_tot.append(w["return_rate_pct"])
        base_drv.append(b[col])
        win_drv.append(w[col])

    x = np.arange(len(labels))
    w_bar = 0.34
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    ax.bar(x - w_bar / 2, base_tot, width=w_bar, color="#CBD5E1", label="Baseline Total Return Rate (%)")
    ax.bar(x - w_bar / 2, base_drv, width=w_bar, color=SLATE, label="Baseline Primary-Reason Rate (%)")
    ax.bar(x + w_bar / 2, win_tot, width=w_bar, color="#FCA5A5", label="Window Total Return Rate (%)")
    ax.bar(x + w_bar / 2, win_drv, width=w_bar, color=CORAL, label="Window Primary-Reason Rate (%)")

    for i in range(len(x)):
        ax.text(x[i] - w_bar / 2, base_tot[i] + 0.8, f"{base_tot[i]:.1f}%", ha="center", fontsize=7.6, color="#334155")
        ax.text(x[i] + w_bar / 2, win_tot[i] + 0.8, f"{win_tot[i]:.1f}%", ha="center", fontsize=7.8, color="#991B1B", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.4)
    ax.set_ylim(0, 48)
    ax.set_ylabel("Unit Return Rate (%)")
    ax.grid(axis="y")
    ax.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.9)
    ax.set_title("Root-Cause Isolation: Primary Reason Accounts for ~90%+ of Each Spike", loc="left", pad=12)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "06_root_cause_isolation.png", dpi=180)
    plt.close(fig)


def chart_07_location_damage_hub():
    df = pd.read_csv(OUT_SQL / "Q18.csv").head(12).sort_values("damaged_transit_rate_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    colors = [CORAL if c in ("Jaipur", "Lucknow") else SLATE for c in df["city"]]
    bars = ax.barh(df["city"] + " (" + df["city_tier"] + ")", df["damaged_transit_rate_pct"], color=colors, height=0.62)
    for b, rr in zip(bars, df["return_rate_pct"]):
        ax.text(b.get_width() + 0.08, b.get_y() + b.get_height() / 2, f"{b.get_width():.2f}% dmg  |  {rr:.1f}% total ret", va="center", fontsize=7.8, color="#1E293B")
    ax.set_xlabel("Annual Damaged-in-Transit Return Rate (% of Delivered Units)")
    ax.set_xlim(0, 5.2)
    ax.grid(axis="x")
    ax.set_title("Case 5 — Regional Hub Signal: Jaipur & Lucknow Lead Transit Damage", loc="left", pad=12)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    add_footnote(fig)
    fig.savefig(CHART_DIR / "07_location_transit_damage.png", dpi=180)
    plt.close(fig)


def main():
    chart_01_weekly_trend()
    chart_02_category_pareto()
    chart_03_return_reasons()
    chart_04_brand_anomaly_control()
    chart_05_cod_vs_prepaid_and_cohorts()
    chart_06_root_cause_before_after()
    chart_07_location_damage_hub()
    print("Generated 7 supporting charts in:", CHART_DIR)


if __name__ == "__main__":
    main()
