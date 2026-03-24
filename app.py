"""
app.py — PhonePe Transaction Insights · Streamlit Dashboard
=============================================================
Run:
    streamlit run app.py
"""

import json
import warnings
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from db_utils import run_query, get_table_info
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

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Space Mono', monospace; }
section[data-testid="stSidebar"] { background: #1a0533; }
section[data-testid="stSidebar"] * { color: #f0f0f0 !important; }
.stButton > button {
    background: #5C2D91; color: white; border: none;
    border-radius: 6px; font-weight: 700; padding: 8px 22px;
}
.stButton > button:hover { background: #7B3FC4; color: white; }
</style>
""", unsafe_allow_html=True)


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
    """Map pulse slug names → GeoJSON display names."""
    df = df.copy()
    df["state"] = df["state"].str.lower().str.replace(" ", "-").map(STATE_MAP).fillna(df["state"])
    return df


# ── Choropleth helper ─────────────────────────────────────────────────────────
def choropleth(df, geojson, value_col, title, color_scale, label):
    if geojson is None:
        st.warning("⚠️ Could not load India GeoJSON. Check your internet connection.")
        st.dataframe(df, use_container_width=True, hide_index=True)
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
    st.markdown("---")
    page = st.radio("Navigation", [
        "🏠 Overview",
        "🗺️ Maps",
        "📊 BC1 · Transaction Dynamics",
        "📱 BC2 · Device & User Engagement",
        "🛡️ BC3 · Insurance Penetration",
        "🗺️ BC4 · Market Expansion",
        "👥 BC5 · User Growth Strategy",
        "🔎 Explorer",
        "ℹ️ About",
    ])
    st.markdown("---")
    try:
        info = get_table_info()
        total_rows = sum(info.values())
        st.success(f"✅ DB Connected\n{total_rows:,} total rows")
    except Exception as e:
        st.error(f"❌ DB Error\n{e}")


def section_header(title, subtitle=""):
    st.title(title)
    if subtitle:
        st.caption(subtitle)
    st.markdown("---")


# ══════════════════════════════════════════════════════════════════════════════
# OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if "🏠 Overview" in page:
    section_header("💜 PhonePe Transaction Insights",
                   "Analysing digital payment trends across India")
    try:
        df_kpi = run_query("""
            SELECT SUM(transaction_count) AS total_txns,
                   SUM(transaction_amount) AS total_amount,
                   COUNT(DISTINCT state) AS states,
                   COUNT(DISTINCT transaction_type) AS txn_types
            FROM aggregated_transaction
        """)
        r = df_kpi.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Transactions",  f"{r['total_txns']/1e9:.2f}B")
        c2.metric("Total Amount",        f"₹{r['total_amount']/1e12:.2f}T")
        c3.metric("States Covered",      f"{int(r['states'])}")
        c4.metric("Transaction Types",   f"{int(r['txn_types'])}")

        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Top 10 States by Transaction Amount")
            df = run_query("""
                SELECT state, SUM(transaction_amount) AS amount
                FROM aggregated_transaction
                GROUP BY state ORDER BY amount DESC LIMIT 10
            """)
            fig = px.bar(df, x="amount", y="state", orientation="h",
                         color="amount", color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)",
                               coloraxis_showscale=False, yaxis=dict(autorange="reversed"))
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

        st.markdown("### Quarterly Transaction Trend")
        df3 = run_query("""
            SELECT year, quarter,
                   SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount
            FROM aggregated_transaction
            GROUP BY year, quarter ORDER BY year, quarter
        """)
        df3["period"] = df3["year"].astype(str) + "-Q" + df3["quarter"].astype(str)
        fig3 = px.line(df3, x="period", y="amount", markers=True,
                       color_discrete_sequence=["#5C2D91"])
        fig3.update_traces(fill="tozeroy", fillcolor="rgba(92,45,145,0.1)")
        fig3.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig3, use_container_width=True)

    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.info("Make sure you've run 01_setup_db.py and 02_etl.py first.")


# ══════════════════════════════════════════════════════════════════════════════
# MAPS PAGE
# ══════════════════════════════════════════════════════════════════════════════
elif "🗺️ Maps" in page:
    section_header("🗺️ India Maps", "Geographical visualisation of PhonePe data across states")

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
                       f"Transaction Amount by State ({sel_year} Q{sel_quarter})",
                       ["#EDE7F6", "#5C2D91"], "Amount (₹)")

        elif "Transaction Count" in map_type:
            df = run_query(f"""
                SELECT state, SUM(transaction_count) AS value
                FROM aggregated_transaction {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Transaction Count by State ({sel_year} Q{sel_quarter})",
                       ["#E3F2FD", "#00BAF2"], "Count")

        elif "Registered Users" in map_type:
            where_u = where.replace("aggregated_transaction", "map_user")
            df = run_query(f"""
                SELECT state, SUM(registered_users) AS value
                FROM map_user {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Registered Users by State ({sel_year} Q{sel_quarter})",
                       ["#E8F5E9", "#2ECC71"], "Users")

        elif "App Opens" in map_type:
            df = run_query(f"""
                SELECT state, SUM(app_opens) AS value
                FROM map_user {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"App Opens by State ({sel_year} Q{sel_quarter})",
                       ["#FFF8E1", "#F5A623"], "App Opens")

        elif "Insurance Amount" in map_type:
            df = run_query(f"""
                SELECT state, SUM(insurance_amount) AS value
                FROM aggregated_insurance {where}
                GROUP BY state
            """)
            df = normalise_state(df)
            choropleth(df, geojson, "value",
                       f"Insurance Amount by State ({sel_year} Q{sel_quarter})",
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
                       f"Avg Transaction Value by State ({sel_year} Q{sel_quarter})",
                       ["#F3E5F5", "#9B59B6"], "Avg Value (₹)")

        # Data table below map
        st.markdown("### State-wise Data")
        st.dataframe(df.sort_values("value", ascending=False).reset_index(drop=True),
                     use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode()
        st.download_button("⬇ Download CSV", csv, "map_data.csv", "text/csv")

    except Exception as e:
        st.error(f"Error loading map data: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC1 — Transaction Dynamics
# ══════════════════════════════════════════════════════════════════════════════
elif "BC1" in page:
    section_header("📊 BC1 · Transaction Dynamics",
                   "Analysing transaction patterns across states and quarters")
    try:
        years = run_query("SELECT DISTINCT year FROM aggregated_transaction ORDER BY year")["year"].tolist()
        sel_year = st.selectbox("Filter by Year", ["All"] + [str(y) for y in years])
        where = f"WHERE year = {sel_year}" if sel_year != "All" else ""

        df_state = run_query(f"""
            SELECT state, SUM(transaction_count) AS count, SUM(transaction_amount) AS amount
            FROM aggregated_transaction {where}
            GROUP BY state ORDER BY amount DESC LIMIT 15
        """)
        df_q = run_query(f"""
            SELECT year, quarter, SUM(transaction_amount) AS amount
            FROM aggregated_transaction {where}
            GROUP BY year, quarter ORDER BY year, quarter
        """)
        df_q["period"] = df_q["year"].astype(str) + "-Q" + df_q["quarter"].astype(str)
        df_type = run_query(f"""
            SELECT transaction_type, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount
            FROM aggregated_transaction {where}
            GROUP BY transaction_type ORDER BY amount DESC
        """)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(df_state, x="amount", y="state", orientation="h",
                         title="Top 15 States by Amount",
                         color="amount", color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=450,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.pie(df_type, values="amount", names="transaction_type",
                          title="Transaction Type Share", color_discrete_sequence=PAL, hole=0.35)
            fig2.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = px.line(df_q, x="period", y="amount", markers=True,
                       title="Quarterly Trend", color_discrete_sequence=["#5C2D91"])
        fig3.update_traces(fill="tozeroy", fillcolor="rgba(92,45,145,0.1)")
        fig3.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig3, use_container_width=True)

        st.markdown("### Data Table")
        st.dataframe(df_state, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC2 — Device & User Engagement
# ══════════════════════════════════════════════════════════════════════════════
elif "BC2" in page:
    section_header("📱 BC2 · Device Dominance & User Engagement",
                   "Understanding device brand preferences and app engagement")
    try:
        df_brand = run_query("""
            SELECT brand, SUM(user_count) AS users
            FROM aggregated_user WHERE brand IS NOT NULL
            GROUP BY brand ORDER BY users DESC LIMIT 10
        """)
        df_engage = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens,
                   ROUND(SUM(app_opens)/NULLIF(SUM(registered_users),0),2) AS ratio
            FROM map_user GROUP BY state ORDER BY ratio DESC LIMIT 15
        """)
        df_growth = run_query("""
            SELECT year, quarter, SUM(user_count) AS users
            FROM aggregated_user GROUP BY year, quarter ORDER BY year, quarter
        """)
        df_growth["period"] = df_growth["year"].astype(str) + "-Q" + df_growth["quarter"].astype(str)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(df_brand, x="brand", y="users", title="Top 10 Device Brands",
                         color="users", color_discrete_sequence=PAL)
            fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(df_engage, x="ratio", y="state", orientation="h",
                          title="Engagement Ratio by State",
                          color="ratio", color_continuous_scale=["#F5A623","#5C2D91"])
            fig2.update_layout(yaxis=dict(autorange="reversed"), height=400,
                                paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = px.area(df_growth, x="period", y="users", title="User Growth Over Time",
                       color_discrete_sequence=["#5C2D91"])
        fig3.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig3, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC3 — Insurance Penetration
# ══════════════════════════════════════════════════════════════════════════════
elif "BC3" in page:
    section_header("🛡️ BC3 · Insurance Penetration & Growth",
                   "Identifying growth opportunities in insurance adoption")
    try:
        df_state = run_query("""
            SELECT state, SUM(insurance_count) AS count, SUM(insurance_amount) AS amount
            FROM aggregated_insurance GROUP BY state ORDER BY amount DESC LIMIT 15
        """)
        df_trend = run_query("""
            SELECT year, quarter, SUM(insurance_count) AS count, SUM(insurance_amount) AS amount
            FROM aggregated_insurance GROUP BY year, quarter ORDER BY year, quarter
        """)
        df_trend["period"] = df_trend["year"].astype(str) + "-Q" + df_trend["quarter"].astype(str)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(df_state, x="amount", y="state", orientation="h",
                         title="Top States — Insurance Amount",
                         color="amount", color_continuous_scale=["#2ECC71","#5C2D91"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=450,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(df_state, x="state", y="count", title="Insurance Transactions by State",
                          color_discrete_sequence=["#00BAF2"])
            fig2.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)", xaxis_tickangle=-45)
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = px.line(df_trend, x="period", y=["count","amount"],
                       title="Insurance Growth Trend", markers=True,
                       color_discrete_sequence=["#5C2D91","#F5A623"])
        fig3.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig3, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC4 — Market Expansion
# ══════════════════════════════════════════════════════════════════════════════
elif "BC4" in page:
    section_header("🗺️ BC4 · Transaction Analysis for Market Expansion",
                   "Identifying high-potential states and districts")
    try:
        df_state = run_query("""
            SELECT state, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount,
                   ROUND(SUM(transaction_amount)/NULLIF(SUM(transaction_count),0),2) AS avg_val
            FROM aggregated_transaction GROUP BY state ORDER BY count DESC
        """)
        df_district = run_query("""
            SELECT district, state, SUM(transaction_count) AS count,
                   SUM(transaction_amount) AS amount
            FROM map_transaction GROUP BY district, state ORDER BY amount DESC LIMIT 15
        """)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.scatter(df_state, x="count", y="avg_val", size="amount",
                             hover_name="state", title="Volume vs Avg Value",
                             color="amount", color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(df_district, x="amount", y="district", orientation="h",
                          title="Top 15 Districts by Transaction Amount",
                          color="amount", color_continuous_scale=["#F5A623","#5C2D91"])
            fig2.update_layout(yaxis=dict(autorange="reversed"), height=450,
                                paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown("### State-Level Data")
        st.dataframe(df_state.sort_values("amount", ascending=False),
                     use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# BC5 — User Growth Strategy
# ══════════════════════════════════════════════════════════════════════════════
elif "BC5" in page:
    section_header("👥 BC5 · User Engagement & Growth Strategy",
                   "Identifying dormant users and high-growth districts")
    try:
        df_users = run_query("""
            SELECT state, SUM(registered_users) AS registered, SUM(app_opens) AS opens
            FROM map_user GROUP BY state ORDER BY registered DESC LIMIT 15
        """)
        df_district = run_query("""
            SELECT district, state, SUM(registered_users) AS registered
            FROM map_user GROUP BY district, state ORDER BY registered DESC LIMIT 15
        """)
        df_trend = run_query("""
            SELECT year, quarter, SUM(registered_users) AS registered, SUM(app_opens) AS opens
            FROM map_user GROUP BY year, quarter ORDER BY year, quarter
        """)
        df_trend["period"] = df_trend["year"].astype(str) + "-Q" + df_trend["quarter"].astype(str)

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(df_users, x="registered", y="state", orientation="h",
                         title="Registered Users by State",
                         color="registered", color_continuous_scale=["#5C2D91","#00BAF2"])
            fig.update_layout(yaxis=dict(autorange="reversed"), height=450,
                               paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig2 = px.bar(df_district, x="registered", y="district", orientation="h",
                          title="Top Districts — Registered Users",
                          color="registered", color_continuous_scale=["#F5A623","#5C2D91"])
            fig2.update_layout(yaxis=dict(autorange="reversed"), height=450,
                                paper_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(x=df_trend["period"], y=df_trend["registered"],
                                   mode="lines+markers", name="Registered",
                                   line=dict(color="#5C2D91", width=2)))
        fig3.add_trace(go.Scatter(x=df_trend["period"], y=df_trend["opens"],
                                   mode="lines+markers", name="App Opens",
                                   line=dict(color="#00BAF2", width=2, dash="dash")))
        fig3.update_layout(title="Registration vs App Opens Trend",
                            height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F8F9FA")
        st.plotly_chart(fig3, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# EXPLORER
# ══════════════════════════════════════════════════════════════════════════════
elif "🔎 Explorer" in page:
    section_header("🔎 Data Explorer", "Browse any table in the PhonePe database")
    table = st.selectbox("Select Table", [
        "aggregated_transaction", "aggregated_user", "aggregated_insurance",
        "map_transaction", "map_user", "map_insurance",
        "top_transaction", "top_user", "top_insurance",
    ])
    try:
        df_preview = run_query(f"SELECT * FROM {table} LIMIT 100")
        st.caption(f"Showing 100 rows from `{table}`")
        st.dataframe(df_preview, use_container_width=True, hide_index=True)
        csv = df_preview.to_csv(index=False).encode()
        st.download_button("⬇ Download as CSV", csv, f"{table}_sample.csv", "text/csv")
    except Exception as e:
        st.error(f"Error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# ABOUT
# ══════════════════════════════════════════════════════════════════════════════
elif "ℹ️ About" in page:
    section_header("ℹ️ About")
    st.markdown("""
    ## PhonePe Transaction Insights

    An end-to-end data analytics project on PhonePe Pulse — India's largest
    open digital payments dataset.

    ### Pipeline
    ```
    01_setup_db.py       → Create MySQL database & 9 tables
    02_etl.py            → Clone Pulse repo & load JSON → MySQL
    03_business_cases.py → 5 SQL business case analyses + plots
    app.py               → This Streamlit dashboard (with India maps)
    ```

    ### 5 Business Case Studies
    | # | Case | Focus |
    |---|---|---|
    | BC1 | Transaction Dynamics | State/quarter patterns, transaction types |
    | BC2 | Device & User Engagement | Brand dominance, app opens ratio |
    | BC3 | Insurance Penetration | Growth trends, low-penetration opportunities |
    | BC4 | Market Expansion | Volume vs value, district hotspots, YoY growth |
    | BC5 | User Growth Strategy | Dormant users, top districts, registration trends |

    ### Maps Available
    - 💰 Transaction Amount by State
    - 🔢 Transaction Count by State
    - 👥 Registered Users by State
    - 📱 App Opens by State
    - 🛡️ Insurance Amount by State
    - 📊 Avg Transaction Value by State

    ### Tech Stack
    `Python` · `MySQL` · `Pandas` · `Streamlit` · `Plotly` · `Matplotlib` · `Seaborn`
    """)
