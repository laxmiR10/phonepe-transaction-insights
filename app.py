"""
app.py — PhonePe Transaction Insights · Streamlit Dashboard (v2)
=================================================================
Displays all 5 Business Cases × 5 Scenarios = 25 SQL analyses.

Run:
    streamlit run app.py
"""

import os
import warnings
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from db_utils import run_query, get_table_counts
from config import COLORS

warnings.filterwarnings("ignore")
PAL = COLORS["palette"]

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PhonePe Transaction Insights",
    page_icon="💜",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Space Mono', monospace; }
section[data-testid="stSidebar"] { background: #1a0533; }
section[data-testid="stSidebar"] * { color: #f0f0f0 !important; }
.scenario-header {
    background: linear-gradient(90deg, #5C2D91 0%, #7B3FC4 100%);
    color: white; padding: 8px 16px; border-radius: 8px;
    font-weight: 600; margin-bottom: 12px;
}
.stButton > button { background: #5C2D91; color: white; border: none;
    border-radius: 6px; font-weight: 700; padding: 8px 22px; }
.stButton > button:hover { background: #7B3FC4; color: white; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def scenario_header(num, title):
    st.markdown(f'<div class="scenario-header">📌 Scenario {num}: {title}</div>',
                unsafe_allow_html=True)

def bar_h(df, x, y, title, color_scale=["#5C2D91","#00BAF2"], height=420):
    fig = px.bar(df, x=x, y=y, orientation="h", title=title,
                 color=x, color_continuous_scale=color_scale)
    fig.update_layout(yaxis=dict(autorange="reversed"), height=height,
                      paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
    return fig

def line_chart(df, x, y, title, color="#5C2D91"):
    fig = px.line(df, x=x, y=y, title=title, markers=True,
                  color_discrete_sequence=[color])
    fig.update_traces(fill="tozeroy", fillcolor=f"rgba(92,45,145,0.1)")
    fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="#F8F9FA")
    return fig

# India state name mapping — PhonePe uses lowercase-hyphenated names;
# Plotly's India GeoJSON uses Title Case names.
# ── India GeoJSON (cached) ────────────────────────────────────────────────────
@st.cache_data(show_spinner="Loading India map …")
def load_geojson():
    url = "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson"
    try:
        r = requests.get(url, timeout=15)
        return r.json()
    except Exception:
        return None


# ── State name normaliser ─────────────────────────────────────────────────────
STATE_MAP = {
    "andaman-&-nicobar-islands": "Andaman & Nicobar Island",
    "andhra-pradesh":            "Andhra Pradesh",
    "arunachal-pradesh":         "Arunachal Pradesh",
    "assam":                     "Assam",
    "bihar":                     "Bihar",
    "chandigarh":                "Chandigarh",
    "chhattisgarh":              "Chhattisgarh",
    "dadra-&-nagar-haveli-&-daman-&-diu": "Dadra and Nagar Haveli and Daman and Diu",
    "delhi":                     "Delhi",
    "goa":                       "Goa",
    "gujarat":                   "Gujarat",
    "haryana":                   "Haryana",
    "himachal-pradesh":          "Himachal Pradesh",
    "jammu-&-kashmir":           "Jammu & Kashmir",
    "jharkhand":                 "Jharkhand",
    "karnataka":                 "Karnataka",
    "kerala":                    "Kerala",
    "ladakh":                    "Ladakh",
    "lakshadweep":               "Lakshadweep",
    "madhya-pradesh":            "Madhya Pradesh",
    "maharashtra":               "Maharashtra",
    "manipur":                   "Manipur",
    "meghalaya":                 "Meghalaya",
    "mizoram":                   "Mizoram",
    "nagaland":                  "Nagaland",
    "odisha":                    "Odisha",
    "puducherry":                "Puducherry",
    "punjab":                    "Punjab",
    "rajasthan":                 "Rajasthan",
    "sikkim":                    "Sikkim",
    "tamil-nadu":                "Tamil Nadu",
    "telangana":                 "Telangana",
    "tripura":                   "Tripura",
    "uttar-pradesh":             "Uttar Pradesh",
    "uttarakhand":               "Uttarakhand",
    "west-bengal":               "West Bengal",
}

def normalise_state(df: pd.DataFrame) -> pd.DataFrame:
    """Map pulse slug names to GeoJSON display names."""
    df = df.copy()
    df["state"] = df["state"].str.lower().str.replace(" ", "-").map(STATE_MAP).fillna(df["state"])
    return df


# ── Choropleth helper ─────────────────────────────────────────────────────────
def choropleth(df, geojson, value_col, title, color_scale, label):
    if geojson is None:
        st.warning("Map unavailable — showing data table instead.")
        st.dataframe(df.sort_values(value_col, ascending=False),
                     use_container_width=True, hide_index=True)
        return
    fig = px.choropleth(
        df,
        geojson=geojson,
        featureidkey="properties.ST_NM",
        locations="state",
        color=value_col,
        color_continuous_scale=color_scale,
        title=title,
        labels={value_col: label},
        hover_name="state",
        hover_data={value_col: ":,.0f"},
    )
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(
        height=580,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_colorbar=dict(title=label, thickness=15),
    )
    st.plotly_chart(fig, use_container_width=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 💜 PhonePe Insights")
    st.markdown("**25 Scenarios · 5 Business Cases**")
    st.markdown("---")
    page = st.radio("Navigation", [
        "🏠 Overview",
        "🗺️ Maps",
        "📊 BC1 · Transaction Dynamics",
        "📱 BC2 · Device & Engagement",
        "🛡️ BC3 · Insurance Penetration",
        "🗺️ BC4 · Market Expansion",
        "👥 BC5 · User Growth Strategy",
        "🔎 Data Explorer",
        "ℹ️ About",
    ])
    st.markdown("---")
    try:
        counts = get_table_counts()
        st.success(f"✅ DB Connected\n{sum(counts.values()):,} rows")
    except Exception as e:
        st.error(f"❌ DB Error\n{e}")


# ══════════════════════════════════════════════════════════════════════════════
# OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if "🏠 Overview" in page:
    st.title("💜 PhonePe Transaction Insights")
    st.caption("25 SQL Scenarios across 5 Business Cases · Star Schema · MySQL")

    try:
        kpi = run_query("""
            SELECT SUM(transaction_count) AS txns,
                   SUM(transaction_amount) AS amount,
                   COUNT(DISTINCT state) AS states,
                   COUNT(DISTINCT transaction_type) AS types
            FROM aggregated_transaction
        """)
        r = kpi.iloc[0]
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total Transactions", f"{r['txns']/1e9:.2f}B")
        c2.metric("Total Amount",       f"₹{r['amount']/1e12:.2f}T")
        c3.metric("States Covered",     f"{int(r['states'])}")
        c4.metric("Payment Types",      f"{int(r['types'])}")

        st.markdown("---")
        st.markdown("### 📋 Business Case Coverage")
        bcs = {
            "BC1 · Transaction Dynamics":    ["Top 15 states","Quarterly trend","Type breakdown","Avg txn value","YoY growth"],
            "BC2 · Device & Engagement":     ["Top 10 brands","Engagement ratio","User growth","Brand by year","Dormant states"],
            "BC3 · Insurance Penetration":   ["Top states","Growth trend","Penetration %","Low-penetration","YoY growth"],
            "BC4 · Market Expansion":        ["Volume vs value","Top districts","YoY growth","Top pincodes","Q1 vs Q3"],
            "BC5 · User Growth Strategy":    ["State registrations","Dormant users","Top districts","Reg vs Opens","Top pincodes"],
        }
        cols = st.columns(5)
        for col, (bc, scenarios) in zip(cols, bcs.items()):
            with col:
                st.markdown(f"**{bc}**")
                for s in scenarios:
                    st.markdown(f"✅ {s}")

        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### Top 10 States by Amount")
            df = run_query("""
                SELECT state, SUM(transaction_amount) AS amount
                FROM aggregated_transaction GROUP BY state ORDER BY amount DESC LIMIT 10
            """)
            fig = px.bar(df, x="amount", y="state", orientation="h",
                         color="amount", color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=400,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("### Transaction Type Distribution")
            df2 = run_query("""
                SELECT transaction_type, SUM(transaction_amount) AS amount
                FROM aggregated_transaction GROUP BY transaction_type
            """)
            fig2 = px.pie(df2, values="amount", names="transaction_type",
                          color_discrete_sequence=PAL, hole=0.4)
            fig2.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")
        st.info("Run the pipeline scripts first.")



# ══════════════════════════════════════════════════════════════════════════════
# MAPS PAGE
# ══════════════════════════════════════════════════════════════════════════════
elif "🗺️ Maps" in page:
    st.title("🗺️ India Maps")
    st.caption("Geographical visualisation of PhonePe data across all states")
    st.markdown("---")

    geojson = load_geojson()

    map_type = st.radio("Select Map", [
        "💰 Transaction Amount by State",
        "🔢 Transaction Count by State",
        "👥 Registered Users by State",
        "📱 App Opens by State",
        "🛡️ Insurance Amount by State",
        "📊 Avg Transaction Value by State",
    ], horizontal=True)

    years = run_query("SELECT DISTINCT year FROM aggregated_transaction ORDER BY year")["year"].tolist()
    col1, col2 = st.columns([1, 1])
    with col1:
        sel_year = st.selectbox("Year", ["All"] + [str(y) for y in years])
    with col2:
        sel_quarter = st.selectbox("Quarter", ["All", "1", "2", "3", "4"])

    where_parts = []
    if sel_year != "All":
        where_parts.append(f"year = {sel_year}")
    if sel_quarter != "All":
        where_parts.append(f"quarter = {sel_quarter}")
    where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    st.markdown("---")

    try:
        if "Transaction Amount" in map_type:
            df = run_query(f"""
                SELECT state, SUM(transaction_amount) AS value
                FROM aggregated_transaction {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Transaction Amount by State ({sel_year} / Q{sel_quarter})",
                       ["#EDE7F6", "#5C2D91"], "Amount (₹)")

        elif "Transaction Count" in map_type:
            df = run_query(f"""
                SELECT state, SUM(transaction_count) AS value
                FROM aggregated_transaction {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Transaction Count by State ({sel_year} / Q{sel_quarter})",
                       ["#E3F2FD", "#00BAF2"], "Count")

        elif "Registered Users" in map_type:
            df = run_query(f"""
                SELECT state, SUM(registered_users) AS value
                FROM map_user {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Registered Users by State ({sel_year} / Q{sel_quarter})",
                       ["#E8F5E9", "#2ECC71"], "Users")

        elif "App Opens" in map_type:
            df = run_query(f"""
                SELECT state, SUM(app_opens) AS value
                FROM map_user {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"App Opens by State ({sel_year} / Q{sel_quarter})",
                       ["#FFF8E1", "#F5A623"], "App Opens")

        elif "Insurance Amount" in map_type:
            df = run_query(f"""
                SELECT state, SUM(insurance_amount) AS value
                FROM aggregated_insurance {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Insurance Amount by State ({sel_year} / Q{sel_quarter})",
                       ["#FCE4EC", "#E74C3C"], "Insurance (₹)")

        elif "Avg Transaction Value" in map_type:
            df = run_query(f"""
                SELECT state,
                       ROUND(SUM(transaction_amount)/NULLIF(SUM(transaction_count),0), 2) AS value
                FROM aggregated_transaction {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Avg Transaction Value by State ({sel_year} / Q{sel_quarter})",
                       ["#F3E5F5", "#9B59B6"], "Avg Value (₹)")

        st.markdown("### State-wise Data")
        st.dataframe(df.sort_values("value", ascending=False).reset_index(drop=True),
                     use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode()
        st.download_button("⬇ Download CSV", csv, "map_data.csv", "text/csv")

    except Exception as e:
        st.error(f"Error loading map: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC1 — TRANSACTION DYNAMICS (5 scenarios)
# ══════════════════════════════════════════════════════════════════════════════
elif "BC1" in page:
    st.title("📊 BC1 · Transaction Dynamics")
    st.caption("5 scenarios exploring payment volumes, trends, and patterns across India")

    years = run_query("SELECT DISTINCT year FROM aggregated_transaction ORDER BY year")["year"].tolist()
    sel_year = st.selectbox("Filter by Year (applies to S1 & S3)", ["All"] + [str(y) for y in years])
    where = f"WHERE year = {sel_year}" if sel_year != "All" else ""

    try:
        # S1
        scenario_header(1, "Top 15 States by Total Transaction Amount")
        s1 = run_query(f"""
            SELECT state, SUM(transaction_count) AS count, SUM(transaction_amount) AS amount
            FROM aggregated_transaction {where} GROUP BY state ORDER BY amount DESC LIMIT 15
        """)
        fig = px.bar(s1, x="amount", y="state", orientation="h", color="amount",
                     color_continuous_scale=["#5C2D91","#00BAF2"],
                     labels={"amount":"Amount (₹)","state":"State"})
        fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s1, use_container_width=True, hide_index=True)

        st.markdown("---")
        # S2
        scenario_header(2, "Quarterly Transaction Trend (All States Combined)")
        s2 = run_query("""
            SELECT year, quarter, SUM(transaction_amount) AS amount,
                   SUM(transaction_count) AS count
            FROM aggregated_transaction GROUP BY year, quarter ORDER BY year, quarter
        """)
        s2["period"] = s2["year"].astype(str) + "-Q" + s2["quarter"].astype(str)
        col1, col2 = st.columns(2)
        with col1:
            fig = px.line(s2, x="period", y="amount", markers=True,
                          title="Amount Over Time", color_discrete_sequence=["#5C2D91"])
            fig.update_traces(fill="tozeroy", fillcolor="rgba(92,45,145,0.1)")
            fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(s2, x="period", y="count", title="Transaction Count Over Time",
                          color_discrete_sequence=["#00BAF2"])
            fig2.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s2, use_container_width=True, hide_index=True)

        st.markdown("---")
        # S3
        scenario_header(3, "Transaction Type Breakdown")
        s3 = run_query(f"""
            SELECT transaction_type, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount
            FROM aggregated_transaction {where}
            GROUP BY transaction_type ORDER BY amount DESC
        """)
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(s3, values="amount", names="transaction_type",
                         title="Share by Amount", color_discrete_sequence=PAL, hole=0.35)
            fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(s3, x="transaction_type", y="count",
                          title="Count by Payment Type", color_discrete_sequence=["#7B3FC4"])
            fig2.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s3, use_container_width=True, hide_index=True)

        st.markdown("---")
        # S4
        scenario_header(4, "Average Transaction Value per State")
        s4 = run_query("""
            SELECT state,
                   ROUND(SUM(transaction_amount)/NULLIF(SUM(transaction_count),0),2) AS avg_value,
                   SUM(transaction_count) AS total_count
            FROM aggregated_transaction GROUP BY state ORDER BY avg_value DESC LIMIT 15
        """)
        fig = px.bar(s4, x="avg_value", y="state", orientation="h",
                     color="avg_value", color_continuous_scale=["#F5A623","#5C2D91"],
                     labels={"avg_value":"Avg Value (₹)"})
        fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s4, use_container_width=True, hide_index=True)

        st.markdown("---")
        # S5
        scenario_header(5, "Year-on-Year Transaction Growth by State")
        s5 = run_query("""
            SELECT a.state,
                   ROUND((a.total_amount - b.total_amount)/NULLIF(b.total_amount,0)*100,2) AS yoy_pct
            FROM (SELECT state, SUM(transaction_amount) AS total_amount FROM aggregated_transaction
                  WHERE year=(SELECT MAX(year) FROM aggregated_transaction) GROUP BY state) a
            JOIN (SELECT state, SUM(transaction_amount) AS total_amount FROM aggregated_transaction
                  WHERE year=(SELECT MAX(year)-1 FROM aggregated_transaction) GROUP BY state) b
            ON a.state=b.state ORDER BY yoy_pct DESC LIMIT 15
        """)
        if not s5.empty:
            s5["color"] = s5["yoy_pct"].apply(lambda x: "Positive" if x >= 0 else "Negative")
            fig = px.bar(s5, x="yoy_pct", y="state", orientation="h", color="color",
                         color_discrete_map={"Positive":"#2ECC71","Negative":"#E74C3C"},
                         labels={"yoy_pct":"YoY Growth (%)"})
            fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                               paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
            with st.expander("📄 View Data"): st.dataframe(s5, use_container_width=True, hide_index=True)
        else:
            st.info("Need at least 2 years of data for YoY comparison.")

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC2 — DEVICE & ENGAGEMENT (5 scenarios)
# ══════════════════════════════════════════════════════════════════════════════
elif "BC2" in page:
    st.title("📱 BC2 · Device Dominance & User Engagement")
    st.caption("5 scenarios analysing device preferences and app engagement patterns")

    try:
        scenario_header(1, "Top 10 Device Brands by Registered Users")
        s1 = run_query("""
            SELECT brand, SUM(user_count) AS users FROM aggregated_user
            WHERE brand IS NOT NULL GROUP BY brand ORDER BY users DESC LIMIT 10
        """)
        fig = px.bar(s1, x="brand", y="users", color="users",
                     color_continuous_scale=["#5C2D91","#00BAF2"])
        fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s1, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(2, "App Engagement Ratio by State (App Opens / Registered Users)")
        s2 = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens,
                   ROUND(SUM(app_opens)/NULLIF(SUM(registered_users),0),2) AS ratio
            FROM map_user GROUP BY state ORDER BY ratio DESC LIMIT 15
        """)
        fig = px.bar(s2, x="ratio", y="state", orientation="h", color="ratio",
                     color_continuous_scale=["#F5A623","#5C2D91"],
                     labels={"ratio":"Engagement Ratio"})
        fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s2, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(3, "User Growth Trend by Quarter")
        s3 = run_query("""
            SELECT year, quarter, SUM(user_count) AS users FROM aggregated_user
            GROUP BY year, quarter ORDER BY year, quarter
        """)
        s3["period"] = s3["year"].astype(str) + "-Q" + s3["quarter"].astype(str)
        fig = px.area(s3, x="period", y="users", title="",
                      color_discrete_sequence=["#5C2D91"])
        fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s3, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(4, "Brand Market Share by Year (Top 5 Brands)")
        s4 = run_query("""
            SELECT year, brand, SUM(user_count) AS users FROM aggregated_user
            WHERE brand IS NOT NULL GROUP BY year, brand ORDER BY year, users DESC
        """)
        top5 = s4.groupby("brand")["users"].sum().nlargest(5).index.tolist()
        s4f  = s4[s4["brand"].isin(top5)]
        if not s4f.empty:
            fig = px.bar(s4f, x="year", y="users", color="brand",
                         barmode="group", color_discrete_sequence=PAL)
            fig.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s4f, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(5, "Dormant User States (Engagement Ratio < 5)")
        s5 = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens,
                   ROUND(SUM(app_opens)/NULLIF(SUM(registered_users),0),3) AS ratio
            FROM map_user GROUP BY state HAVING ratio < 5 ORDER BY registered DESC LIMIT 10
        """)
        if not s5.empty:
            fig = px.scatter(s5, x="registered", y="ratio", text="state",
                             size="registered", color="ratio",
                             color_continuous_scale=["#E74C3C","#F5A623"],
                             labels={"registered":"Registered Users","ratio":"Open Ratio"})
            fig.update_traces(textposition="top center")
            fig.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
            st.caption("💡 States with low open ratios = high re-engagement opportunity")
        with st.expander("📄 View Data"): st.dataframe(s5, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC3 — INSURANCE PENETRATION (5 scenarios)
# ══════════════════════════════════════════════════════════════════════════════
elif "BC3" in page:
    st.title("🛡️ BC3 · Insurance Penetration & Growth")
    st.caption("5 scenarios identifying insurance adoption patterns and untapped markets")

    try:
        scenario_header(1, "Top 15 States by Insurance Transaction Amount")
        s1 = run_query("""
            SELECT state, SUM(insurance_count) AS count, SUM(insurance_amount) AS amount
            FROM aggregated_insurance GROUP BY state ORDER BY amount DESC LIMIT 15
        """)
        fig = px.bar(s1, x="amount", y="state", orientation="h", color="amount",
                     color_continuous_scale=["#2ECC71","#5C2D91"])
        fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s1, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(2, "Insurance Growth Trend by Quarter")
        s2 = run_query("""
            SELECT year, quarter, SUM(insurance_count) AS count, SUM(insurance_amount) AS amount
            FROM aggregated_insurance GROUP BY year, quarter ORDER BY year, quarter
        """)
        s2["period"] = s2["year"].astype(str) + "-Q" + s2["quarter"].astype(str)
        col1, col2 = st.columns(2)
        with col1:
            fig = px.line(s2, x="period", y="amount", markers=True, title="Amount Trend",
                          color_discrete_sequence=["#2ECC71"])
            fig.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(s2, x="period", y="count", title="Transaction Count Trend",
                          color_discrete_sequence=["#00BAF2"])
            fig2.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s2, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(3, "Insurance Penetration % vs Total Transactions by State")
        s3 = run_query("""
            SELECT ai.state,
                   ROUND(SUM(ai.insurance_amount)/NULLIF(SUM(at2.transaction_amount),0)*100,4) AS pct
            FROM aggregated_insurance ai
            JOIN aggregated_transaction at2 ON ai.state=at2.state AND ai.year=at2.year AND ai.quarter=at2.quarter
            GROUP BY ai.state ORDER BY pct DESC LIMIT 15
        """)
        fig = px.bar(s3, x="pct", y="state", orientation="h", color="pct",
                     color_continuous_scale=["#F5A623","#2ECC71"],
                     labels={"pct":"Penetration (%)"})
        fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s3, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(4, "Low-Penetration States — Biggest Opportunity Markets")
        s4 = run_query("""
            SELECT ai.state,
                   SUM(ai.insurance_amount) AS ins_amount,
                   SUM(at2.transaction_amount) AS txn_amount,
                   ROUND(SUM(ai.insurance_amount)/NULLIF(SUM(at2.transaction_amount),0)*100,4) AS pct
            FROM aggregated_insurance ai
            JOIN aggregated_transaction at2 ON ai.state=at2.state AND ai.year=at2.year AND ai.quarter=at2.quarter
            GROUP BY ai.state ORDER BY pct ASC LIMIT 10
        """)
        fig = px.bar(s4, x="pct", y="state", orientation="h",
                     color="txn_amount", color_continuous_scale=["#E74C3C","#F5A623"],
                     labels={"pct":"Penetration (%)","txn_amount":"Total Txn Amount"})
        fig.update_layout(yaxis=dict(autorange="reversed"), height=420,
                           paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("💡 Large bar = high total transactions but low insurance = massive opportunity")
        with st.expander("📄 View Data"): st.dataframe(s4, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(5, "Insurance YoY Growth by State")
        s5 = run_query("""
            SELECT a.state,
                   ROUND((a.amt-b.amt)/NULLIF(b.amt,0)*100,2) AS yoy_pct
            FROM (SELECT state, SUM(insurance_amount) AS amt FROM aggregated_insurance
                  WHERE year=(SELECT MAX(year) FROM aggregated_insurance) GROUP BY state) a
            JOIN (SELECT state, SUM(insurance_amount) AS amt FROM aggregated_insurance
                  WHERE year=(SELECT MAX(year)-1 FROM aggregated_insurance) GROUP BY state) b
            ON a.state=b.state ORDER BY yoy_pct DESC LIMIT 15
        """)
        if not s5.empty:
            s5["color"] = s5["yoy_pct"].apply(lambda x: "Growth" if x >= 0 else "Decline")
            fig = px.bar(s5, x="yoy_pct", y="state", orientation="h", color="color",
                         color_discrete_map={"Growth":"#2ECC71","Decline":"#E74C3C"})
            fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                               paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s5 if not s5.empty else pd.DataFrame(),
                                                        use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC4 — MARKET EXPANSION (5 scenarios)
# ══════════════════════════════════════════════════════════════════════════════
elif "BC4" in page:
    st.title("🗺️ BC4 · Transaction Analysis for Market Expansion")
    st.caption("5 scenarios identifying high-potential states, districts, and pin codes")

    try:
        scenario_header(1, "Transaction Volume vs Average Value by State (Bubble Chart)")
        s1 = run_query("""
            SELECT state, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount,
                   ROUND(SUM(transaction_amount)/NULLIF(SUM(transaction_count),0),2) AS avg_val
            FROM aggregated_transaction GROUP BY state
        """)
        fig = px.scatter(s1, x="count", y="avg_val", size="amount", hover_name="state",
                         color="amount", color_continuous_scale=["#5C2D91","#00BAF2"],
                         labels={"count":"Total Transactions","avg_val":"Avg Value (₹)"})
        fig.update_layout(height=520, paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s1, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(2, "Top 15 Districts by Transaction Amount")
        s2 = run_query("""
            SELECT district, state, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount
            FROM map_transaction GROUP BY district, state ORDER BY amount DESC LIMIT 15
        """)
        fig = px.bar(s2, x="amount", y="district", orientation="h", color="amount",
                     color_continuous_scale=["#5C2D91","#F5A623"],
                     hover_data=["state"])
        fig.update_layout(yaxis=dict(autorange="reversed"), height=520,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s2, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(3, "Year-on-Year Transaction Growth by State")
        s3 = run_query("""
            SELECT a.state,
                   ROUND((a.amt-b.amt)/NULLIF(b.amt,0)*100,2) AS yoy_pct
            FROM (SELECT state, SUM(transaction_amount) AS amt FROM aggregated_transaction
                  WHERE year=(SELECT MAX(year) FROM aggregated_transaction) GROUP BY state) a
            JOIN (SELECT state, SUM(transaction_amount) AS amt FROM aggregated_transaction
                  WHERE year=(SELECT MAX(year)-1 FROM aggregated_transaction) GROUP BY state) b
            ON a.state=b.state ORDER BY yoy_pct DESC LIMIT 15
        """)
        if not s3.empty:
            s3["color"] = s3["yoy_pct"].apply(lambda x: "Growth" if x >= 0 else "Decline")
            fig = px.bar(s3, x="yoy_pct", y="state", orientation="h", color="color",
                         color_discrete_map={"Growth":"#2ECC71","Decline":"#E74C3C"})
            fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                               paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s3, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(4, "Top 10 Pin Codes by Transaction Amount")
        s4 = run_query("""
            SELECT entity_name AS pincode, state,
                   SUM(transaction_count) AS count, SUM(transaction_amount) AS amount
            FROM top_transaction WHERE entity_type='pincode'
            GROUP BY entity_name, state ORDER BY amount DESC LIMIT 10
        """)
        if not s4.empty:
            fig = px.bar(s4, x="amount", y="pincode", orientation="h", color="amount",
                         color_continuous_scale=["#00BAF2","#5C2D91"],
                         hover_data=["state"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=420,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s4, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(5, "Q1 vs Q3 Seasonal Transaction Comparison by State")
        s5 = run_query("""
            SELECT state,
                   SUM(CASE WHEN quarter=1 THEN transaction_amount ELSE 0 END) AS q1,
                   SUM(CASE WHEN quarter=3 THEN transaction_amount ELSE 0 END) AS q3
            FROM aggregated_transaction
            WHERE year=(SELECT MAX(year) FROM aggregated_transaction)
            GROUP BY state ORDER BY q3 DESC LIMIT 15
        """)
        if not s5.empty:
            fig = go.Figure()
            fig.add_trace(go.Bar(name="Q1", x=s5["state"], y=s5["q1"]/1e7,
                                  marker_color="#5C2D91", opacity=0.85))
            fig.add_trace(go.Bar(name="Q3", x=s5["state"], y=s5["q3"]/1e7,
                                  marker_color="#00BAF2", opacity=0.85))
            fig.update_layout(barmode="group", height=450,
                               paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA",
                               yaxis_title="Amount (₹ Crores)",
                               xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s5, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC5 — USER GROWTH STRATEGY (5 scenarios)
# ══════════════════════════════════════════════════════════════════════════════
elif "BC5" in page:
    st.title("👥 BC5 · User Engagement & Growth Strategy")
    st.caption("5 scenarios identifying user patterns, dormant states, and growth opportunities")

    try:
        scenario_header(1, "Registered Users by State")
        s1 = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens
            FROM map_user GROUP BY state ORDER BY registered DESC LIMIT 15
        """)
        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(s1, x="registered", y="state", orientation="h", color="registered",
                         color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=480,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False,
                               xaxis_title="Registered Users")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(name="Registered", x=s1["state"], y=s1["registered"]/1e6,
                                   marker_color="#5C2D91", opacity=0.85))
            fig2.add_trace(go.Bar(name="App Opens", x=s1["state"], y=s1["opens"]/1e6,
                                   marker_color="#00BAF2", opacity=0.85))
            fig2.update_layout(barmode="group", height=480,
                                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA",
                                yaxis_title="Count (Millions)", xaxis_tickangle=-45)
            st.plotly_chart(fig2, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s1, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(2, "Dormant User States (Open Ratio < 1.0)")
        s2 = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens,
                   ROUND(SUM(app_opens)/NULLIF(SUM(registered_users),0),3) AS ratio
            FROM map_user GROUP BY state HAVING ratio < 1.0 ORDER BY registered DESC LIMIT 10
        """)
        if not s2.empty:
            fig = px.scatter(s2, x="registered", y="ratio", text="state",
                             size="registered", color="ratio",
                             color_continuous_scale=["#E74C3C","#F5A623"],
                             labels={"registered":"Registered Users","ratio":"Open Ratio"})
            fig.update_traces(textposition="top center")
            fig.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"💡 {len(s2)} states have dormant users — re-engagement campaigns recommended")
        else:
            st.success("No dormant states detected — all states have open ratio ≥ 1.0")
        with st.expander("📄 View Data"): st.dataframe(s2, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(3, "Top 15 Districts by Registered Users")
        s3 = run_query("""
            SELECT district, state, SUM(registered_users) AS registered
            FROM map_user GROUP BY district, state ORDER BY registered DESC LIMIT 15
        """)
        fig = px.bar(s3, x="registered", y="district", orientation="h", color="registered",
                     color_continuous_scale=["#5C2D91","#2ECC71"], hover_data=["state"])
        fig.update_layout(yaxis=dict(autorange="reversed"), height=520,
                           paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s3, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(4, "Registration vs App Opens Trend Over Time")
        s4 = run_query("""
            SELECT year, quarter, SUM(registered_users) AS registered, SUM(app_opens) AS opens
            FROM map_user GROUP BY year, quarter ORDER BY year, quarter
        """)
        s4["period"] = s4["year"].astype(str) + "-Q" + s4["quarter"].astype(str)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=s4["period"], y=s4["registered"]/1e6, name="Registered",
                                  mode="lines+markers", line=dict(color="#5C2D91", width=2)))
        fig.add_trace(go.Scatter(x=s4["period"], y=s4["opens"]/1e6, name="App Opens",
                                  mode="lines+markers", line=dict(color="#00BAF2", width=2, dash="dash")))
        fig.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA",
                           yaxis_title="Count (Millions)")
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s4, use_container_width=True, hide_index=True)

        st.markdown("---")
        scenario_header(5, "Top 10 Pin Codes by Registered Users")
        s5 = run_query("""
            SELECT entity_name AS pincode, state, SUM(registered_users) AS registered
            FROM top_user WHERE entity_type='pincode'
            GROUP BY entity_name, state ORDER BY registered DESC LIMIT 10
        """)
        if not s5.empty:
            fig = px.bar(s5, x="registered", y="pincode", orientation="h", color="registered",
                         color_continuous_scale=["#00BAF2","#5C2D91"], hover_data=["state"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=420,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("📄 View Data"): st.dataframe(s5, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# DATA EXPLORER
# ══════════════════════════════════════════════════════════════════════════════
elif "🔎" in page:
    st.title("🔎 Data Explorer")
    st.caption("Browse any of the 9 database tables directly")

    table = st.selectbox("Select Table", [
        "aggregated_transaction","aggregated_user","aggregated_insurance",
        "map_transaction","map_user","map_insurance",
        "top_transaction","top_user","top_insurance",
    ])
    try:
        df = run_query(f"SELECT * FROM {table} LIMIT 200")
        st.caption(f"Showing up to 200 rows from `{table}`")
        st.dataframe(df, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode()
        st.download_button("⬇ Download as CSV", csv, f"{table}_sample.csv", "text/csv")
    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# ABOUT
# ══════════════════════════════════════════════════════════════════════════════
elif "ℹ️" in page:
    st.title("ℹ️ About")
    st.markdown("""
    ## PhonePe Transaction Insights

    **25 SQL Scenarios across 5 Business Cases** — all displayed interactively.

    | Business Case | Scenarios |
    |---|---|
    | BC1 · Transaction Dynamics | Top states · Quarterly trend · Type breakdown · Avg value · YoY growth |
    | BC2 · Device & Engagement | Top brands · Engagement ratio · User growth · Brand by year · Dormant states |
    | BC3 · Insurance Penetration | Top states · Growth trend · Penetration % · Low-penetration · YoY growth |
    | BC4 · Market Expansion | Volume vs value · Top districts · YoY growth · Top pincodes · Q1 vs Q3 |
    | BC5 · User Growth Strategy | State registrations · Dormant users · Top districts · Reg vs Opens · Top pincodes |

    ### Tech Stack
    `Python` · `MySQL` · `Pandas` · `Streamlit` · `Plotly` · `Matplotlib`

    ### Data Source
    [PhonePe Pulse GitHub](https://github.com/PhonePe/pulse)
    """)
