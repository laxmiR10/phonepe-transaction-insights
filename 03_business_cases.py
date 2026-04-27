"""
03_business_cases.py — 5 Business Case Studies (5 Scenarios Each)
==================================================================
25 SQL queries across 5 business cases — all results saved to CSV
and plots saved to outputs/plots/ for the Streamlit dashboard.

Business Cases:
  BC1 — Transaction Dynamics         (5 scenarios)
  BC2 — Device & User Engagement     (5 scenarios)
  BC3 — Insurance Penetration        (5 scenarios)
  BC4 — Market Expansion             (5 scenarios)
  BC5 — User Growth Strategy         (5 scenarios)

Usage:
    python 03_business_cases.py
"""

import os
import warnings
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from scipy.stats import chi2_contingency

from db_utils import run_query
from config import COLORS, PLOTS_DIR, OUTPUT_DIR

warnings.filterwarnings("ignore")
os.makedirs(PLOTS_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

PAL  = COLORS["palette"]
PUR  = COLORS["primary"]
BLUE = COLORS["secondary"]


def save(fig, name):
    path = os.path.join(PLOTS_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✅ Saved → {path}")


def save_csv(df, name):
    path = os.path.join(OUTPUT_DIR, name)
    df.to_csv(path, index=False)
    print(f"  ✅ CSV   → {path}")


def section(title):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


# ══════════════════════════════════════════════════════════════════════════════
# BC1 — Transaction Dynamics (5 Scenarios)
# ══════════════════════════════════════════════════════════════════════════════

def bc1_transaction_dynamics():
    section("BC1 · Transaction Dynamics (States / Quarters)")

    # S1 — Top 15 states by total transaction amount
    s1 = run_query("""
        SELECT state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # S2 — Quarterly trend (all states combined)
    s2 = run_query("""
        SELECT year, quarter,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    s2["period"] = s2["year"].astype(str) + "-Q" + s2["quarter"].astype(str)

    # S3 — Transaction type breakdown
    s3 = run_query("""
        SELECT transaction_type,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY transaction_type
        ORDER  BY total_amount DESC
    """)

    # S4 — Average transaction value per state (amount / count)
    s4 = run_query("""
        SELECT state,
               ROUND(SUM(transaction_amount) /
                     NULLIF(SUM(transaction_count), 0), 2) AS avg_txn_value,
               SUM(transaction_count) AS total_count
        FROM   aggregated_transaction
        GROUP  BY state
        ORDER  BY avg_txn_value DESC
        LIMIT  15
    """)

    # S5 — Year-on-Year growth by state
    s5 = run_query("""
        SELECT a.state,
               a.total_amount AS curr_year,
               b.total_amount AS prev_year,
               ROUND((a.total_amount - b.total_amount) /
                     NULLIF(b.total_amount, 0) * 100, 2) AS yoy_growth_pct
        FROM (
            SELECT state, SUM(transaction_amount) AS total_amount
            FROM   aggregated_transaction
            WHERE  year = (SELECT MAX(year) FROM aggregated_transaction)
            GROUP  BY state
        ) a
        JOIN (
            SELECT state, SUM(transaction_amount) AS total_amount
            FROM   aggregated_transaction
            WHERE  year = (SELECT MAX(year) - 1 FROM aggregated_transaction)
            GROUP  BY state
        ) b ON a.state = b.state
        ORDER  BY yoy_growth_pct DESC
        LIMIT  15
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle("BC1 · Transaction Dynamics — 5 Scenarios", fontsize=15, fontweight="bold")

    # S1
    axes[0, 0].barh(s1["state"], s1["total_amount"] / 1e7, color=PAL[0], alpha=0.85)
    axes[0, 0].set_title("S1: Top 15 States by Amount", fontweight="bold")
    axes[0, 0].set_xlabel("Amount (₹ Crores)")
    axes[0, 0].invert_yaxis()

    # S2
    axes[0, 1].plot(s2["period"], s2["total_amount"] / 1e7, "o-", color=PAL[1], lw=2)
    axes[0, 1].fill_between(range(len(s2)), s2["total_amount"] / 1e7, alpha=0.15, color=PAL[1])
    axes[0, 1].set_xticks(range(len(s2)))
    axes[0, 1].set_xticklabels(s2["period"], rotation=45, ha="right", fontsize=7)
    axes[0, 1].set_title("S2: Quarterly Trend", fontweight="bold")
    axes[0, 1].set_ylabel("Amount (₹ Crores)")

    # S3
    axes[0, 2].pie(s3["total_amount"], labels=s3["transaction_type"],
                   colors=PAL[:len(s3)], autopct="%1.1f%%", startangle=140)
    axes[0, 2].set_title("S3: Transaction Type Share", fontweight="bold")

    # S4
    axes[1, 0].barh(s4["state"], s4["avg_txn_value"] / 1e3, color=PAL[2], alpha=0.85)
    axes[1, 0].set_title("S4: Avg Transaction Value by State (₹K)", fontweight="bold")
    axes[1, 0].set_xlabel("Avg Value (₹ Thousands)")
    axes[1, 0].invert_yaxis()

    # S5
    colors_s5 = [PAL[2] if v >= 0 else COLORS["danger"] for v in s5["yoy_growth_pct"]]
    axes[1, 1].barh(s5["state"], s5["yoy_growth_pct"], color=colors_s5, alpha=0.85)
    axes[1, 1].axvline(0, color="black", lw=0.8)
    axes[1, 1].set_title("S5: YoY Growth % by State", fontweight="bold")
    axes[1, 1].set_xlabel("YoY Growth (%)")
    axes[1, 1].invert_yaxis()

    axes[1, 2].axis("off")
    axes[1, 2].text(0.5, 0.5,
                    f"BC1 Summary\n\n"
                    f"Top State: {s1.iloc[0]['state']}\n"
                    f"₹{s1.iloc[0]['total_amount']/1e7:.0f} Cr\n\n"
                    f"Top Type: {s3.iloc[0]['transaction_type']}\n"
                    f"({s3.iloc[0]['total_amount']/s3['total_amount'].sum()*100:.1f}%)\n\n"
                    f"Fastest Growing:\n{s5.iloc[0]['state'] if not s5.empty else 'N/A'}\n"
                    f"({s5.iloc[0]['yoy_growth_pct'] if not s5.empty else 0:.1f}%)",
                    ha="center", va="center", fontsize=12,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF2FF"))

    plt.tight_layout()
    save(fig, "bc1_transaction_dynamics.png")

    for df, name in [(s1,"bc1_s1_top_states.csv"), (s2,"bc1_s2_quarterly.csv"),
                     (s3,"bc1_s3_types.csv"), (s4,"bc1_s4_avg_value.csv"),
                     (s5,"bc1_s5_yoy_growth.csv")]:
        save_csv(df, name)

    return s1, s2, s3, s4, s5


# ══════════════════════════════════════════════════════════════════════════════
# BC2 — Device Dominance & User Engagement (5 Scenarios)
# ══════════════════════════════════════════════════════════════════════════════

def bc2_device_engagement():
    section("BC2 · Device Dominance & User Engagement")

    # S1 — Top 10 device brands by registered users
    s1 = run_query("""
        SELECT brand,
               SUM(user_count)      AS total_users,
               AVG(user_percentage) AS avg_pct
        FROM   aggregated_user
        WHERE  brand IS NOT NULL
        GROUP  BY brand
        ORDER  BY total_users DESC
        LIMIT  10
    """)

    # S2 — App engagement ratio by state (opens / registered)
    s2 = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens,
               ROUND(SUM(app_opens) /
                     NULLIF(SUM(registered_users), 0), 2) AS engagement_ratio
        FROM   map_user
        GROUP  BY state
        ORDER  BY engagement_ratio DESC
        LIMIT  15
    """)

    # S3 — User growth trend over quarters
    s3 = run_query("""
        SELECT year, quarter,
               SUM(user_count) AS total_users
        FROM   aggregated_user
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    s3["period"] = s3["year"].astype(str) + "-Q" + s3["quarter"].astype(str)

    # S4 — Brand market share % by year (top 5 brands)
    s4 = run_query("""
        SELECT year, brand,
               SUM(user_count) AS total_users
        FROM   aggregated_user
        WHERE  brand IS NOT NULL
        GROUP  BY year, brand
        ORDER  BY year, total_users DESC
    """)
    top5 = s4.groupby("brand")["total_users"].sum().nlargest(5).index.tolist()
    s4   = s4[s4["brand"].isin(top5)]

    # S5 — States with lowest engagement (dormant users risk)
    s5 = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens,
               ROUND(SUM(app_opens) /
                     NULLIF(SUM(registered_users), 0), 2) AS engagement_ratio
        FROM   map_user
        GROUP  BY state
        HAVING engagement_ratio < 5
        ORDER  BY total_registered DESC
        LIMIT  10
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle("BC2 · Device Dominance & User Engagement — 5 Scenarios",
                 fontsize=15, fontweight="bold")

    axes[0, 0].bar(s1["brand"], s1["total_users"] / 1e6,
                   color=[PAL[i % len(PAL)] for i in range(len(s1))], alpha=0.85)
    axes[0, 0].set_title("S1: Top 10 Device Brands", fontweight="bold")
    axes[0, 0].set_ylabel("Users (Millions)")
    axes[0, 0].tick_params(axis="x", rotation=45)

    axes[0, 1].barh(s2["state"], s2["engagement_ratio"], color=PAL[3], alpha=0.85)
    axes[0, 1].set_title("S2: Engagement Ratio by State", fontweight="bold")
    axes[0, 1].set_xlabel("App Opens / Registered User")
    axes[0, 1].invert_yaxis()

    axes[0, 2].plot(s3["period"], s3["total_users"] / 1e6, "s-", color=PAL[4], lw=2)
    axes[0, 2].fill_between(range(len(s3)), s3["total_users"] / 1e6, alpha=0.15, color=PAL[4])
    axes[0, 2].set_xticks(range(len(s3)))
    axes[0, 2].set_xticklabels(s3["period"], rotation=45, ha="right", fontsize=7)
    axes[0, 2].set_title("S3: User Growth Trend", fontweight="bold")
    axes[0, 2].set_ylabel("Users (Millions)")

    # S4 — grouped bar per year
    if not s4.empty:
        pivot4 = s4.pivot_table(index="year", columns="brand",
                                 values="total_users", fill_value=0)
        pivot4.plot(kind="bar", ax=axes[1, 0], colormap="tab10", alpha=0.85)
        axes[1, 0].set_title("S4: Brand Share by Year (Top 5)", fontweight="bold")
        axes[1, 0].set_xlabel("Year")
        axes[1, 0].set_ylabel("Users")
        axes[1, 0].tick_params(axis="x", rotation=0)
        axes[1, 0].legend(fontsize=7, title="Brand")

    # S5 — dormant states
    if not s5.empty:
        axes[1, 1].scatter(s5["total_registered"] / 1e6, s5["engagement_ratio"],
                           s=120, c=PAL[5], alpha=0.8, zorder=3)
        for _, r in s5.iterrows():
            axes[1, 1].annotate(r["state"][:10],
                                (r["total_registered"] / 1e6, r["engagement_ratio"]),
                                fontsize=7, ha="left")
        axes[1, 1].set_title("S5: Dormant User States", fontweight="bold")
        axes[1, 1].set_xlabel("Registered Users (Millions)")
        axes[1, 1].set_ylabel("Engagement Ratio")

    axes[1, 2].axis("off")
    axes[1, 2].text(0.5, 0.5,
                    f"BC2 Summary\n\n"
                    f"Top Brand: {s1.iloc[0]['brand']}\n"
                    f"({s1.iloc[0]['total_users']/1e6:.1f}M users)\n\n"
                    f"Highest Engagement:\n{s2.iloc[0]['state']}\n"
                    f"(ratio: {s2.iloc[0]['engagement_ratio']:.1f})\n\n"
                    f"Dormant States: {len(s5)}",
                    ha="center", va="center", fontsize=12,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF2FF"))

    plt.tight_layout()
    save(fig, "bc2_device_engagement.png")
    for df, name in [(s1,"bc2_s1_brands.csv"), (s2,"bc2_s2_engagement.csv"),
                     (s3,"bc2_s3_growth.csv"), (s4,"bc2_s4_brand_year.csv"),
                     (s5,"bc2_s5_dormant.csv")]:
        save_csv(df, name)

    return s1, s2, s3, s4, s5


# ══════════════════════════════════════════════════════════════════════════════
# BC3 — Insurance Penetration & Growth (5 Scenarios)
# ══════════════════════════════════════════════════════════════════════════════

def bc3_insurance():
    section("BC3 · Insurance Penetration & Growth")

    # S1 — Top 15 states by insurance amount
    s1 = run_query("""
        SELECT state,
               SUM(insurance_count)  AS total_count,
               SUM(insurance_amount) AS total_amount
        FROM   aggregated_insurance
        GROUP  BY state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # S2 — Insurance growth trend
    s2 = run_query("""
        SELECT year, quarter,
               SUM(insurance_count)  AS total_count,
               SUM(insurance_amount) AS total_amount
        FROM   aggregated_insurance
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    s2["period"] = s2["year"].astype(str) + "-Q" + s2["quarter"].astype(str)

    # S3 — Insurance penetration vs total transactions
    s3 = run_query("""
        SELECT ai.state,
               SUM(ai.insurance_amount)    AS insurance_amount,
               SUM(at2.transaction_amount) AS txn_amount,
               ROUND(SUM(ai.insurance_amount) /
                     NULLIF(SUM(at2.transaction_amount), 0) * 100, 4) AS penetration_pct
        FROM   aggregated_insurance ai
        JOIN   aggregated_transaction at2
               ON ai.state = at2.state AND ai.year = at2.year AND ai.quarter = at2.quarter
        GROUP  BY ai.state
        ORDER  BY penetration_pct DESC
        LIMIT  15
    """)

    # S4 — Low-penetration states (opportunity markets)
    s4 = run_query("""
        SELECT ai.state,
               SUM(ai.insurance_amount)    AS insurance_amount,
               SUM(at2.transaction_amount) AS txn_amount,
               ROUND(SUM(ai.insurance_amount) /
                     NULLIF(SUM(at2.transaction_amount), 0) * 100, 4) AS penetration_pct
        FROM   aggregated_insurance ai
        JOIN   aggregated_transaction at2
               ON ai.state = at2.state AND ai.year = at2.year AND ai.quarter = at2.quarter
        GROUP  BY ai.state
        ORDER  BY penetration_pct ASC
        LIMIT  10
    """)

    # S5 — Insurance YoY growth by state
    s5 = run_query("""
        SELECT a.state,
               ROUND((a.total_amount - b.total_amount) /
                     NULLIF(b.total_amount, 0) * 100, 2) AS yoy_growth_pct
        FROM (
            SELECT state, SUM(insurance_amount) AS total_amount
            FROM   aggregated_insurance
            WHERE  year = (SELECT MAX(year) FROM aggregated_insurance)
            GROUP  BY state
        ) a
        JOIN (
            SELECT state, SUM(insurance_amount) AS total_amount
            FROM   aggregated_insurance
            WHERE  year = (SELECT MAX(year) - 1 FROM aggregated_insurance)
            GROUP  BY state
        ) b ON a.state = b.state
        ORDER  BY yoy_growth_pct DESC
        LIMIT  15
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle("BC3 · Insurance Penetration & Growth — 5 Scenarios",
                 fontsize=15, fontweight="bold")

    axes[0, 0].barh(s1["state"], s1["total_amount"] / 1e7, color=PAL[4], alpha=0.85)
    axes[0, 0].set_title("S1: Top 15 States by Insurance Amount", fontweight="bold")
    axes[0, 0].invert_yaxis()

    axes[0, 1].bar(s2["period"], s2["total_count"] / 1e6, color=PAL[5], alpha=0.85)
    axes[0, 1].set_title("S2: Insurance Growth Trend", fontweight="bold")
    axes[0, 1].set_ylabel("Transactions (Millions)")
    axes[0, 1].tick_params(axis="x", rotation=45)

    axes[0, 2].barh(s3["state"], s3["penetration_pct"], color=PAL[6], alpha=0.85)
    axes[0, 2].set_title("S3: Insurance Penetration % by State", fontweight="bold")
    axes[0, 2].set_xlabel("Penetration (%)")
    axes[0, 2].invert_yaxis()

    axes[1, 0].barh(s4["state"], s4["penetration_pct"], color=COLORS["danger"], alpha=0.85)
    axes[1, 0].set_title("S4: Low-Penetration States (Opportunities)", fontweight="bold")
    axes[1, 0].set_xlabel("Penetration (%)")
    axes[1, 0].invert_yaxis()

    if not s5.empty:
        colors_s5 = [PAL[2] if v >= 0 else COLORS["danger"] for v in s5["yoy_growth_pct"]]
        axes[1, 1].barh(s5["state"], s5["yoy_growth_pct"], color=colors_s5, alpha=0.85)
        axes[1, 1].axvline(0, color="black", lw=0.8)
        axes[1, 1].set_title("S5: Insurance YoY Growth by State", fontweight="bold")
        axes[1, 1].invert_yaxis()

    axes[1, 2].axis("off")
    axes[1, 2].text(0.5, 0.5,
                    f"BC3 Summary\n\n"
                    f"Top State: {s1.iloc[0]['state']}\n"
                    f"₹{s1.iloc[0]['total_amount']/1e7:.0f} Cr\n\n"
                    f"Lowest Penetration:\n{s4.iloc[0]['state']}\n"
                    f"({s4.iloc[0]['penetration_pct']:.4f}%)\n\n"
                    f"Highest Penetration:\n{s3.iloc[0]['state']}\n"
                    f"({s3.iloc[0]['penetration_pct']:.4f}%)",
                    ha="center", va="center", fontsize=12,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF2FF"))

    plt.tight_layout()
    save(fig, "bc3_insurance.png")
    for df, name in [(s1,"bc3_s1_top_states.csv"), (s2,"bc3_s2_trend.csv"),
                     (s3,"bc3_s3_penetration.csv"), (s4,"bc3_s4_low_penetration.csv"),
                     (s5,"bc3_s5_yoy.csv")]:
        save_csv(df, name)

    return s1, s2, s3, s4, s5


# ══════════════════════════════════════════════════════════════════════════════
# BC4 — Market Expansion (5 Scenarios)
# ══════════════════════════════════════════════════════════════════════════════

def bc4_market_expansion():
    section("BC4 · Transaction Analysis for Market Expansion")

    # S1 — State volume vs avg value
    s1 = run_query("""
        SELECT state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount,
               ROUND(SUM(transaction_amount) /
                     NULLIF(SUM(transaction_count), 0), 2) AS avg_txn_value
        FROM   aggregated_transaction
        GROUP  BY state
        ORDER  BY total_count DESC
    """)

    # S2 — Top 15 districts by transaction amount
    s2 = run_query("""
        SELECT district, state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   map_transaction
        GROUP  BY district, state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # S3 — YoY growth by state
    s3 = run_query("""
        SELECT a.state,
               ROUND((a.total_amount - b.total_amount) /
                     NULLIF(b.total_amount, 0) * 100, 2) AS yoy_growth_pct
        FROM (
            SELECT state, SUM(transaction_amount) AS total_amount
            FROM   aggregated_transaction
            WHERE  year = (SELECT MAX(year) FROM aggregated_transaction)
            GROUP  BY state
        ) a
        JOIN (
            SELECT state, SUM(transaction_amount) AS total_amount
            FROM   aggregated_transaction
            WHERE  year = (SELECT MAX(year) - 1 FROM aggregated_transaction)
            GROUP  BY state
        ) b ON a.state = b.state
        ORDER  BY yoy_growth_pct DESC
        LIMIT  15
    """)

    # S4 — Top 10 pin codes by transaction amount
    s4 = run_query("""
        SELECT entity_name AS pincode, state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   top_transaction
        WHERE  entity_type = 'pincode'
        GROUP  BY entity_name, state
        ORDER  BY total_amount DESC
        LIMIT  10
    """)

    # S5 — Quarter-wise transaction comparison: Q1 vs Q3
    s5 = run_query("""
        SELECT state,
               SUM(CASE WHEN quarter = 1 THEN transaction_amount ELSE 0 END) AS q1_amount,
               SUM(CASE WHEN quarter = 3 THEN transaction_amount ELSE 0 END) AS q3_amount,
               ROUND((SUM(CASE WHEN quarter = 3 THEN transaction_amount ELSE 0 END) -
                      SUM(CASE WHEN quarter = 1 THEN transaction_amount ELSE 0 END)) /
                     NULLIF(SUM(CASE WHEN quarter = 1 THEN transaction_amount ELSE 0 END), 0)
                     * 100, 2) AS q1_to_q3_growth
        FROM   aggregated_transaction
        WHERE  year = (SELECT MAX(year) FROM aggregated_transaction)
        GROUP  BY state
        ORDER  BY q1_to_q3_growth DESC
        LIMIT  15
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle("BC4 · Market Expansion — 5 Scenarios", fontsize=15, fontweight="bold")

    # S1 scatter
    axes[0, 0].scatter(s1["total_count"] / 1e6, s1["avg_txn_value"] / 1e3,
                       c=PAL[0], s=80, alpha=0.7)
    for _, r in s1.head(5).iterrows():
        axes[0, 0].annotate(r["state"][:8],
                            (r["total_count"] / 1e6, r["avg_txn_value"] / 1e3), fontsize=7)
    axes[0, 0].set_title("S1: Volume vs Avg Value by State", fontweight="bold")
    axes[0, 0].set_xlabel("Transactions (Millions)")
    axes[0, 0].set_ylabel("Avg Value (₹ Thousands)")

    axes[0, 1].barh(s2["district"], s2["total_amount"] / 1e7, color=PAL[1], alpha=0.85)
    axes[0, 1].set_title("S2: Top 15 Districts by Amount", fontweight="bold")
    axes[0, 1].invert_yaxis()

    colors_s3 = [PAL[2] if v >= 0 else COLORS["danger"]
                 for v in s3["yoy_growth_pct"]] if not s3.empty else PAL[2]
    axes[0, 2].barh(s3["state"] if not s3.empty else [],
                    s3["yoy_growth_pct"] if not s3.empty else [],
                    color=colors_s3, alpha=0.85)
    axes[0, 2].axvline(0, color="black", lw=0.8)
    axes[0, 2].set_title("S3: YoY Growth by State", fontweight="bold")
    axes[0, 2].invert_yaxis()

    if not s4.empty:
        axes[1, 0].barh(s4["pincode"].astype(str), s4["total_amount"] / 1e7,
                        color=PAL[3], alpha=0.85)
        axes[1, 0].set_title("S4: Top 10 Pin Codes by Amount", fontweight="bold")
        axes[1, 0].invert_yaxis()

    if not s5.empty:
        x = range(len(s5))
        w = 0.35
        axes[1, 1].bar([i - w/2 for i in x], s5["q1_amount"] / 1e7,
                       width=w, label="Q1", color=PAL[0], alpha=0.85)
        axes[1, 1].bar([i + w/2 for i in x], s5["q3_amount"] / 1e7,
                       width=w, label="Q3", color=PAL[4], alpha=0.85)
        axes[1, 1].set_xticks(list(x))
        axes[1, 1].set_xticklabels(s5["state"].tolist(), rotation=45, ha="right", fontsize=7)
        axes[1, 1].set_title("S5: Q1 vs Q3 Transaction Amount", fontweight="bold")
        axes[1, 1].legend()

    axes[1, 2].axis("off")
    top_dist = s2.iloc[0]
    axes[1, 2].text(0.5, 0.5,
                    f"BC4 Summary\n\n"
                    f"Highest Volume:\n{s1.nlargest(1,'total_count').iloc[0]['state']}\n\n"
                    f"Top District:\n{top_dist['district']}\n({top_dist['state']})\n"
                    f"₹{top_dist['total_amount']/1e7:.0f} Cr\n\n"
                    f"Fastest Growing:\n{s3.iloc[0]['state'] if not s3.empty else 'N/A'}\n"
                    f"({s3.iloc[0]['yoy_growth_pct'] if not s3.empty else 0:.1f}%)",
                    ha="center", va="center", fontsize=12,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF2FF"))

    plt.tight_layout()
    save(fig, "bc4_market_expansion.png")
    for df, name in [(s1,"bc4_s1_vol_value.csv"), (s2,"bc4_s2_districts.csv"),
                     (s3,"bc4_s3_yoy.csv"), (s4,"bc4_s4_pincodes.csv"),
                     (s5,"bc4_s5_q1_q3.csv")]:
        save_csv(df, name)

    return s1, s2, s3, s4, s5


# ══════════════════════════════════════════════════════════════════════════════
# BC5 — User Growth Strategy (5 Scenarios)
# ══════════════════════════════════════════════════════════════════════════════

def bc5_user_growth():
    section("BC5 · User Engagement & Growth Strategy")

    # S1 — Registered users per state
    s1 = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens
        FROM   map_user
        GROUP  BY state
        ORDER  BY total_registered DESC
        LIMIT  15
    """)

    # S2 — Dormant users (open ratio < 1.0)
    s2 = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens,
               ROUND(SUM(app_opens) /
                     NULLIF(SUM(registered_users), 0), 3) AS open_ratio
        FROM   map_user
        GROUP  BY state
        HAVING open_ratio < 1.0
        ORDER  BY total_registered DESC
        LIMIT  10
    """)

    # S3 — Top 15 districts by registered users
    s3 = run_query("""
        SELECT district, state,
               SUM(registered_users) AS total_registered
        FROM   map_user
        GROUP  BY district, state
        ORDER  BY total_registered DESC
        LIMIT  15
    """)

    # S4 — Registration vs App Opens trend
    s4 = run_query("""
        SELECT year, quarter,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens
        FROM   map_user
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    s4["period"] = s4["year"].astype(str) + "-Q" + s4["quarter"].astype(str)

    # S5 — Top 10 pin codes by registered users
    s5 = run_query("""
        SELECT entity_name AS pincode, state,
               SUM(registered_users) AS total_registered
        FROM   top_user
        WHERE  entity_type = 'pincode'
        GROUP  BY entity_name, state
        ORDER  BY total_registered DESC
        LIMIT  10
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle("BC5 · User Growth Strategy — 5 Scenarios", fontsize=15, fontweight="bold")

    axes[0, 0].barh(s1["state"], s1["total_registered"] / 1e6, color=PAL[0], alpha=0.85)
    axes[0, 0].set_title("S1: Registered Users by State", fontweight="bold")
    axes[0, 0].set_xlabel("Users (Millions)")
    axes[0, 0].invert_yaxis()

    if not s2.empty:
        axes[0, 1].scatter(s2["total_registered"] / 1e6, s2["open_ratio"],
                           s=100, c=PAL[4], alpha=0.8)
        for _, r in s2.iterrows():
            axes[0, 1].annotate(r["state"][:10],
                                (r["total_registered"] / 1e6, r["open_ratio"]), fontsize=7)
        axes[0, 1].set_title("S2: Dormant States (Open Ratio < 1.0)", fontweight="bold")
        axes[0, 1].set_xlabel("Registered Users (Millions)")
        axes[0, 1].set_ylabel("Open Ratio")

    axes[0, 2].barh(s3["district"], s3["total_registered"] / 1e6, color=PAL[2], alpha=0.85)
    axes[0, 2].set_title("S3: Top 15 Districts by Registered Users", fontweight="bold")
    axes[0, 2].invert_yaxis()

    axes[1, 0].plot(s4["period"], s4["total_registered"] / 1e6,
                    "o-", color=PAL[3], lw=2, ms=5, label="Registered")
    axes[1, 0].plot(s4["period"], s4["total_opens"] / 1e6,
                    "s--", color=PAL[1], lw=2, ms=5, label="App Opens")
    axes[1, 0].set_xticks(range(len(s4)))
    axes[1, 0].set_xticklabels(s4["period"], rotation=45, ha="right", fontsize=7)
    axes[1, 0].set_title("S4: Registration vs App Opens Trend", fontweight="bold")
    axes[1, 0].set_ylabel("Count (Millions)")
    axes[1, 0].legend()

    if not s5.empty:
        axes[1, 1].barh(s5["pincode"].astype(str), s5["total_registered"] / 1e6,
                        color=PAL[5], alpha=0.85)
        axes[1, 1].set_title("S5: Top 10 Pin Codes by Registered Users", fontweight="bold")
        axes[1, 1].invert_yaxis()

    axes[1, 2].axis("off")
    axes[1, 2].text(0.5, 0.5,
                    f"BC5 Summary\n\n"
                    f"Most Users:\n{s1.iloc[0]['state']}\n"
                    f"({s1.iloc[0]['total_registered']/1e6:.1f}M)\n\n"
                    f"Dormant States: {len(s2)}\n\n"
                    f"Top District:\n{s3.iloc[0]['district']}\n"
                    f"({s3.iloc[0]['total_registered']/1e6:.2f}M users)",
                    ha="center", va="center", fontsize=12,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF2FF"))

    plt.tight_layout()
    save(fig, "bc5_user_growth.png")
    for df, name in [(s1,"bc5_s1_state_users.csv"), (s2,"bc5_s2_dormant.csv"),
                     (s3,"bc5_s3_districts.csv"), (s4,"bc5_s4_trend.csv"),
                     (s5,"bc5_s5_pincodes.csv")]:
        save_csv(df, name)

    return s1, s2, s3, s4, s5


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("\n🚀 VoxPop / PhonePe — 5 Business Cases × 5 Scenarios = 25 SQL Queries")

    bc1 = bc1_transaction_dynamics()
    bc2 = bc2_device_engagement()
    bc3 = bc3_insurance()
    bc4 = bc4_market_expansion()
    bc5 = bc5_user_growth()

    print("\n" + "=" * 65)
    print("  ✅ All 25 scenarios complete!")
    print(f"  📁 Plots → {PLOTS_DIR}")
    print(f"  📁 CSVs  → {OUTPUT_DIR}")
    print("=" * 65)

    return bc1, bc2, bc3, bc4, bc5


if __name__ == "__main__":
    main()
