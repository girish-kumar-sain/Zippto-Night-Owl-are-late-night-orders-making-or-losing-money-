"""
Zippto Night Owl — Analytics Dashboard (Streamlit + Plotly + DuckDB).

Covers M1–M5, Bonus Spillover & 4-week Forecast, and 'Ask the Data' SQL chat.
Designed in a clean, calm editorial BI style for executive review.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ask_data import SUGGESTED_QUESTIONS, answer_question

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"

st.set_page_config(
    page_title="Zippto Night Owl — Analytics Review",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Restrained Editorial Palette (inspired by FT / Stripe / Blinkit BI)
# ------------------------------------------------------------------
INK = "#111827"
MUTED = "#6B7280"
TEAL = "#0F766E"
SLATE = "#475569"
SLATE_LIGHT = "#94A3B8"
RED = "#B91C1C"
AMBER = "#B45309"
GRID = "#ECEBE6"
BORDER = "#E5E7EB"


def style_fig(fig: go.Figure, height: int = 350) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", color=INK, size=12),
        title_font=dict(size=14, color=INK, family="Inter, -apple-system, BlinkMacSystemFont, sans-serif"),
        margin=dict(l=16, r=16, t=48, b=24),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color=SLATE),
        ),
        xaxis=dict(showgrid=False, linecolor=BORDER, tickfont=dict(color=SLATE)),
        yaxis=dict(gridcolor=GRID, linecolor="rgba(0,0,0,0)", zerolinecolor="#CBD5E1", tickfont=dict(color=SLATE)),
        hoverlabel=dict(bgcolor="#111827", bordercolor="#111827", font_color="#FFFFFF"),
    )
    return fig


# ------------------------------------------------------------------
# Clean Editorial CSS (calm paper surface, crisp hairline cards)
# ------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600;700&display=swap');

.stApp {
    background-color: #F7F6F2 !important;
    color: #111827;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

header[data-testid="stHeader"] {
    background-color: rgba(247, 246, 242, 0.92) !important;
    border-bottom: 1px solid #E5E7EB;
}

.block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1380px;
}

/* Clean white sidebar */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E5E7EB;
}
section[data-testid="stSidebar"] h2 {
    font-family: 'Inter', sans-serif;
    font-size: 1.12rem;
    font-weight: 700;
    color: #111827;
    letter-spacing: -0.015em;
    margin-bottom: 0.15rem;
}

/* Page header */
.page-eyebrow {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: #6B7280;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 4px;
}
.page-title {
    font-family: 'Inter', sans-serif;
    font-size: 1.85rem;
    font-weight: 700;
    color: #111827;
    letter-spacing: -0.025em;
    line-height: 1.2;
    margin: 0 0 6px 0;
}
.page-lead {
    font-size: 0.94rem;
    color: #4B5563;
    line-height: 1.5;
    margin: 0 0 14px 0;
    max-width: 980px;
}
.summary-strip {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-left: 3px solid #0F766E;
    border-radius: 8px;
    padding: 12px 16px;
    font-size: 0.88rem;
    color: #1F2937;
    line-height: 1.48;
    margin-bottom: 18px;
}
.summary-strip b { color: #111827; }

/* KPI tiles — calm, flat paper cards with gentle hover lift */
.kpi-row {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 20px;
}
@media (max-width: 1200px) { .kpi-row { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (max-width: 700px) { .kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 14px 15px;
    box-shadow: 0 1px 2px rgba(17, 24, 39, 0.04);
    transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}
.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 14px rgba(17, 24, 39, 0.07);
    border-color: #CBD5E1;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 500;
    color: #6B7280;
    margin-bottom: 6px;
}
.kpi-value {
    font-family: 'Inter', sans-serif;
    font-size: 1.35rem;
    font-weight: 700;
    color: #111827;
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
    letter-spacing: -0.02em;
}
.kpi-note {
    margin-top: 5px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    color: #6B7280;
}
.kpi-note.pos { color: #0F766E; }
.kpi-note.neg { color: #B91C1C; }

/* Native Streamlit metrics (used in Bonus tab) */
div[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 10px !important;
    padding: 13px 15px !important;
    box-shadow: 0 1px 2px rgba(17, 24, 39, 0.04);
}
div[data-testid="stMetricLabel"] p {
    font-size: 0.75rem !important;
    font-weight: 500 !important;
    color: #6B7280 !important;
}
div[data-testid="stMetricValue"] {
    font-size: 1.38rem !important;
    font-weight: 700 !important;
    color: #111827 !important;
    font-variant-numeric: tabular-nums;
}

/* Simple underline tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 20px;
    border-bottom: 1px solid #E5E7EB;
    background: transparent;
    padding: 0;
    margin-bottom: 16px;
}
.stTabs [data-baseweb="tab"] {
    padding: 8px 2px 10px 2px !important;
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    color: #6B7280 !important;
    background: transparent !important;
    border: none !important;
}
.stTabs [data-baseweb="tab"]:hover { color: #111827 !important; }
.stTabs [aria-selected="true"] {
    color: #0F766E !important;
    font-weight: 600 !important;
    border-bottom: 2px solid #0F766E !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* Subtle white containers around charts and tables */
div[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 6px 6px 2px 6px;
    box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
}
div[data-testid="stDataFrame"] {
    border: 1px solid #E5E7EB;
    border-radius: 8px;
    overflow: hidden;
    background: #FFFFFF;
}

/* Clean takeaway note cards */
.notes-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}
@media (max-width: 900px) { .notes-grid { grid-template-columns: 1fr; } }
.note-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
}
.note-card-head {
    font-size: 0.72rem;
    font-family: 'IBM Plex Mono', monospace;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #0F766E;
    margin-bottom: 4px;
}
.note-card-title {
    font-size: 0.96rem;
    font-weight: 600;
    color: #111827;
    margin-bottom: 4px;
}
.note-card-body {
    font-size: 0.83rem;
    color: #4B5563;
    line-height: 1.45;
}

/* Clean buttons in Ask the Data */
div[data-testid="stButton"] button {
    border-radius: 8px !important;
    border: 1px solid #D1D5DB !important;
    background: #FFFFFF !important;
    color: #1F2937 !important;
    font-size: 0.80rem !important;
    font-weight: 500 !important;
    transition: border-color 0.15s ease, background 0.15s ease !important;
}
div[data-testid="stButton"] button:hover {
    border-color: #0F766E !important;
    color: #0F766E !important;
    background: #F0FDFA !important;
}

h2, h3 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    color: #111827 !important;
    letter-spacing: -0.015em;
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading cleaned dataset...")
def load_orders() -> pd.DataFrame:
    df = pd.read_parquet(PROC / "fact_delivered_orders.parquet")
    df["order_date_ist"] = pd.to_datetime(df["order_date_ist"])
    return df


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / name)


@st.cache_data
def load_json(name: str) -> dict:
    return json.loads((TABLES / name).read_text(encoding="utf-8"))


df_all = load_orders()
summary_meta = load_json("analytics_summary.json")
m1_meta = load_json("m1_audit.json")

# Sidebar filters (M5)
with st.sidebar:
    st.markdown("## Zippto Night Owl")
    st.caption("Late-night delivery review (00:00–04:00 IST)")
    st.divider()

    cities = sorted(df_all["city"].unique().tolist())
    sel_cities = st.multiselect("City", cities, default=cities)

    day_parts = ["All", "Night (00–04 IST)", "Day (04–24 IST)"]
    sel_dp = st.radio("Time window", day_parts, index=0)

    hour_bands = sorted(df_all["hour_band"].unique().tolist())
    sel_bands = st.multiselect("Hour band", hour_bands, default=hour_bands)

    wk_range = st.slider("Week range (W9 = launch)", min_value=1, max_value=16, value=(9, 16))

    exp_opts = ["control", "free_delivery"]
    sel_exp = st.multiselect("Experiment group", exp_opts, default=exp_opts)

    margin_mode = st.radio(
        "Margin calculation",
        ["Official cost_sheet.json", "Sensitivity (net of refund 22% GM)"],
        index=0,
        help="Official formula: 22% × (GMV − discount) + delivery fee − rider − packaging − allocated ₹2,300/store-night.",
    )
    cm_col = "contribution_margin" if margin_mode.startswith("Official") else "cm_net_of_refund_margin"

    st.divider()
    st.caption(
        f"Clean orders: **{len(df_all):,}**  \n"
        f"Raw rows: **{m1_meta['raw_rows']:,}**  \n"
        f"Period: 3 Aug – 22 Nov 2026 (IST)"
    )

# Apply filters
mask = (
    df_all["city"].isin(sel_cities)
    & df_all["hour_band"].isin(sel_bands)
    & df_all["week_num"].between(wk_range[0], wk_range[1])
    & df_all["experiment_group"].isin(sel_exp)
)
if sel_dp.startswith("Night"):
    mask &= df_all["day_part"] == "Night"
elif sel_dp.startswith("Day"):
    mask &= df_all["day_part"] == "Day"

fdf = df_all.loc[mask].copy()

# Header
st.markdown(
    """
<div class="page-eyebrow">Internal Analytics Review · 3 Aug – 22 Nov 2026 (IST)</div>
<h1 class="page-title">Zippto Night Owl: Late-Night Delivery Review</h1>
<p class="page-lead">Unit economics, free-delivery experiment readout, and data audit for Zippto's midnight-to-4 AM pilot across Bengaluru, Mumbai, Gurugram, and Hyderabad.</p>
<div class="summary-strip">
    <b>Recommendation:</b> Keep Night Owl selectively — end the ₹0 free-delivery waiver immediately (restore ₹25 fee), keep Bengaluru and Mumbai active (right-sizing Mumbai), and consolidate Gurugram and Hyderabad from 4 to 2 night hubs. Variable margin is positive (<b>+₹48.71/order</b>; +₹61.99 at ₹25), but thin store density in Gurugram and Hyderabad accounts for <b>83.8%</b> of the ₹6.32L eight-week loss.
</div>
""",
    unsafe_allow_html=True,
)

if len(fdf) == 0:
    st.warning("No orders match the current filters. Please widen your selection in the sidebar.")
    st.stop()

# KPI row
n_orders = len(fdf)
net_gmv = float(fdf["net_gmv"].sum())
aov = float(fdf["gmv"].mean())
cm_per_ord = float(fdf[cm_col].mean())
total_cm = float(fdf[cm_col].sum())
on_time_pct = float(fdf["is_on_time"].mean() * 100)
refund_pct = float(fdf["refund_amount"].sum() / fdf["gmv"].sum() * 100) if fdf["gmv"].sum() > 0 else 0.0
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) > 0 else 0.0

cm_cls = "pos" if cm_per_ord >= 0 else "neg"
ot_cls = "pos" if on_time_pct >= 75 else ""

st.markdown(
    f"""
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Delivered Orders</div>
        <div class="kpi-value">{n_orders:,}</div>
        <div class="kpi-note">W{wk_range[0]}–W{wk_range[1]} selection</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Net GMV</div>
        <div class="kpi-value">₹{net_gmv/1e6:,.2f}M</div>
        <div class="kpi-note">after refunds</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">AOV (GMV)</div>
        <div class="kpi-value">₹{aov:,.1f}</div>
        <div class="kpi-note">per order</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">CM / Order</div>
        <div class="kpi-value">₹{cm_per_ord:+.2f}</div>
        <div class="kpi-note {cm_cls}">₹{total_cm/1e5:+.2f}L total</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Repeat Rate</div>
        <div class="kpi-value">{repeat_rate:.1f}%</div>
        <div class="kpi-note">2+ orders in view</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">On-Time %</div>
        <div class="kpi-value">{on_time_pct:.1f}%</div>
        <div class="kpi-note {ot_cls}">within promised SLA</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Refund Rate</div>
        <div class="kpi-value">{refund_pct:.2f}%</div>
        <div class="kpi-note">refunded / gross GMV</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# Tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Overview",
    "Unit Economics",
    "Experiment",
    "12 Questions",
    "Data Quality",
    "Spillover & Forecast",
    "Ask the Data",
])

# ------------------------------------------------------------------
# TAB 1: OVERVIEW
# ------------------------------------------------------------------
with tab1:
    st.markdown(
        """
<div class="notes-grid">
    <div class="note-card">
        <div class="note-card-head">Store density</div>
        <div class="note-card-title">Two cities drive most losses</div>
        <div class="note-card-body">Hyderabad (−₹52.14/ord) and Gurugram (−₹50.65/ord) run ~23 orders per store-night vs ~37 breakeven at ₹25 fee. Bengaluru's SBEN01 is already at +₹0.25/ord.</div>
    </div>
    <div class="note-card">
        <div class="note-card-head">Experiment decay</div>
        <div class="note-card-title">Free delivery lift wore off</div>
        <div class="note-card-body">Weekly lift dropped from +36.6% in Week 9 to +7.5% in Week 15 (not significant) and −0.03% in Week 16 (p = 0.994), costing ₹12.48/user in variable margin.</div>
    </div>
    <div class="note-card">
        <div class="note-card-head">Habit hypothesis</div>
        <div class="note-card-title">No daytime order spillover</div>
        <div class="note-card-body">Night users did not order more during the day (experiment ITT +0.033 orders/user, p = 0.275; within-user DiD −0.053, p = 0.089).</div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    wk_df = (
        fdf.groupby(["week_num", "day_part"], as_index=False)
        .agg(orders=("order_id", "count"), net_gmv=("net_gmv", "sum"), cm_per_ord=(cm_col, "mean"), total_cm=(cm_col, "sum"))
    )
    with c1:
        fig = px.bar(
            wk_df, x="week_num", y="orders", color="day_part", barmode="stack",
            color_discrete_map={"Day": SLATE_LIGHT, "Night": TEAL},
            labels={"week_num": "Week (W9 = Launch)", "orders": "Delivered orders", "day_part": ""},
            title="Delivered orders by week",
        )
        st.plotly_chart(style_fig(fig, 350), width="stretch")

    with c2:
        fig2 = px.line(
            wk_df, x="week_num", y="cm_per_ord", color="day_part", markers=True,
            color_discrete_map={"Day": TEAL, "Night": RED},
            labels={"week_num": "Week", "cm_per_ord": "CM / order (₹)", "day_part": ""},
            title="Contribution margin per order by week",
        )
        fig2.update_traces(line=dict(width=2.5), marker=dict(size=7))
        fig2.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        st.plotly_chart(style_fig(fig2, 350), width="stretch")

    c3, c4 = st.columns(2)
    city_df = (
        fdf.groupby(["city", "day_part"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            cm_per_ord=(cm_col, "mean"),
            total_cm=(cm_col, "sum"),
            on_time_pct=("is_on_time", lambda s: s.mean() * 100),
        )
    )
    with c3:
        fig3 = px.bar(
            city_df, x="city", y="net_gmv", color="day_part", barmode="group",
            color_discrete_map={"Day": SLATE_LIGHT, "Night": TEAL},
            labels={"net_gmv": "Net GMV (₹)", "city": "", "day_part": ""},
            title="Net GMV by city and day part",
        )
        st.plotly_chart(style_fig(fig3, 335), width="stretch")

    with c4:
        fig4 = px.bar(
            city_df, x="city", y="cm_per_ord", color="day_part", barmode="group",
            color_discrete_map={"Day": TEAL, "Night": RED},
            labels={"cm_per_ord": "CM / order (₹)", "city": "", "day_part": ""},
            title="Contribution margin per order by city",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        st.plotly_chart(style_fig(fig4, 335), width="stretch")

    st.subheader("Segment summary")
    st.dataframe(
        city_df.style.format({
            "orders": "{:,.0f}", "net_gmv": "₹{:,.0f}", "aov": "₹{:,.2f}",
            "cm_per_ord": "₹{:+.2f}", "total_cm": "₹{:,.0f}", "on_time_pct": "{:.2f}%",
        }),
        width="stretch",
    )

# ------------------------------------------------------------------
# TAB 2: UNIT ECONOMICS & DRILL-DOWN
# ------------------------------------------------------------------
with tab2:
    st.subheader("Margin build-up per delivered order")
    buildup = (
        fdf.groupby("day_part", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_gmv=("gmv", "mean"),
            avg_disc=("discount", "mean"),
            avg_fee=("delivery_fee", "mean"),
            avg_net_rev=("net_revenue", "mean"),
            avg_rider=("rider_cost", "mean"),
            avg_pkg=("packaging_cost", "mean"),
            avg_store=("night_store_cost_alloc", "mean"),
            avg_cm_var=("cm_before_store_cost", "mean"),
            avg_cm=(cm_col, "mean"),
            total_cm=(cm_col, "sum"),
        )
    )
    st.dataframe(
        buildup.style.format({
            "orders": "{:,.0f}", "avg_gmv": "₹{:.2f}", "avg_disc": "₹{:.2f}", "avg_fee": "₹{:.2f}",
            "avg_net_rev": "₹{:.2f}", "avg_rider": "₹{:.2f}", "avg_pkg": "₹{:.2f}",
            "avg_store": "₹{:.2f}", "avg_cm_var": "₹{:+.2f}", "avg_cm": "₹{:+.2f}", "total_cm": "₹{:,.0f}",
        }),
        width="stretch",
    )

    c1, c2 = st.columns(2)
    hr_df = (
        fdf.groupby(["hour_ist", "day_part"], as_index=False)
        .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), avg_cm_var=("cm_before_store_cost", "mean"))
    )
    with c1:
        fig_hr = px.bar(
            hr_df, x="hour_ist", y="avg_cm", color="day_part",
            color_discrete_map={"Day": TEAL, "Night": RED},
            labels={"hour_ist": "Hour of day (IST)", "avg_cm": "CM / order (₹)", "day_part": ""},
            title="Contribution margin by hour (IST)",
        )
        fig_hr.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        fig_hr.update_xaxes(dtick=1)
        st.plotly_chart(style_fig(fig_hr, 350), width="stretch")

    with c2:
        band_df = (
            fdf.groupby("hour_band", as_index=False)
            .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), total_cm=(cm_col, "sum"))
            .sort_values("hour_band")
        )
        fig_b = px.bar(
            band_df, x="hour_band", y="total_cm",
            color=band_df["total_cm"] >= 0,
            color_discrete_map={True: TEAL, False: RED},
            labels={"hour_band": "", "total_cm": "Total CM (₹)"},
            title="Total contribution margin by hour band",
        )
        fig_b.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_b, 350), width="stretch")

    st.subheader("City breakeven density (post-launch night operations)")
    be_df = load_csv("m2_city_breakeven.csv")
    st.dataframe(be_df, width="stretch")

    st.subheader("Store-level and daily drill-down")
    drill_city = st.selectbox("Filter city", ["All"] + cities, key="drill_city")
    ddf = fdf if drill_city == "All" else fdf[fdf["city"] == drill_city]
    store_df = (
        ddf.groupby(["store_id", "city", "store_night_enabled"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            active_dates=("order_date_ist", "nunique"),
            aov=("gmv", "mean"),
            cm_var=("cm_before_store_cost", "mean"),
            store_cost=("night_store_cost_alloc", "mean"),
            cm_per_ord=(cm_col, "mean"),
            total_cm=(cm_col, "sum"),
            on_time_pct=("is_on_time", lambda s: s.mean() * 100),
        )
        .sort_values("cm_per_ord", ascending=True)
    )
    store_df["orders_per_active_day"] = store_df["orders"] / store_df["active_dates"].clip(lower=1)
    st.dataframe(
        store_df.style.format({
            "orders": "{:,.0f}", "orders_per_active_day": "{:.1f}", "aov": "₹{:.2f}",
            "cm_var": "₹{:+.2f}", "store_cost": "₹{:.2f}", "cm_per_ord": "₹{:+.2f}",
            "total_cm": "₹{:,.0f}", "on_time_pct": "{:.1f}%",
        }),
        width="stretch",
    )

    sel_store = st.selectbox("Select store for daily orders", store_df["store_id"].tolist())
    sdf = ddf[ddf["store_id"] == sel_store].groupby("order_date_ist", as_index=False).agg(
        orders=("order_id", "count"),
        net_gmv=("net_gmv", "sum"),
        cm_per_ord=(cm_col, "mean"),
    )
    fig_s = px.bar(
        sdf, x="order_date_ist", y="orders", color="cm_per_ord",
        color_continuous_scale=[[0.0, RED], [0.5, "#E5E7EB"], [1.0, TEAL]],
        labels={"order_date_ist": "Date", "orders": "Orders", "cm_per_ord": "CM/ord (₹)"},
        title=f"Daily volume and margin — store {sel_store}",
    )
    st.plotly_chart(style_fig(fig_s, 315), width="stretch")

# ------------------------------------------------------------------
# TAB 3: EXPERIMENT READOUT (M4)
# ------------------------------------------------------------------
with tab3:
    st.subheader("Free delivery (₹0) vs control (₹25) readout")
    srm_df = load_csv("m4_srm_check.csv")
    bal_df = load_csv("m4_covariate_balance.csv")
    eff_df = load_csv("m4_experiment_effects.csv")
    nov_df = load_csv("m4_novelty_by_week.csv")
    hte_df = load_csv("m4_hte_by_city.csv")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Sample ratio mismatch (SRM) check**")
        st.dataframe(srm_df, width="stretch")
    with c2:
        st.markdown("**Pre-launch covariate balance (W1–W8)**")
        st.dataframe(bal_df, width="stretch")

    st.markdown("**Treatment effects (95% confidence intervals)**")
    st.dataframe(
        eff_df.style.format({
            "free_delivery": "{:.4f}", "control": "{:.4f}", "abs_diff": "{:+.4f}",
            "rel_lift_pct": lambda x: f"{x:+.2f}%" if pd.notna(x) else "—",
            "ci_95_low": "{:+.4f}", "ci_95_high": "{:+.4f}", "p_value": "{:.4g}",
        }),
        width="stretch",
    )

    c3, c4 = st.columns(2)
    with c3:
        nt = summary_meta["novelty_trend"]
        fig_nov = go.Figure()
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_ci_high_pct"],
            mode="lines", line=dict(width=0), showlegend=False,
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_ci_low_pct"],
            mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor="rgba(15,118,110,0.12)", name="95% CI",
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_lift_pct"],
            mode="lines+markers+text", text=[f"{v:+.1f}%" for v in nov_df["rel_lift_pct"]],
            textposition="top center", textfont=dict(color=INK, size=10),
            line=dict(color=TEAL, width=2.5), marker=dict(size=7, color=TEAL), name="Lift %",
        ))
        fig_nov.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        fig_nov.update_layout(
            title=f"Weekly lift % (slope = {nt['slope_per_week_pct_pts']:+.2f} pp/wk, p = {nt['p_value_slope']:.3f})",
            xaxis_title="Week", yaxis_title="Lift in night orders / user (%)",
        )
        st.plotly_chart(style_fig(fig_nov, 355), width="stretch")

    with c4:
        fig_hte = px.bar(
            hte_df, x="city", y="night_ord_lift_pct", color="night_cm_var_diff_inr",
            color_continuous_scale=[[0.0, RED], [1.0, AMBER]],
            labels={"night_ord_lift_pct": "Night order lift (%)", "night_cm_var_diff_inr": "Δ CM var / user (₹)", "city": ""},
            title="Lift % vs variable margin change by city",
        )
        st.plotly_chart(style_fig(fig_hte, 355), width="stretch")

    st.caption("Compliance: 100% of control night orders (13,589) paid ₹25; 100% of free_delivery night orders (15,754) paid ₹0; 100% of day orders paid ₹15.")

# ------------------------------------------------------------------
# TAB 4: THE 12 BUSINESS QUESTIONS (M3)
# ------------------------------------------------------------------
with tab4:
    st.subheader("The 12 business questions and DuckDB SQL")
    q_sql_text = (ROOT / "sql" / "02_twelve_questions.sql").read_text(encoding="utf-8")
    stmts = [s.strip() for s in q_sql_text.split(";") if any(l.strip() and not l.strip().startswith("--") for l in s.splitlines())]
    q_titles = [
        "Q1. Delivered orders after cleaning (all 16 weeks)",
        "Q2. Net GMV by city since launch, ranked",
        "Q3. Share of orders since launch that are night orders (%)",
        "Q4. Average order value (GMV) of night and day orders since launch",
        "Q5. On-time % for night and day orders since launch",
        "Q6. Contribution margin per order for night and day since launch",
        "Q7. City with most negative contribution margin per night order",
        "Q8. Night repeat rate (% with ≥2 night orders since launch)",
        "Q9. Refund rate (refunded GMV as % of GMV) night vs day since launch",
        "Q10. Duplicate order rows removed",
        "Q11. Raw rows with timestamps in UTC",
        "Q12. Experiment: night orders/user in free_delivery vs control & % lift",
    ]
    for i, (title, sql_block) in enumerate(zip(q_titles, stmts), start=1):
        with st.expander(title, expanded=(i <= 3)):
            qdf = load_csv(f"q{i:02d}.csv")
            st.dataframe(qdf, width="stretch")
            st.code(sql_block, language="sql")

# ------------------------------------------------------------------
# TAB 5: DATA QUALITY (M1)
# ------------------------------------------------------------------
with tab5:
    st.subheader("Data quality issues, counts, and fixes")
    st.dataframe(load_csv("m1_data_quality_summary.csv"), width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        wf = load_csv("m1_cleaning_waterfall.csv")
        fig_wf = px.bar(wf, x="stage", y="rows", text="rows", title="Cleaning waterfall (340,249 → 316,981)")
        fig_wf.update_traces(
            texttemplate="%{text:,}", textposition="outside",
            marker=dict(color=[SLATE_LIGHT, SLATE, AMBER, RED, TEAL]),
        )
        fig_wf.update_yaxes(range=[290000, 355000])
        st.plotly_chart(style_fig(fig_wf, 350), width="stretch")
    with c2:
        cv = load_csv("m1_city_variants.csv")
        st.markdown("**City spelling normalization (13 variants → 4 cities)**")
        st.dataframe(cv, width="stretch")

    st.info(
        f"**Two key caveats caught during profiling:**  \n"
        f"1. Exact row deduplication removes only **{m1_meta['exact_dups']:,}** rows, missing **{m1_meta['diff_dups_caught']:,}** duplicate `order_id`s whose copies differed by raw city spelling or UTC/IST timestamp format.  \n"
        f"2. Every refund row is stamped exactly 6 hours after its parent order, flipping **{m1_meta['refund_night_day_flips']:,}** refunds between day and night (and **{m1_meta['refund_launch_boundary_flips']}** across the launch date) unless joined by `order_id`."
    )

# ------------------------------------------------------------------
# TAB 6: BONUS — SPILLOVER & FORECAST
# ------------------------------------------------------------------
with tab6:
    st.subheader("Do night users order more during the day?")
    tiers = load_csv("bonus_spillover_tiers.csv")
    sp = summary_meta["spillover_summary"]
    b1, b2, b3 = st.columns(3)
    b1.metric("Pre-launch day orders (night vs non)", f"{sp['night_user_pre_day_ord']:.2f} vs {sp['non_night_user_pre_day_ord']:.2f}", "Selection check")
    b2.metric("Obs DiD (night vs non, day orders)", f"{sp['did_diff_test']['diff']:+.3f}", f"p = {sp['did_diff_test']['p_value']:.3g}")
    b3.metric("Exp DiD (free deliv vs control)", f"{sp['exp_day_did']['diff']:+.3f}", f"p = {sp['exp_day_did']['p_value']:.3g}")
    st.dataframe(tiers, width="stretch")

    st.subheader("4-week night demand forecast (Weeks 17–20)")
    fc_df = load_csv("bonus_forecast_daily.csv")
    fc_df["ds"] = pd.to_datetime(fc_df["ds"])
    fc_city = st.selectbox("Select city", ["All Cities", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])
    if fc_city == "All Cities":
        fplot = fc_df.groupby(["ds", "is_forecast"], as_index=False)[["forecast", "pi_low_95", "pi_high_95"]].sum()
    else:
        fplot = fc_df[fc_df["city"] == fc_city].copy()
    hist_f = fplot[~fplot["is_forecast"]].sort_values("ds")
    fut_f = fplot[fplot["is_forecast"]].sort_values("ds")
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist_f["ds"], y=hist_f["forecast"], mode="lines", name="Actual (W9–W16)", line=dict(color=INK, width=2)))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_high_95"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_low_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(15,118,110,0.13)", name="95% PI"))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["forecast"], mode="lines", name="Forecast (W17–W20)", line=dict(color=TEAL, width=2.2, dash="dash")))
    fig_fc.update_layout(title=f"Daily night orders forecast — {fc_city}")
    st.plotly_chart(style_fig(fig_fc, 355), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Backtest accuracy (train W9–W14, test W15–W16)**")
        st.dataframe(load_csv("bonus_forecast_backtest.csv"), width="stretch")
    with c2:
        st.markdown("**Weekly forecast (W17–W20)**")
        st.dataframe(load_csv("bonus_forecast_weekly.csv"), width="stretch")

# ------------------------------------------------------------------
# TAB 7: BONUS — ASK THE DATA CHAT
# ------------------------------------------------------------------
with tab7:
    st.subheader("Ask the data")
    st.caption("Ask a question in plain English, click a sample prompt, or run a read-only `SELECT` / `WITH` DuckDB query.")

    chip_cols = st.columns(3)
    clicked_q = None
    for idx, sq in enumerate(SUGGESTED_QUESTIONS[:6]):
        if chip_cols[idx % 3].button(sq, key=f"sq_{idx}", width="stretch"):
            clicked_q = sq

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    user_q = st.chat_input("e.g., Which store loses the most money at night in Gurugram?")
    active_q = clicked_q or user_q
    if active_q:
        ans_md, sql_exec, res_df = answer_question(active_q)
        st.session_state.chat_history.append((active_q, ans_md, sql_exec, res_df))

    for q_txt, ans_md, sql_exec, res_df in reversed(st.session_state.chat_history):
        with st.chat_message("user"):
            st.write(q_txt)
        with st.chat_message("assistant"):
            st.markdown(ans_md)
            if len(res_df) > 0:
                st.dataframe(res_df, width="stretch")
            if sql_exec:
                with st.expander("View SQL"):
                    st.code(sql_exec, language="sql")
