"""
Zippto Night Owl — Analytics Dashboard (Streamlit + Plotly + DuckDB).

Covers:
  - M1: Data quality audit & waterfall
  - M2: Unit economics, 24-hour curve, city breakeven, store/day drill-down
  - M3: All 12 business questions with live DuckDB SQL
  - M4: Free-delivery A/B experiment (SRM, covariate balance, ITT/CUPED, novelty decay)
  - M5: Interactive KPI dashboard with dynamic filters
  - Bonus: Daytime spillover check, 4-week OLS demand forecast, and 'Ask the Data' SQL chat
"""

# `from __future__ import annotations` defers type-hint evaluation so modern syntax
# like `list[str]` or `dict | None` works cleanly across Python versions.
from __future__ import annotations

# Standard library imports for parsing JSON metadata and handling cross-platform file paths.
import json
from pathlib import Path

# Third-party analytics & visualization libraries:
# - pandas: tabular DataFrame manipulation (filtering, grouping, aggregation)
# - plotly.express (px): concise high-level chart builder
# - plotly.graph_objects (go): fine-grained control (CI bands, custom hover/traces)
# - streamlit (st): turns a top-to-bottom Python script into an interactive web app
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Local helper module for the Bonus 'Ask the Data' natural-language/SQL chat tab.
from src.ask_data import SUGGESTED_QUESTIONS, answer_question

# ------------------------------------------------------------------
# Paths (Cross-Platform)
# ------------------------------------------------------------------
# Using Path(__file__).resolve().parent anchors paths relative to app.py itself,
# which prevents FileNotFoundError on Linux (Streamlit Cloud) vs Windows.
ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"

# Configure page-level browser metadata BEFORE calling any other Streamlit UI element.
# layout="wide" lets multi-column charts and 7 KPI cards breathe across laptop/desktop widths.
st.set_page_config(
    page_title="Zippto Night Owl — Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Dark Editorial Color Palette
# ------------------------------------------------------------------
# Keeping semantic colors centralized makes dark/light tuning consistent across every chart:
#   - VIOLET / BLUE: Night volume & primary highlights
#   - TEAL: Positive margin / Day baseline / healthy SLA
#   - CORAL: Negative margin / losses / decay alerts
#   - AMBER: Caution / intermediate costs / promo categories
INK = "#F3F4F6"         # Primary text color on dark surfaces (high contrast, avoids harsh #FFFFFF glare)
MUTED = "#A1A1AA"       # Secondary labels, axis ticks, captions
VIOLET = "#A78BFA"      # Softened violet (lighter tones pop cleanly on dark backgrounds)
CORAL = "#FB7185"       # Rose-coral for losses and negative contribution margin
TEAL = "#2DD4BF"        # Mint-teal for positive margin & healthy metrics
BLUE = "#60A5FA"        # Sky-blue for daytime comparison & baseline series
AMBER = "#FBBF24"       # Warm amber for intermediate/warning categories
LILAC_SOFT = "#6366F1"  # Deeper indigo-lilac for stacked day bars
CARD_BG = "#181A20"     # Solid card & chart background slightly elevated above #111216 canvas
GRID = "#272A34"        # Subtle horizontal gridline color (low visual noise)
BORDER = "#2F3340"      # Crisp hairline border separating cards and axes


def style_fig(fig: go.Figure, height: int = 362) -> go.Figure:
    """
    Apply a unified dark editorial style to every Plotly figure.

    Concepts used:
      - template="plotly_dark": switches default hover/axis/colorway rules to dark-mode friendly values.
      - Legend positioned BELOW the chart (y=-0.22): prevents horizontal legends from colliding
        with chart titles on narrower laptop viewports.
      - showgrid=False on X-axis & subtle Y-axis gridlines: reduces 'chartjunk' (Tufte principle)
        so readers focus on bar heights and trend slopes instead of background boxes.
    """
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor=CARD_BG,
        plot_bgcolor=CARD_BG,
        font=dict(family="Plus Jakarta Sans, Inter, sans-serif", color=INK, size=12),
        title=dict(font=dict(size=13.5, color=INK, family="Plus Jakarta Sans, Inter, sans-serif"), x=0.02, y=0.96),
        margin=dict(l=16, r=16, t=46, b=58),  # Extra bottom margin leaves room for legend below x-axis
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=MUTED),
        ),
        xaxis=dict(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED)),
        yaxis=dict(gridcolor=GRID, linecolor="rgba(0,0,0,0)", zerolinecolor="#4B5563", tickfont=dict(color=MUTED)),
        hoverlabel=dict(bgcolor="#0B0C10", bordercolor=VIOLET, font_color=INK),
    )
    return fig


# ------------------------------------------------------------------
# Custom CSS (Dark Colorful Editorial Theme)
# ------------------------------------------------------------------
# Streamlit renders Markdown; setting unsafe_allow_html=True lets us inject scoped CSS
# and clean HTML cards. Concepts used here:
#   - CSS Custom Properties (--bg, --bd): lets each KPI tile share one layout class while
#     swapping only its accent tint via modifier classes (.c-sky, .c-violet, etc.).
#   - CSS Grid with repeat(7, minmax(0, 1fr)): equal-width KPI strip that gracefully reflows
#     to 4 columns on tablets and 2 columns on phones via @media breakpoints.
#   - clamp(min, preferred, max): fluid typography so KPI figures never awkwardly wrap to 2 lines.
#   - font-variant-numeric: tabular-nums: aligns digits vertically like a financial statement.
#   - radial-gradient overlays: adds subtle depth (dark plum/teal/amber corner warmth) without neon glare.
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* Global dark canvas with subtle warm-toned corner washes */
.stApp {
    background:
        radial-gradient(560px circle at 6% 4%, rgba(139, 92, 246, 0.14), transparent 60%),
        radial-gradient(500px circle at 94% 6%, rgba(45, 212, 191, 0.10), transparent 58%),
        radial-gradient(580px circle at 86% 92%, rgba(251, 113, 133, 0.09), transparent 60%),
        #111216 !important;
    color: #F3F4F6;
    font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
}

/* Semi-transparent sticky top bar matching the dark canvas */
header[data-testid="stHeader"] {
    background: rgba(17, 18, 22, 0.84) !important;
    backdrop-filter: blur(10px);
    border-bottom: 1px solid #232631;
}

/* Constrain max reading width on ultra-wide monitors */
.block-container {
    padding-top: 1.3rem;
    padding-bottom: 2.5rem;
    max-width: 1400px;
}

/* Sidebar dark elevated surface */
section[data-testid="stSidebar"] {
    background: #15171D !important;
    border-right: 1px solid #262934;
}
section[data-testid="stSidebar"] h2 {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.18rem;
    color: #F9FAFB;
    letter-spacing: -0.025em;
}
/* Rounded pill styling for active multiselect filter tags */
span[data-baseweb="tag"] {
    background: rgba(139, 92, 246, 0.22) !important;
    color: #DDD6FE !important;
    border: 1px solid rgba(167, 139, 250, 0.45) !important;
    border-radius: 999px !important;
    font-weight: 600;
}

/* Hero summary card at the top of the dashboard */
.hero-card {
    background: #181A20;
    border: 1px solid #2D313F;
    border-radius: 18px;
    padding: 20px 24px 18px 24px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.32);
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
.tag-purple { background: rgba(139, 92, 246, 0.16); color: #C4B5FD; border: 1px solid rgba(167, 139, 250, 0.35); }
.tag-mint   { background: rgba(45, 212, 191, 0.14); color: #5EEAD4; border: 1px solid rgba(45, 212, 191, 0.34); }
.tag-peach  { background: rgba(251, 191, 36, 0.14); color: #FCD34D; border: 1px solid rgba(251, 191, 36, 0.34); }

.hero-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.92rem;
    font-weight: 800;
    color: #F9FAFB;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin: 0 0 6px 0;
}
.hero-title span { color: #A78BFA; }
.hero-copy {
    font-size: 0.91rem;
    color: #D4D4D8;
    line-height: 1.52;
    margin: 0;
    max-width: 1040px;
}
.hero-copy b { color: #FFFFFF; }
.hero-verdict {
    display: inline-block;
    margin-top: 11px;
    padding: 6px 13px;
    border-radius: 10px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.38);
    color: #6EE7B7;
    font-size: 0.81rem;
    font-weight: 600;
}

/* Responsive 7-column KPI grid */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 20px;
}
@media (max-width: 1220px) { .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (max-width: 720px)  { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* Color-tinted dark KPI tiles with crisp hover lift */
.kpi-tile {
    border-radius: 15px;
    padding: 14px 13px 13px 13px;
    border: 1px solid var(--bd, #2F3340);
    background: var(--bg, #181A20);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
    transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}
.kpi-tile:hover {
    transform: translateY(-4px);
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.38);
    border-color: var(--bd-hover, #8B5CF6);
}
/* Muted jewel-toned dark surfaces — colorful yet easy on the eyes */
.c-sky    { --bg: rgba(59, 130, 246, 0.11); --bd: rgba(96, 165, 250, 0.28); --bd-hover: #60A5FA; }
.c-violet { --bg: rgba(139, 92, 246, 0.12); --bd: rgba(167, 139, 250, 0.30); --bd-hover: #A78BFA; }
.c-butter { --bg: rgba(245, 158, 11, 0.11); --bd: rgba(251, 191, 36, 0.28); --bd-hover: #FBBF24; }
.c-rose   { --bg: rgba(244, 63, 94, 0.12);  --bd: rgba(251, 113, 133, 0.32); --bd-hover: #FB7185; }
.c-mint   { --bg: rgba(20, 184, 166, 0.12); --bd: rgba(45, 212, 191, 0.30); --bd-hover: #2DD4BF; }
.c-peach  { --bg: rgba(249, 115, 22, 0.11); --bd: rgba(251, 146, 60, 0.28); --bd-hover: #FB923C; }
.c-cyan   { --bg: rgba(6, 182, 212, 0.11);  --bd: rgba(34, 211, 238, 0.28); --bd-hover: #22D3EE; }

.kpi-lbl {
    font-size: 0.72rem;
    font-weight: 600;
    color: #A1A1AA;
    margin-bottom: 6px;
}
.kpi-num {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: clamp(1.00rem, 1.28vw, 1.32rem);
    font-weight: 800;
    color: #F9FAFB;
    letter-spacing: -0.025em;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    line-height: 1.18;
}
.kpi-sub {
    margin-top: 5px;
    font-family: 'DM Mono', monospace;
    font-size: 0.66rem;
    color: #A1A1AA;
}
.kpi-sub.pos { color: #2DD4BF; font-weight: 500; }
.kpi-sub.neg { color: #FB7185; font-weight: 500; }

/* Native Streamlit metrics (used in Bonus tab) */
div[data-testid="stMetric"] {
    background: #181A20 !important;
    border: 1px solid #2F3340 !important;
    border-radius: 14px !important;
    padding: 13px 16px !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.24);
    transition: transform 0.18s ease, border-color 0.18s ease;
}
div[data-testid="stMetric"]:hover { transform: translateY(-3px); border-color: #8B5CF6 !important; }
div[data-testid="stMetricLabel"] p {
    font-size: 0.73rem !important; font-weight: 600 !important; color: #A1A1AA !important;
}
div[data-testid="stMetricValue"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.38rem !important; font-weight: 800 !important; color: #F9FAFB !important;
}

/* Rounded pill tabs matching dark theme */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: #181A20;
    padding: 6px;
    border-radius: 13px;
    border: 1px solid #2B2F3C;
    margin-bottom: 16px;
    flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px !important;
    padding: 8px 15px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    color: #A1A1AA !important;
    background: transparent !important;
    border: none !important;
    transition: background 0.15s ease, color 0.15s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    background: #232632 !important;
    color: #F3F4F6 !important;
}
.stTabs [aria-selected="true"] {
    background: #7C3AED !important;
    color: #FFFFFF !important;
    box-shadow: 0 3px 12px rgba(124, 58, 237, 0.35);
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* 3-column takeaway summary cards on Overview tab */
.story-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 13px;
    margin-bottom: 16px;
}
@media (max-width: 900px) { .story-grid { grid-template-columns: 1fr; } }

.story-card {
    border-radius: 15px;
    padding: 15px 17px;
    border: 1px solid var(--sbd, #2F3340);
    background: var(--sbg, #181A20);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.22);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.story-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 22px rgba(0, 0, 0, 0.34);
}
.s-head {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
    color: var(--stxt, #C4B5FD);
}
.s-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: #F9FAFB;
    margin-bottom: 4px;
}
.s-body {
    font-size: 0.82rem;
    color: #D4D4D8;
    line-height: 1.46;
}

/* Framed dark containers around Plotly charts and DataFrames */
div[data-testid="stPlotlyChart"] {
    background: #181A20;
    border: 1px solid #2B2F3C;
    border-radius: 15px;
    padding: 6px 6px 2px 6px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24);
    transition: transform 0.18s ease, border-color 0.18s ease;
}
div[data-testid="stPlotlyChart"]:hover {
    transform: translateY(-2px);
    border-color: #6366F1;
}
div[data-testid="stDataFrame"] {
    border: 1px solid #2B2F3C;
    border-radius: 12px;
    overflow: hidden;
    background: #181A20;
}

/* Quick-prompt buttons in Ask the Data chat */
div[data-testid="stButton"] button {
    border-radius: 999px !important;
    border: 1px solid rgba(167, 139, 250, 0.35) !important;
    background: #1E212B !important;
    color: #E4E4E7 !important;
    font-weight: 600 !important;
    font-size: 0.79rem !important;
    transition: all 0.16s ease !important;
}
div[data-testid="stButton"] button:hover {
    background: rgba(124, 58, 237, 0.24) !important;
    border-color: #A78BFA !important;
    color: #FFFFFF !important;
    transform: translateY(-2px);
}

h2, h3 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700 !important;
    color: #F9FAFB !important;
    letter-spacing: -0.02em;
}
</style>
""",
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------
# Cached Data Loaders
# ------------------------------------------------------------------
# Streamlit re-executes the entire script on EVERY user interaction (e.g., clicking a filter).
# `@st.cache_data` memoizes expensive disk reads (Parquet/CSV/JSON) in RAM so subsequent
# filter updates run in milliseconds instead of re-reading 316,981 rows from disk.
@st.cache_data(show_spinner="Loading dataset...")
def load_orders() -> pd.DataFrame:
    # Parquet is a columnar binary format: ~5x smaller and ~10x faster to load than CSV,
    # and preserves exact numeric/boolean/timestamp dtypes.
    df = pd.read_parquet(PROC / "fact_delivered_orders.parquet")
    # Ensure date column is a proper pandas datetime64 for sorting, grouping, and Plotly axes.
    df["order_date_ist"] = pd.to_datetime(df["order_date_ist"])
    return df


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    # Load pre-computed summary tables produced by src/pipeline.py & src/analyze.py.
    return pd.read_csv(TABLES / name)


@st.cache_data
def load_json(name: str) -> dict:
    # Load small metadata JSON dictionaries (e.g., data quality audit counts & novelty trend slope).
    return json.loads((TABLES / name).read_text(encoding="utf-8"))


# Load all datasets once (instant on reruns thanks to @st.cache_data).
df_all = load_orders()
summary_meta = load_json("analytics_summary.json")
m1_meta = load_json("m1_audit.json")

# ------------------------------------------------------------------
# Sidebar Interactive Filters (Requirement M5)
# ------------------------------------------------------------------
# Using `with st.sidebar:` mounts all global slicers inside the collapsible left rail.
with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("Midnight-to-4 AM delivery analytics")
    st.divider()

    # Extract unique sorted city names dynamically from the dataset (never hard-coded).
    cities = sorted(df_all["city"].unique().tolist())
    sel_cities = st.multiselect("City", cities, default=cities)

    # Radio button enforces mutually exclusive selection: All, Night only, or Day only.
    day_parts = ["All", "Night (00–04 IST)", "Day (04–24 IST)"]
    sel_dp = st.radio("Time window", day_parts, index=0)

    # Hour bands categorize IST timestamps into operational shifts (00–04 Night, 06–12, etc.).
    hour_bands = sorted(df_all["hour_band"].unique().tolist())
    sel_bands = st.multiselect("Hour band", hour_bands, default=hour_bands)

    # Default week range is (9, 16) = post-launch period (since Night Owl launched on Sep 28, Week 9).
    wk_range = st.slider("Week range (W9 = launch)", min_value=1, max_value=16, value=(9, 16))

    # Filter between A/B experiment arms: control (₹25 night fee) vs free_delivery (₹0 night fee).
    exp_opts = ["control", "free_delivery"]
    sel_exp = st.multiselect("Experiment group", exp_opts, default=exp_opts)

    # Toggle between the official cost_sheet.json formula and a conservative sensitivity check
    # that ALSO deducts the 22% gross margin lost on refunded GMV.
    margin_mode = st.radio(
        "Margin calculation",
        ["Official cost_sheet.json", "Sensitivity (net of refund 22% GM)"],
        index=0,
        help="Official formula: 22% × (GMV − discount) + fee − rider − packaging − allocated ₹2,300/store-night.",
    )
    # Map radio selection to the exact column name in `fact_delivered_orders.parquet`.
    cm_col = "contribution_margin" if margin_mode.startswith("Official") else "cm_net_of_refund_margin"

    st.divider()
    st.caption(
        f"Clean orders: **{len(df_all):,}**  \n"
        f"Raw rows: **{m1_meta['raw_rows']:,}**  \n"
        f"3 Aug – 22 Nov 2026 (IST)"
    )

# ------------------------------------------------------------------
# Vectorized Boolean Mask Filtering
# ------------------------------------------------------------------
# Combining boolean Series with `&` (bitwise AND) runs in vectorized C/NumPy code —
# dramatically faster than iterating row-by-row in Python.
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

# `.copy()` prevents pandas SettingWithCopyWarning on downstream transformations.
fdf = df_all.loc[mask].copy()

# ------------------------------------------------------------------
# Hero Card (Executive Summary)
# ------------------------------------------------------------------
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

# Guard clause: if the user unchecks all cities/groups, show a friendly message and stop cleanly.
if len(fdf) == 0:
    st.warning("No orders match the current sidebar filters. Please widen your selection.")
    st.stop()

# ------------------------------------------------------------------
# Dynamic KPI Calculations (recomputed on every filter change)
# ------------------------------------------------------------------
n_orders = len(fdf)                                     # Count of filtered delivered orders
net_gmv = float(fdf["net_gmv"].sum())                   # Gross GMV minus linked refund amounts
aov = float(fdf["gmv"].mean())                          # Average gross order value
cm_per_ord = float(fdf[cm_col].mean())                  # Mean contribution margin per order
total_cm = float(fdf[cm_col].sum())                     # Total contribution margin across filtered view
on_time_pct = float(fdf["is_on_time"].mean() * 100)     # Mean of boolean column = fraction True (SLA hit rate)
# Guard against division by zero if gross GMV sums to 0.
refund_pct = float(fdf["refund_amount"].sum() / fdf["gmv"].sum() * 100) if fdf["gmv"].sum() > 0 else 0.0
# Repeat rate = share of unique customers in the filtered view who placed >= 2 orders.
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) > 0 else 0.0

# Conditional color coding: mint if profitable (>= 0), rose-red if loss-making (< 0).
cm_tile_cls = "c-mint" if cm_per_ord >= 0 else "c-rose"
cm_sub_cls = "pos" if cm_per_ord >= 0 else "neg"
ot_sub_cls = "pos" if on_time_pct >= 75 else ""

# Render the 7 KPI tiles inside a responsive CSS grid.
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

# Declare 7 tabbed views; Streamlit unpacks each tab context manager cleanly.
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
    # Three-column executive takeaway strip summarizing the CFO vs Growth verdict.
    st.markdown(
        """
<div class="story-grid">
    <div class="story-card" style="--sbg:rgba(139,92,246,0.10); --sbd:rgba(167,139,250,0.30); --stxt:#C4B5FD;">
        <div class="s-head">01 · Store Density</div>
        <div class="s-title">Two cities carry 84% of the loss</div>
        <div class="s-body">Hyderabad (−₹52.14/ord) and Gurugram (−₹50.65/ord) average ~23 orders per store-night vs ~37 breakeven at ₹25 fee. Bengaluru's SBEN01 already turns +₹0.25/ord.</div>
    </div>
    <div class="story-card" style="--sbg:rgba(244,63,94,0.10); --sbd:rgba(251,113,133,0.30); --stxt:#FDA4AF;">
        <div class="s-head">02 · Novelty Decay</div>
        <div class="s-title">Free delivery's bump faded to zero</div>
        <div class="s-body">Lift slid from +36.6% in Week 9 down to +7.5% in Week 15 (not sig.) and −0.03% in Week 16 (p = 0.994), costing ₹12.48/user in variable margin.</div>
    </div>
    <div class="story-card" style="--sbg:rgba(20,184,166,0.10); --sbd:rgba(45,212,191,0.30); --stxt:#5EEAD4;">
        <div class="s-head">03 · Habit Check</div>
        <div class="s-title">No daytime spillover yet</div>
        <div class="s-body">Night users aren't ordering more by day — experiment ITT is +0.033 ord/user (p = 0.275) and within-user DiD is −0.053 (p = 0.089).</div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    # First chart row: split page into 2 equal columns (50% / 50%).
    c1, c2 = st.columns(2)
    # Named aggregation (`as_index=False`) produces flat columns directly ready for Plotly Express.
    wk_df = (
        fdf.groupby(["week_num", "day_part"], as_index=False)
        .agg(orders=("order_id", "count"), net_gmv=("net_gmv", "sum"), cm_per_ord=(cm_col, "mean"), total_cm=(cm_col, "sum"))
    )
    with c1:
        # Stacked bar chart shows total weekly volume AND night share visually at a glance.
        fig = px.bar(
            wk_df, x="week_num", y="orders", color="day_part", barmode="stack",
            color_discrete_map={"Day": LILAC_SOFT, "Night": VIOLET},
            labels={"week_num": "Week (W9 = Launch)", "orders": "Delivered orders", "day_part": ""},
            title="Delivered orders by week",
        )
        # width="stretch" makes the Plotly SVG fluidly fill its column container.
        st.plotly_chart(style_fig(fig, 360), width="stretch")

    with c2:
        # Line chart with markers highlights profitability stability vs the ₹0 breakeven line.
        fig2 = px.line(
            wk_df, x="week_num", y="cm_per_ord", color="day_part", markers=True,
            color_discrete_map={"Day": TEAL, "Night": CORAL},
            labels={"week_num": "Week", "cm_per_ord": "CM / order (₹)", "day_part": ""},
            title="Contribution margin per order by week",
        )
        fig2.update_traces(line=dict(width=3), marker=dict(size=8))
        fig2.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        st.plotly_chart(style_fig(fig2, 360), width="stretch")

    # Second chart row: city-level comparisons.
    c3, c4 = st.columns(2)
    city_df = (
        fdf.groupby(["city", "day_part"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            cm_per_ord=(cm_col, "mean"),
            total_cm=(cm_col, "sum"),
            on_time_pct=("is_on_time", lambda s: s.mean() * 100),  # Convert boolean mean to percentage
        )
    )
    with c3:
        # Grouped bars (`barmode="group"`) make side-by-side city Day vs Night magnitudes comparable.
        fig3 = px.bar(
            city_df, x="city", y="net_gmv", color="day_part", barmode="group",
            color_discrete_map={"Day": BLUE, "Night": VIOLET},
            labels={"net_gmv": "Net GMV (₹)", "city": "", "day_part": ""},
            title="Net GMV by city & day part",
        )
        st.plotly_chart(style_fig(fig3, 352), width="stretch")

    with c4:
        fig4 = px.bar(
            city_df, x="city", y="cm_per_ord", color="day_part", barmode="group",
            color_discrete_map={"Day": TEAL, "Night": CORAL},
            labels={"cm_per_ord": "CM / order (₹)", "city": "", "day_part": ""},
            title="CM per order by city",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color=MUTED, line_width=1)
        st.plotly_chart(style_fig(fig4, 352), width="stretch")

    # Pandas Styler formats numeric cells for display without mutating underlying float values.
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
    # Step-by-step margin bridge: GMV -> discount -> delivery fee -> net revenue -> costs -> CM.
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
    # Hourly curve reveals whether only 2-3 AM loses money or the entire 00-04 window behaves similarly.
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
        fig_hr.update_xaxes(dtick=1)  # Show every integer hour tick (00..23)
        st.plotly_chart(style_fig(fig_hr, 360), width="stretch")

    with c2:
        # Total CM by operational hour band shows business-level P&L contribution.
        band_df = (
            fdf.groupby("hour_band", as_index=False)
            .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), total_cm=(cm_col, "sum"))
            .sort_values("hour_band")
        )
        fig_b = px.bar(
            band_df, x="hour_band", y="total_cm",
            color=band_df["total_cm"] >= 0,  # Color-code positive vs negative bands automatically
            color_discrete_map={True: VIOLET, False: CORAL},
            labels={"hour_band": "", "total_cm": "Total CM (₹)"},
            title="Total contribution margin by hour band",
        )
        fig_b.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_b, 360), width="stretch")

    # Breakeven = Fixed night store cost (₹2,300) / Variable CM per order.
    # Loaded from pre-computed CSV so it reflects exact full post-launch store-night economics.
    st.subheader("City breakeven density (post-launch night operations)")
    be_df = load_csv("m2_city_breakeven.csv")
    st.dataframe(be_df, width="stretch")

    # Interactive drill-down: city selector -> store-level table -> single-store daily chart.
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
        .sort_values("cm_per_ord", ascending=True)  # Worst-performing stores appear at top
    )
    # `.clip(lower=1)` protects against division by zero if a store had 0 active dates.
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
    # Diverging continuous color scale maps negative CM (coral), breakeven (amber), positive CM (teal).
    fig_s = px.bar(
        sdf, x="order_date_ist", y="orders", color="cm_per_ord",
        color_continuous_scale=[[0.0, CORAL], [0.5, AMBER], [1.0, TEAL]],
        labels={"order_date_ist": "Date", "orders": "Orders", "cm_per_ord": "CM/ord (₹)"},
        title=f"Daily volume & margin — store {sel_store}",
    )
    st.plotly_chart(style_fig(fig_s, 330), width="stretch")

# ------------------------------------------------------------------
# TAB 3: EXPERIMENT READOUT (M4)
# ------------------------------------------------------------------
with tab3:
    st.subheader("Free delivery (₹0) vs control (₹25) readout")
    srm_df = load_csv("m4_srm_check.csv")             # Chi-square Sample Ratio Mismatch check (50/50 split)
    bal_df = load_csv("m4_covariate_balance.csv")     # Pre-launch W1-W8 covariate balance (SMD & p-values)
    eff_df = load_csv("m4_experiment_effects.csv")    # ITT, CUPED, DiD & order-level treatment effects
    nov_df = load_csv("m4_novelty_by_week.csv")       # Week-by-week treatment lift (novelty decay test)
    hte_df = load_csv("m4_hte_by_city.csv")           # Heterogeneous Treatment Effects by city

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Sample ratio mismatch (SRM) check**")
        st.dataframe(srm_df, width="stretch")
    with c2:
        st.markdown("**Pre-launch covariate balance (W1–W8)**")
        st.dataframe(bal_df, width="stretch")

    # Format p-values in scientific notation where appropriate (`:.4g`) and handle nullable lift %.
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
        # Shaded 95% confidence band technique in Plotly:
        # draw upper bound invisibly, then draw lower bound with `fill="tonexty"` to fill the strip between them.
        nt = summary_meta["novelty_trend"]
        fig_nov = go.Figure()
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_ci_high_pct"],
            mode="lines", line=dict(width=0), showlegend=False,
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_ci_low_pct"],
            mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor="rgba(167,139,250,0.18)", name="95% CI",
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
        st.plotly_chart(style_fig(fig_nov, 368), width="stretch")

    with c4:
        # Compare city-level order lift % (bar height) vs variable margin loss per user (bar color).
        fig_hte = px.bar(
            hte_df, x="city", y="night_ord_lift_pct", color="night_cm_var_diff_inr",
            color_continuous_scale=[[0.0, CORAL], [1.0, AMBER]],
            labels={"night_ord_lift_pct": "Night order lift (%)", "night_cm_var_diff_inr": "Δ CM var / user (₹)", "city": ""},
            title="Lift % vs variable margin change by city",
        )
        st.plotly_chart(style_fig(fig_hte, 368), width="stretch")

    st.caption("Compliance: 100% of control night orders (13,589) paid ₹25; 100% of free_delivery night orders (15,754) paid ₹0; 100% of day orders paid ₹15.")

# ------------------------------------------------------------------
# TAB 4: THE 12 BUSINESS QUESTIONS (M3)
# ------------------------------------------------------------------
with tab4:
    st.subheader("The 12 business questions & DuckDB SQL")
    # Parse sql/02_twelve_questions.sql directly so displayed SQL stays single-source-of-truth
    # and never drifts out of sync with the repo queries.
    q_sql_text = (ROOT / "sql" / "02_twelve_questions.sql").read_text(encoding="utf-8")
    stmts = [
        s.strip()
        for s in q_sql_text.split(";")
        if any(line.strip() and not line.strip().startswith("--") for line in s.splitlines())
    ]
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
    # Keep only the first 3 expanders open by default to avoid overwhelming vertical scroll.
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
        # Zoomed y-axis [290k, 355k] makes ~1k–10k row drops visually distinguishable.
        wf = load_csv("m1_cleaning_waterfall.csv")
        fig_wf = px.bar(wf, x="stage", y="rows", text="rows", title="Cleaning waterfall (340,249 → 316,981)")
        fig_wf.update_traces(
            texttemplate="%{text:,}", textposition="outside",
            marker=dict(color=[LILAC_SOFT, BLUE, AMBER, CORAL, TEAL]),
        )
        fig_wf.update_yaxes(range=[290000, 355000])
        st.plotly_chart(style_fig(fig_wf, 360), width="stretch")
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
    # Compare observational baseline (selection check), within-user DiD, and randomized ITT DiD.
    b1, b2, b3 = st.columns(3)
    b1.metric("Pre-launch day orders (night vs non)", f"{sp['night_user_pre_day_ord']:.2f} vs {sp['non_night_user_pre_day_ord']:.2f}", "Selection check")
    b2.metric("Obs DiD (night vs non, day orders)", f"{sp['did_diff_test']['diff']:+.3f}", f"p = {sp['did_diff_test']['p_value']:.3g}")
    b3.metric("Exp DiD (free deliv vs control)", f"{sp['exp_day_did']['diff']:+.3f}", f"p = {sp['exp_day_did']['p_value']:.3g}")
    st.dataframe(tiers, width="stretch")

    # 4-week OLS forecast (trend + day-of-week dummies) with 95% prediction intervals.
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
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_low_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(167,139,250,0.18)", name="95% PI"))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["forecast"], mode="lines", name="Forecast (W17–W20)", line=dict(color=TEAL, width=2.5, dash="dash")))
    fig_fc.update_layout(title=f"Daily night orders forecast — {fc_city}")
    st.plotly_chart(style_fig(fig_fc, 365), width="stretch")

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

    # Quick-prompt buttons laid out in a 3-column grid using modulo (`idx % 3`).
    chip_cols = st.columns(3)
    clicked_q = None
    for idx, sq in enumerate(SUGGESTED_QUESTIONS[:6]):
        if chip_cols[idx % 3].button(sq, key=f"sq_{idx}", width="stretch"):
            clicked_q = sq

    # `st.session_state` persists chat messages across Streamlit script reruns for each browser session.
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    user_q = st.chat_input("e.g., Which store loses the most money at night in Gurugram?")
    # Python short-circuit `or`: prefer a clicked prompt button, otherwise take typed chat input.
    active_q = clicked_q or user_q
    if active_q:
        ans_md, sql_exec, res_df = answer_question(active_q)
        st.session_state.chat_history.append((active_q, ans_md, sql_exec, res_df))

    # Iterate in reverse so the most recent Q&A appears directly at the top.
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
