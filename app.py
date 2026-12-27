"""
Zippto Night Owl — Analytics Dashboard (Streamlit + Plotly + DuckDB).

Covers M1–M5, Bonus Spillover & 4-week Forecast, and 'Ask the Data' SQL chat.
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
    page_title="Zippto Night Owl — Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Color Palette (vibrant, warm editorial — Figma / Arc / Zepto vibe)
# ------------------------------------------------------------------
INK = "#18181B"
MUTED = "#52525B"
VIOLET = "#7C3AED"
CORAL = "#E11D48"
TEAL = "#0D9488"
BLUE = "#2563EB"
AMBER = "#D97706"
LILAC_SOFT = "#C4B5FD"
GRID = "#F1EFF7"
BORDER = "#E4E1EE"


def style_fig(fig: go.Figure, height: int = 358) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Plus Jakarta Sans, Inter, sans-serif", color=INK, size=12),
        title=dict(font=dict(size=13.5, color=INK, family="Plus Jakarta Sans, Inter, sans-serif"), x=0.02, y=0.96),
        margin=dict(l=16, r=16, t=46, b=56),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.20,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color=MUTED),
        ),
        xaxis=dict(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED)),
        yaxis=dict(gridcolor=GRID, linecolor="rgba(0,0,0,0)", zerolinecolor="#D4D0E5", tickfont=dict(color=MUTED)),
        hoverlabel=dict(bgcolor="#18181B", bordercolor="#7C3AED", font_color="#FFFFFF"),
    )
    return fig


# ------------------------------------------------------------------
# Colorful, Tactile Pastel-Editorial CSS
# ------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(520px circle at 6% 4%, rgba(196, 181, 253, 0.28), transparent 60%),
        radial-gradient(480px circle at 94% 6%, rgba(254, 215, 170, 0.30), transparent 58%),
        radial-gradient(560px circle at 86% 92%, rgba(167, 243, 208, 0.24), transparent 60%),
        #FAF8FF !important;
    color: #18181B;
    font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
}

header[data-testid="stHeader"] {
    background: rgba(250, 248, 255, 0.78) !important;
    backdrop-filter: blur(10px);
}

.block-container {
    padding-top: 1.3rem;
    padding-bottom: 2.5rem;
    max-width: 1400px;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1.5px solid #EAE6F5;
}
section[data-testid="stSidebar"] h2 {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.18rem;
    color: #18181B;
    letter-spacing: -0.025em;
}
span[data-baseweb="tag"] {
    background: #EDE9FE !important;
    color: #5B21B6 !important;
    border: 1px solid #C4B5FD !important;
    border-radius: 999px !important;
    font-weight: 600;
}

/* Header block */
.hero-card {
    background: #FFFFFF;
    border: 1.5px solid #E4DDF7;
    border-radius: 20px;
    padding: 20px 24px 18px 24px;
    box-shadow: 0 4px 0 #EAE5FA, 0 12px 26px rgba(124, 58, 237, 0.06);
    margin-bottom: 18px;
}
.hero-tags {
    display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 10px;
}
.tag-pill {
    font-family: 'DM Mono', monospace;
    font-size: 0.69rem;
    font-weight: 500;
    padding: 4px 10px;
    border-radius: 999px;
    letter-spacing: 0.02em;
}
.tag-purple { background: #EDE9FE; color: #6D28D9; border: 1px solid #DDD6FE; }
.tag-mint   { background: #CCFBF1; color: #0F766E; border: 1px solid #99F6E4; }
.tag-peach  { background: #FFEDD5; color: #C2410C; border: 1px solid #FED7AA; }

.hero-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.95rem;
    font-weight: 800;
    color: #18181B;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin: 0 0 6px 0;
}
.hero-title span { color: #7C3AED; }
.hero-copy {
    font-size: 0.92rem;
    color: #3F3F46;
    line-height: 1.52;
    margin: 0;
    max-width: 1040px;
}
.hero-verdict {
    display: inline-block;
    margin-top: 11px;
    padding: 6px 13px;
    border-radius: 10px;
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    color: #065F46;
    font-size: 0.82rem;
    font-weight: 600;
}

/* Pastel color-coded KPI tiles with tactile hover lift */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 20px;
}
@media (max-width: 1220px) { .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (max-width: 720px)  { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

.kpi-tile {
    border-radius: 16px;
    padding: 14px 14px 13px 14px;
    border: 1.5px solid var(--bd, #E4E1EE);
    background: var(--bg, #FFFFFF);
    box-shadow: 3px 3px 0 rgba(24, 24, 27, 0.06);
    transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease;
}
.kpi-tile:hover {
    transform: translate(-1px, -5px);
    box-shadow: 5px 8px 0 rgba(24, 24, 27, 0.09);
}
.c-sky    { --bg: #EFF6FF; --bd: #BFDBFE; }
.c-violet { --bg: #F3EEFF; --bd: #DDD6FE; }
.c-butter { --bg: #FEF9E7; --bd: #FDE68A; }
.c-rose   { --bg: #FFF1F2; --bd: #FECDD3; }
.c-mint   { --bg: #ECFDF5; --bd: #A7F3D0; }
.c-peach  { --bg: #FFF3EB; --bd: #FED7AA; }
.c-cyan   { --bg: #ECFEFF; --bd: #A5F3FC; }

.kpi-lbl {
    font-size: 0.72rem;
    font-weight: 600;
    color: #52525B;
    margin-bottom: 6px;
}
.kpi-num {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: clamp(1.02rem, 1.32vw, 1.34rem);
    font-weight: 800;
    color: #18181B;
    letter-spacing: -0.025em;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    line-height: 1.18;
}
.kpi-sub {
    margin-top: 5px;
    font-family: 'DM Mono', monospace;
    font-size: 0.67rem;
    color: #52525B;
}
.kpi-sub.pos { color: #0F766E; font-weight: 500; }
.kpi-sub.neg { color: #BE123C; font-weight: 500; }

/* Native Streamlit metrics (Bonus tab) */
div[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1.5px solid #E4DDF7 !important;
    border-radius: 14px !important;
    padding: 13px 16px !important;
    box-shadow: 3px 3px 0 rgba(124, 58, 237, 0.08);
    transition: transform 0.18s ease;
}
div[data-testid="stMetric"]:hover { transform: translateY(-3px); }
div[data-testid="stMetricLabel"] p {
    font-size: 0.73rem !important; font-weight: 600 !important; color: #52525B !important;
}
div[data-testid="stMetricValue"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.4rem !important; font-weight: 800 !important; color: #18181B !important;
}

/* Rounded pill tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 7px;
    background: #FFFFFF;
    padding: 6px;
    border-radius: 14px;
    border: 1.5px solid #EAE6F5;
    box-shadow: 0 2px 10px rgba(24, 24, 27, 0.03);
    margin-bottom: 16px;
    flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px !important;
    padding: 8px 15px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    color: #52525B !important;
    background: transparent !important;
    border: none !important;
    transition: background 0.15s ease, color 0.15s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    background: #F3EEFF !important;
    color: #5B21B6 !important;
}
.stTabs [aria-selected="true"] {
    background: #7C3AED !important;
    color: #FFFFFF !important;
    box-shadow: 0 3px 10px rgba(124, 58, 237, 0.28);
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* Colorful takeaway bento cards */
.story-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 13px;
    margin-bottom: 16px;
}
@media (max-width: 900px) { .story-grid { grid-template-columns: 1fr; } }

.story-card {
    border-radius: 16px;
    padding: 15px 17px;
    border: 1.5px solid var(--sbd, #E4E1EE);
    background: var(--sbg, #FFFFFF);
    box-shadow: 3px 3px 0 rgba(24, 24, 27, 0.05);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.story-card:hover {
    transform: translateY(-4px);
    box-shadow: 4px 7px 0 rgba(24, 24, 27, 0.08);
}
.s-head {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
    color: var(--stxt, #6D28D9);
}
.s-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: #18181B;
    margin-bottom: 4px;
}
.s-body {
    font-size: 0.82rem;
    color: #3F3F46;
    line-height: 1.46;
}

/* Charts & Tables */
div[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1.5px solid #EAE6F5;
    border-radius: 16px;
    padding: 6px 6px 2px 6px;
    box-shadow: 3px 3px 0 rgba(24, 24, 27, 0.04);
    transition: transform 0.18s ease, border-color 0.18s ease;
}
div[data-testid="stPlotlyChart"]:hover {
    transform: translateY(-3px);
    border-color: #C4B5FD;
}
div[data-testid="stDataFrame"] {
    border: 1.5px solid #EAE6F5;
    border-radius: 12px;
    overflow: hidden;
    background: #FFFFFF;
}

/* Buttons in Ask the Data */
div[data-testid="stButton"] button {
    border-radius: 999px !important;
    border: 1.5px solid #DDD6FE !important;
    background: #FFFFFF !important;
    color: #4C1D95 !important;
    font-weight: 600 !important;
    font-size: 0.79rem !important;
    box-shadow: 2px 2px 0 rgba(124, 58, 237, 0.10);
    transition: all 0.16s ease !important;
}
div[data-testid="stButton"] button:hover {
    background: #F3EEFF !important;
    border-color: #7C3AED !important;
    transform: translateY(-2px);
}

h2, h3 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700 !important;
    color: #18181B !important;
    letter-spacing: -0.02em;
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading dataset...")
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

# Sidebar filters
with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("Midnight-to-4 AM delivery analytics")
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
        help="Official formula: 22% × (GMV − discount) + fee − rider − packaging − allocated ₹2,300/store-night.",
    )
    cm_col = "contribution_margin" if margin_mode.startswith("Official") else "cm_net_of_refund_margin"

    st.divider()
    st.caption(
        f"Clean orders: **{len(df_all):,}**  \n"
        f"Raw rows: **{m1_meta['raw_rows']:,}**  \n"
        f"3 Aug – 22 Nov 2026 (IST)"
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

# Hero card
st.markdown(
    """
<div class="hero-card">
    <div class="hero-tags">
        <span class="tag-pill tag-purple">00:00–04:00 IST</span>
        <span class="tag-pill tag-mint">4 Cities · 16 Weeks</span>
        <span class="tag-pill tag-peach">42k A/B Experiment</span>
    </div>
    <h1 class="hero-title">Zippto <span>Night Owl</span> — Late-Night Review</h1>
    <p class="hero-copy">
        Finance thinks nights burn cash; Growth thinks they build a habit. After cleaning 340k raw rows, checking unit economics across all 896 store-nights, and unpacking the free-delivery test, the answer is clear: <b>every night order makes +₹48.71 before store overhead</b> (+₹61.99 at ₹25 fee), but low density in <b>Gurugram &amp; Hyderabad</b> drives <b>83.8%</b> of losses — and free delivery's Week 9 bump vanished by Week 16.
    </p>
    <span class="hero-verdict">Recommendation: Keep selectively · End ₹0 fee waiver · Consolidate GGN &amp; HYD to 2 hubs · Protect BLR &amp; MUM</span>
</div>
""",
    unsafe_allow_html=True,
)

if len(fdf) == 0:
    st.warning("No orders match the current sidebar filters. Please widen your selection.")
    st.stop()

# KPI metrics
n_orders = len(fdf)
net_gmv = float(fdf["net_gmv"].sum())
aov = float(fdf["gmv"].mean())
cm_per_ord = float(fdf[cm_col].mean())
total_cm = float(fdf[cm_col].sum())
on_time_pct = float(fdf["is_on_time"].mean() * 100)
refund_pct = float(fdf["refund_amount"].sum() / fdf["gmv"].sum() * 100) if fdf["gmv"].sum() > 0 else 0.0
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) > 0 else 0.0

cm_tile_cls = "c-mint" if cm_per_ord >= 0 else "c-rose"
cm_sub_cls = "pos" if cm_per_ord >= 0 else "neg"
ot_sub_cls = "pos" if on_time_pct >= 75 else ""

st.markdown(
    f"""
<div class="kpi-grid">
    <div class="kpi-tile c-sky">
        <div class="kpi-lbl">Delivered orders</div>
        <div class="kpi-num">{n_orders:,}</div>
        <div class="kpi-sub">W{wk_range[0]}–W{wk_range[1]} filtered</div>
    </div>
    <div class="kpi-tile c-violet">
        <div class="kpi-lbl">Net GMV</div>
        <div class="kpi-num">₹{net_gmv/1e6:,.2f}M</div>
        <div class="kpi-sub">after refunds</div>
    </div>
    <div class="kpi-tile c-butter">
        <div class="kpi-lbl">AOV (GMV)</div>
        <div class="kpi-num">₹{aov:,.1f}</div>
        <div class="kpi-sub">per order</div>
    </div>
    <div class="kpi-tile {cm_tile_cls}">
        <div class="kpi-lbl">CM / order</div>
        <div class="kpi-num">₹{cm_per_ord:+.2f}</div>
        <div class="kpi-sub {cm_sub_cls}">₹{total_cm/1e5:+.2f}L total</div>
    </div>
    <div class="kpi-tile c-cyan">
        <div class="kpi-lbl">Repeat rate</div>
        <div class="kpi-num">{repeat_rate:.1f}%</div>
        <div class="kpi-sub">2+ orders in view</div>
    </div>
    <div class="kpi-tile c-mint">
        <div class="kpi-lbl">On-time %</div>
        <div class="kpi-num">{on_time_pct:.1f}%</div>
        <div class="kpi-sub {ot_sub_cls}">within SLA</div>
    </div>
    <div class="kpi-tile c-peach">
        <div class="kpi-lbl">Refund rate</div>
        <div class="kpi-num">{refund_pct:.2f}%</div>
        <div class="kpi-sub">refunded / GMV</div>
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
<div class="story-grid">
    <div class="story-card" style="--sbg:#F3EEFF; --sbd:#DDD6FE; --stxt:#6D28D9;">
        <div class="s-head">01 · Store Density</div>
        <div class="s-title">Two cities carry 84% of the loss</div>
        <div class="s-body">Hyderabad (−₹52.14/ord) and Gurugram (−₹50.65/ord) average ~23 orders per store-night vs ~37 breakeven at ₹25 fee. Bengaluru's SBEN01 already turns +₹0.25/ord.</div>
    </div>
    <div class="story-card" style="--sbg:#FFF1F2; --sbd:#FECDD3; --stxt:#BE123C;">
        <div class="s-head">02 · Novelty Decay</div>
        <div class="s-title">Free delivery's bump faded to zero</div>
        <div class="s-body">Lift slid from +36.6% in Week 9 down to +7.5% in Week 15 (not sig.) and −0.03% in Week 16 (p = 0.994), costing ₹12.48/user in variable margin.</div>
    </div>
    <div class="story-card" style="--sbg:#ECFDF5; --sbd:#A7F3D0; --stxt:#047857;">
        <div class="s-head">03 · Habit Check</div>
        <div class="s-title">No daytime spillover yet</div>
        <div class="s-body">Night users aren't ordering more by day — experiment ITT is +0.033 ord/user (p = 0.275) and within-user DiD is −0.053 (p = 0.089).</div>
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
            color_discrete_map={"Day": LILAC_SOFT, "Night": VIOLET},
            labels={"week_num": "Week (W9 = Launch)", "orders": "Delivered orders", "day_part": ""},
            title="Delivered orders by week",
        )
        st.plotly_chart(style_fig(fig, 350), width="stretch")

    with c2:
        fig2 = px.line(
            wk_df, x="week_num", y="cm_per_ord", color="day_part", markers=True,
            color_discrete_map={"Day": TEAL, "Night": CORAL},
            labels={"week_num": "Week", "cm_per_ord": "CM / order (₹)", "day_part": ""},
            title="Contribution margin per order by week",
        )
        fig2.update_traces(line=dict(width=3), marker=dict(size=8))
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
            color_discrete_map={"Day": BLUE, "Night": VIOLET},
            labels={"net_gmv": "Net GMV (₹)", "city": "", "day_part": ""},
            title="Net GMV by city & day part",
        )
        st.plotly_chart(style_fig(fig3, 338), width="stretch")

    with c4:
        fig4 = px.bar(
            city_df, x="city", y="cm_per_ord", color="day_part", barmode="group",
            color_discrete_map={"Day": TEAL, "Night": CORAL},
            labels={"cm_per_ord": "CM / order (₹)", "city": "", "day_part": ""},
            title="CM per order by city",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        st.plotly_chart(style_fig(fig4, 338), width="stretch")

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
            color_discrete_map={"Day": TEAL, "Night": CORAL},
            labels={"hour_ist": "Hour of day (IST)", "avg_cm": "CM / order (₹)", "day_part": ""},
            title="Contribution margin by hour (IST)",
        )
        fig_hr.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        fig_hr.update_xaxes(dtick=1)
        st.plotly_chart(style_fig(fig_hr, 352), width="stretch")

    with c2:
        band_df = (
            fdf.groupby("hour_band", as_index=False)
            .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), total_cm=(cm_col, "sum"))
            .sort_values("hour_band")
        )
        fig_b = px.bar(
            band_df, x="hour_band", y="total_cm",
            color=band_df["total_cm"] >= 0,
            color_discrete_map={True: VIOLET, False: CORAL},
            labels={"hour_band": "", "total_cm": "Total CM (₹)"},
            title="Total contribution margin by hour band",
        )
        fig_b.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_b, 352), width="stretch")

    st.subheader("City breakeven density (post-launch night operations)")
    be_df = load_csv("m2_city_breakeven.csv")
    st.dataframe(be_df, width="stretch")

    st.subheader("Store-level & daily drill-down")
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
        color_continuous_scale=[[0.0, CORAL], [0.5, "#FDE68A"], [1.0, TEAL]],
        labels={"order_date_ist": "Date", "orders": "Orders", "cm_per_ord": "CM/ord (₹)"},
        title=f"Daily volume & margin — store {sel_store}",
    )
    st.plotly_chart(style_fig(fig_s, 318), width="stretch")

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
            fillcolor="rgba(124,58,237,0.13)", name="95% CI",
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_lift_pct"],
            mode="lines+markers+text", text=[f"{v:+.1f}%" for v in nov_df["rel_lift_pct"]],
            textposition="top center", textfont=dict(color=INK, size=10.5),
            line=dict(color=VIOLET, width=3), marker=dict(size=8, color=CORAL), name="Lift %",
        ))
        fig_nov.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        fig_nov.update_layout(
            title=f"Weekly lift % (slope = {nt['slope_per_week_pct_pts']:+.2f} pp/wk, p = {nt['p_value_slope']:.3f})",
            xaxis_title="Week", yaxis_title="Lift in night orders / user (%)",
        )
        st.plotly_chart(style_fig(fig_nov, 360), width="stretch")

    with c4:
        fig_hte = px.bar(
            hte_df, x="city", y="night_ord_lift_pct", color="night_cm_var_diff_inr",
            color_continuous_scale=[[0.0, CORAL], [1.0, AMBER]],
            labels={"night_ord_lift_pct": "Night order lift (%)", "night_cm_var_diff_inr": "Δ CM var / user (₹)", "city": ""},
            title="Lift % vs variable margin change by city",
        )
        st.plotly_chart(style_fig(fig_hte, 360), width="stretch")

    st.caption("Compliance: 100% of control night orders (13,589) paid ₹25; 100% of free_delivery night orders (15,754) paid ₹0; 100% of day orders paid ₹15.")

# ------------------------------------------------------------------
# TAB 4: THE 12 BUSINESS QUESTIONS (M3)
# ------------------------------------------------------------------
with tab4:
    st.subheader("The 12 business questions & DuckDB SQL")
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
    st.subheader("Data quality issues, counts & fixes")
    st.dataframe(load_csv("m1_data_quality_summary.csv"), width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        wf = load_csv("m1_cleaning_waterfall.csv")
        fig_wf = px.bar(wf, x="stage", y="rows", text="rows", title="Cleaning waterfall (340,249 → 316,981)")
        fig_wf.update_traces(
            texttemplate="%{text:,}", textposition="outside",
            marker=dict(color=[LILAC_SOFT, BLUE, AMBER, CORAL, TEAL]),
        )
        fig_wf.update_yaxes(range=[290000, 355000])
        st.plotly_chart(style_fig(fig_wf, 352), width="stretch")
    with c2:
        cv = load_csv("m1_city_variants.csv")
        st.markdown("**City spelling normalization (13 variants → 4 cities)**")
        st.dataframe(cv, width="stretch")

    st.info(
        f"**Two subtle traps caught during profiling:**  \n"
        f"1. Exact row dedup removes only **{m1_meta['exact_dups']:,}** rows, missing **{m1_meta['diff_dups_caught']:,}** duplicate `order_id`s whose copies differed by raw city spelling or UTC/IST timestamp format.  \n"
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
    fig_fc.add_trace(go.Scatter(x=hist_f["ds"], y=hist_f["forecast"], mode="lines", name="Actual (W9–W16)", line=dict(color=BLUE, width=2.4)))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_high_95"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_low_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(124,58,237,0.14)", name="95% PI"))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["forecast"], mode="lines", name="Forecast (W17–W20)", line=dict(color=VIOLET, width=2.5, dash="dash")))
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
    st.caption("Ask a question in plain English, pick a prompt below, or run a read-only `SELECT` / `WITH` DuckDB query.")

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
