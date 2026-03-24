"""
03_business_cases.py — 5 Business Case Studies
=================================================
Executes SQL queries for each business case, generates visualisations,
and prints key insights.

Business Cases:
  BC1 — Transaction Dynamics (states / quarters)
  BC2 — Device Dominance & User Engagement
  BC3 — Insurance Penetration & Growth
  BC4 — Transaction Analysis for Market Expansion
  BC5 — User Engagement & Growth Strategy

Usage:
    python 03_business_cases.py
"""

import os
import warnings
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

from db_utils import run_query
from config import COLORS, PLOTS_DIR

warnings.filterwarnings("ignore")
os.makedirs(PLOTS_DIR, exist_ok=True)

PAL   = COLORS["palette"]
PUR   = COLORS["primary"]
BLUE  = COLORS["secondary"]


def save(fig, name):
    path = os.path.join(PLOTS_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✅ Saved → {path}")


def fmt_cr(x):
    """Format large numbers as Crores (Indian standard)."""
    return f"₹{x/1e7:.1f}Cr"


def section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


# ══════════════════════════════════════════════════════════════════════════════
# BC1 — Transaction Dynamics (States / Quarters)
# ══════════════════════════════════════════════════════════════════════════════

def bc1_transaction_dynamics():
    section("BC1 · Transaction Dynamics (States / Quarters)")

    # Q1 — Total transaction amount by state (all time)
    df_state = run_query("""
        SELECT state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # Q2 — Quarterly trend (all states combined)
    df_trend = run_query("""
        SELECT year, quarter,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    df_trend["period"] = df_trend["year"].astype(str) + "-Q" + df_trend["quarter"].astype(str)

    # Q3 — Transaction type breakdown
    df_type = run_query("""
        SELECT transaction_type,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   aggregated_transaction
        GROUP  BY transaction_type
        ORDER  BY total_amount DESC
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(1, 3, figsize=(22, 7))
    fig.suptitle("BC1 · Transaction Dynamics", fontsize=15, fontweight="bold")

    # Top states bar
    axes[0].barh(df_state["state"], df_state["total_amount"] / 1e7,
                 color=PAL[0], alpha=0.85)
    axes[0].set_xlabel("Total Amount (₹ Crores)")
    axes[0].set_title("Top 15 States by Transaction Amount", fontweight="bold")
    axes[0].invert_yaxis()

    # Quarterly trend line
    axes[1].plot(df_trend["period"], df_trend["total_amount"] / 1e7,
                 "o-", color=PAL[1], lw=2.5, ms=5)
    axes[1].fill_between(range(len(df_trend)), df_trend["total_amount"] / 1e7,
                          alpha=0.15, color=PAL[1])
    axes[1].set_xticks(range(len(df_trend)))
    axes[1].set_xticklabels(df_trend["period"], rotation=45, ha="right", fontsize=7)
    axes[1].set_ylabel("Total Amount (₹ Crores)")
    axes[1].set_title("Quarterly Transaction Trend", fontweight="bold")

    # Transaction type pie
    axes[2].pie(df_type["total_amount"], labels=df_type["transaction_type"],
                colors=PAL[:len(df_type)], autopct="%1.1f%%", startangle=140,
                pctdistance=0.8)
    axes[2].set_title("Transaction Type Share", fontweight="bold")

    plt.tight_layout()
    save(fig, "bc1_transaction_dynamics.png")

    print("\n  📊 Key Insights:")
    top = df_state.iloc[0]
    print(f"    • Top state: {top['state']} (₹{top['total_amount']/1e7:.0f} Cr)")
    print(f"    • Transaction types: {len(df_type)}")
    top_type = df_type.iloc[0]
    print(f"    • Dominant type: {top_type['transaction_type']} ({top_type['total_amount']/df_type['total_amount'].sum()*100:.1f}%)")

    return df_state, df_trend, df_type


# ══════════════════════════════════════════════════════════════════════════════
# BC2 — Device Dominance & User Engagement
# ══════════════════════════════════════════════════════════════════════════════

def bc2_device_dominance():
    section("BC2 · Device Dominance & User Engagement")

    # Q1 — Top device brands by registered users
    df_brand = run_query("""
        SELECT brand,
               SUM(user_count)      AS total_users,
               AVG(user_percentage) AS avg_percentage
        FROM   aggregated_user
        WHERE  brand IS NOT NULL
        GROUP  BY brand
        ORDER  BY total_users DESC
        LIMIT  10
    """)

    # Q2 — App opens vs registered users by state
    df_engage = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens,
               ROUND(SUM(app_opens) / NULLIF(SUM(registered_users), 0), 2) AS engagement_ratio
        FROM   map_user
        GROUP  BY state
        ORDER  BY engagement_ratio DESC
        LIMIT  15
    """)

    # Q3 — User growth over time
    df_growth = run_query("""
        SELECT year, quarter,
               SUM(user_count) AS total_users
        FROM   aggregated_user
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    df_growth["period"] = df_growth["year"].astype(str) + "-Q" + df_growth["quarter"].astype(str)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(1, 3, figsize=(22, 7))
    fig.suptitle("BC2 · Device Dominance & User Engagement", fontsize=15, fontweight="bold")

    # Top brands
    colors = [PAL[i % len(PAL)] for i in range(len(df_brand))]
    axes[0].bar(df_brand["brand"], df_brand["total_users"] / 1e6,
                color=colors, edgecolor="white")
    axes[0].set_xlabel("Device Brand")
    axes[0].set_ylabel("Users (Millions)")
    axes[0].set_title("Top 10 Device Brands", fontweight="bold")
    axes[0].tick_params(axis="x", rotation=45)

    # Engagement ratio by state
    axes[1].barh(df_engage["state"], df_engage["engagement_ratio"],
                 color=PAL[2], alpha=0.85)
    axes[1].set_xlabel("App Opens / Registered User")
    axes[1].set_title("User Engagement Ratio by State", fontweight="bold")
    axes[1].invert_yaxis()

    # Growth trend
    axes[2].plot(df_growth["period"], df_growth["total_users"] / 1e6,
                 "s-", color=PAL[3], lw=2.5, ms=5)
    axes[2].fill_between(range(len(df_growth)), df_growth["total_users"] / 1e6,
                          alpha=0.15, color=PAL[3])
    axes[2].set_xticks(range(len(df_growth)))
    axes[2].set_xticklabels(df_growth["period"], rotation=45, ha="right", fontsize=7)
    axes[2].set_ylabel("Users (Millions)")
    axes[2].set_title("User Growth Over Time", fontweight="bold")

    plt.tight_layout()
    save(fig, "bc2_device_engagement.png")

    print("\n  📊 Key Insights:")
    top_brand = df_brand.iloc[0]
    print(f"    • Dominant brand: {top_brand['brand']} ({top_brand['total_users']/1e6:.1f}M users)")
    top_eng = df_engage.iloc[0]
    print(f"    • Highest engagement state: {top_eng['state']} (ratio: {top_eng['engagement_ratio']})")

    return df_brand, df_engage, df_growth


# ══════════════════════════════════════════════════════════════════════════════
# BC3 — Insurance Penetration & Growth
# ══════════════════════════════════════════════════════════════════════════════

def bc3_insurance_penetration():
    section("BC3 · Insurance Penetration & Growth")

    # Q1 — Top states by insurance transaction amount
    df_state = run_query("""
        SELECT state,
               SUM(insurance_count)  AS total_count,
               SUM(insurance_amount) AS total_amount
        FROM   aggregated_insurance
        GROUP  BY state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # Q2 — Insurance growth trend
    df_trend = run_query("""
        SELECT year, quarter,
               SUM(insurance_count)  AS total_count,
               SUM(insurance_amount) AS total_amount
        FROM   aggregated_insurance
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    df_trend["period"] = df_trend["year"].astype(str) + "-Q" + df_trend["quarter"].astype(str)

    # Q3 — Low-penetration states (potential markets)
    df_low = run_query("""
        SELECT ai.state,
               SUM(ai.insurance_amount) AS insurance_amount,
               SUM(at2.transaction_amount) AS txn_amount,
               ROUND(SUM(ai.insurance_amount) /
                     NULLIF(SUM(at2.transaction_amount), 0) * 100, 4) AS penetration_pct
        FROM   aggregated_insurance ai
        JOIN   aggregated_transaction at2
               ON ai.state = at2.state
               AND ai.year = at2.year
               AND ai.quarter = at2.quarter
        GROUP  BY ai.state
        ORDER  BY penetration_pct ASC
        LIMIT  10
    """)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(1, 3, figsize=(22, 7))
    fig.suptitle("BC3 · Insurance Penetration & Growth", fontsize=15, fontweight="bold")

    axes[0].barh(df_state["state"], df_state["total_amount"] / 1e7,
                 color=PAL[4], alpha=0.85)
    axes[0].set_xlabel("Insurance Amount (₹ Crores)")
    axes[0].set_title("Top 15 States — Insurance Amount", fontweight="bold")
    axes[0].invert_yaxis()

    axes[1].bar(df_trend["period"], df_trend["total_count"] / 1e6,
                color=PAL[5], alpha=0.85)
    axes[1].set_ylabel("Insurance Transactions (Millions)")
    axes[1].set_title("Insurance Growth Trend", fontweight="bold")
    axes[1].tick_params(axis="x", rotation=45)

    axes[2].barh(df_low["state"], df_low["penetration_pct"],
                 color=PAL[6], alpha=0.85)
    axes[2].set_xlabel("Insurance Penetration (%)")
    axes[2].set_title("Low-Penetration States (Opportunities)", fontweight="bold")
    axes[2].invert_yaxis()

    plt.tight_layout()
    save(fig, "bc3_insurance_penetration.png")

    print("\n  📊 Key Insights:")
    top = df_state.iloc[0]
    print(f"    • Top insurance state: {top['state']} (₹{top['total_amount']/1e7:.0f} Cr)")
    low = df_low.iloc[0]
    print(f"    • Lowest penetration: {low['state']} ({low['penetration_pct']:.4f}%)")

    return df_state, df_trend, df_low


# ══════════════════════════════════════════════════════════════════════════════
# BC4 — Transaction Analysis for Market Expansion
# ══════════════════════════════════════════════════════════════════════════════

def bc4_market_expansion():
    section("BC4 · Transaction Analysis for Market Expansion")

    # Q1 — State-level transaction volume vs value (bubble context)
    df_state = run_query("""
        SELECT state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount,
               ROUND(SUM(transaction_amount) /
                     NULLIF(SUM(transaction_count), 0), 2) AS avg_txn_value
        FROM   aggregated_transaction
        GROUP  BY state
        ORDER  BY total_count DESC
    """)

    # Q2 — Top districts by transaction amount
    df_district = run_query("""
        SELECT district, state,
               SUM(transaction_count)  AS total_count,
               SUM(transaction_amount) AS total_amount
        FROM   map_transaction
        GROUP  BY district, state
        ORDER  BY total_amount DESC
        LIMIT  15
    """)

    # Q3 — YoY growth by state (compare latest 2 years)
    df_yoy = run_query("""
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
    fig, axes = plt.subplots(1, 3, figsize=(22, 7))
    fig.suptitle("BC4 · Transaction Analysis for Market Expansion", fontsize=15, fontweight="bold")

    # Scatter: count vs avg value
    axes[0].scatter(df_state["total_count"] / 1e6, df_state["avg_txn_value"] / 1e3,
                    c=PAL[0], s=80, alpha=0.7)
    for _, r in df_state.head(5).iterrows():
        axes[0].annotate(r["state"][:8],
                         (r["total_count"] / 1e6, r["avg_txn_value"] / 1e3),
                         fontsize=7, ha="left")
    axes[0].set_xlabel("Total Transactions (Millions)")
    axes[0].set_ylabel("Avg Transaction Value (₹ Thousands)")
    axes[0].set_title("Volume vs Avg Value by State", fontweight="bold")

    # Top districts
    axes[1].barh(df_district["district"], df_district["total_amount"] / 1e7,
                 color=PAL[1], alpha=0.85)
    axes[1].set_xlabel("Transaction Amount (₹ Crores)")
    axes[1].set_title("Top 15 Districts by Amount", fontweight="bold")
    axes[1].invert_yaxis()

    # YoY growth
    colors = [PAL[2] if v >= 0 else COLORS["danger"] for v in df_yoy["yoy_growth_pct"]]
    axes[2].barh(df_yoy["state"], df_yoy["yoy_growth_pct"], color=colors, alpha=0.85)
    axes[2].axvline(0, color="black", lw=0.8)
    axes[2].set_xlabel("YoY Growth (%)")
    axes[2].set_title("YoY Transaction Growth by State", fontweight="bold")
    axes[2].invert_yaxis()

    plt.tight_layout()
    save(fig, "bc4_market_expansion.png")

    print("\n  📊 Key Insights:")
    top_state = df_state.iloc[0]
    print(f"    • Highest volume state: {top_state['state']} ({top_state['total_count']/1e6:.1f}M transactions)")
    top_dist = df_district.iloc[0]
    print(f"    • Top district: {top_dist['district']} ({top_dist['state']}) — ₹{top_dist['total_amount']/1e7:.0f} Cr")
    if len(df_yoy):
        top_grow = df_yoy.iloc[0]
        print(f"    • Fastest growing state: {top_grow['state']} ({top_grow['yoy_growth_pct']}%)")

    return df_state, df_district, df_yoy


# ══════════════════════════════════════════════════════════════════════════════
# BC5 — User Engagement & Growth Strategy
# ══════════════════════════════════════════════════════════════════════════════

def bc5_user_engagement():
    section("BC5 · User Engagement & Growth Strategy")

    # Q1 — Registered users per state
    df_users = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens
        FROM   map_user
        GROUP  BY state
        ORDER  BY total_registered DESC
        LIMIT  15
    """)

    # Q2 — Dormant users (high registration, low opens)
    df_dormant = run_query("""
        SELECT state,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens,
               ROUND(SUM(app_opens) / NULLIF(SUM(registered_users), 0), 3) AS open_ratio
        FROM   map_user
        GROUP  BY state
        HAVING open_ratio < 1.0
        ORDER  BY total_registered DESC
        LIMIT  10
    """)

    # Q3 — Top districts by registered users
    df_district = run_query("""
        SELECT district, state,
               SUM(registered_users) AS total_registered
        FROM   map_user
        GROUP  BY district, state
        ORDER  BY total_registered DESC
        LIMIT  15
    """)

    # Q4 — User registration trend
    df_trend = run_query("""
        SELECT year, quarter,
               SUM(registered_users) AS total_registered,
               SUM(app_opens)        AS total_opens
        FROM   map_user
        GROUP  BY year, quarter
        ORDER  BY year, quarter
    """)
    df_trend["period"] = df_trend["year"].astype(str) + "-Q" + df_trend["quarter"].astype(str)

    # ── Plots ──────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(2, 2, figsize=(18, 12))
    fig.suptitle("BC5 · User Engagement & Growth Strategy", fontsize=15, fontweight="bold")

    # Registered users bar
    axes[0, 0].barh(df_users["state"], df_users["total_registered"] / 1e6,
                    color=PAL[0], alpha=0.85)
    axes[0, 0].set_xlabel("Registered Users (Millions)")
    axes[0, 0].set_title("Top 15 States — Registered Users", fontweight="bold")
    axes[0, 0].invert_yaxis()

    # Dormant users
    axes[0, 1].scatter(df_dormant["total_registered"] / 1e6,
                        df_dormant["open_ratio"],
                        s=100, c=PAL[4], alpha=0.8)
    for _, r in df_dormant.iterrows():
        axes[0, 1].annotate(r["state"][:10],
                             (r["total_registered"] / 1e6, r["open_ratio"]),
                             fontsize=7)
    axes[0, 1].set_xlabel("Registered Users (Millions)")
    axes[0, 1].set_ylabel("App Opens / Registered User")
    axes[0, 1].set_title("Dormant User Identification", fontweight="bold")

    # Top districts
    axes[1, 0].barh(df_district["district"], df_district["total_registered"] / 1e6,
                    color=PAL[2], alpha=0.85)
    axes[1, 0].set_xlabel("Registered Users (Millions)")
    axes[1, 0].set_title("Top 15 Districts — User Registration", fontweight="bold")
    axes[1, 0].invert_yaxis()

    # Growth trend
    axes[1, 1].plot(df_trend["period"], df_trend["total_registered"] / 1e6,
                    "o-", color=PAL[3], lw=2.5, ms=5, label="Registered")
    axes[1, 1].plot(df_trend["period"], df_trend["total_opens"] / 1e6,
                    "s--", color=PAL[1], lw=2, ms=5, label="App Opens")
    axes[1, 1].set_xticks(range(len(df_trend)))
    axes[1, 1].set_xticklabels(df_trend["period"], rotation=45, ha="right", fontsize=7)
    axes[1, 1].set_ylabel("Count (Millions)")
    axes[1, 1].set_title("Registration vs App Opens Trend", fontweight="bold")
    axes[1, 1].legend()

    plt.tight_layout()
    save(fig, "bc5_user_engagement.png")

    print("\n  📊 Key Insights:")
    top = df_users.iloc[0]
    print(f"    • Most registered state: {top['state']} ({top['total_registered']/1e6:.1f}M users)")
    print(f"    • Dormant states identified: {len(df_dormant)}")
    top_dist = df_district.iloc[0]
    print(f"    • Top district: {top_dist['district']} ({top_dist['total_registered']/1e6:.2f}M users)")

    return df_users, df_dormant, df_district, df_trend


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("\n🚀 Running 5 Business Case Studies — PhonePe Transaction Insights")

    results = {}
    results["bc1"] = bc1_transaction_dynamics()
    results["bc2"] = bc2_device_dominance()
    results["bc3"] = bc3_insurance_penetration()
    results["bc4"] = bc4_market_expansion()
    results["bc5"] = bc5_user_engagement()

    print("\n" + "=" * 60)
    print("  ✅ All 5 business case studies complete!")
    print(f"  📁 Plots saved to: {PLOTS_DIR}")
    print("=" * 60)

    return results


if __name__ == "__main__":
    main()
