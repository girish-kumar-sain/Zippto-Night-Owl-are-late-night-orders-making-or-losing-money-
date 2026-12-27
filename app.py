"""
Zippto Night Owl — Interactive Executive Dashboard (Streamlit + Plotly + DuckDB).

Gen-Z Midnight Owl aesthetic: obsidian aura mesh background, glassmorphic floating
KPI bento tiles, electric neon accents, dark-blended Plotly charts, full M1–M5 views,
Bonus Spillover & 4W Forecast, and Bonus 'Ask the Data' chat.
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
    page_title="Zippto Night Owl 🦉 — Midnight Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Gen-Z Neon Palette & Plotly Helper
# ------------------------------------------------------------------
NEON_CYAN = "#22D3EE"
NEON_VIOLET = "#A855F7"
NEON_LIME = "#CCFF00"
NEON_PINK = "#FF4D8D"
NEON_AMBER = "#FBBF24"
NEON_TEXT = "#E4E4E7"
NEON_MUTED = "#94A3B8"
NEON_GRID = "rgba(148, 163, 184, 0.12)"


def style_fig(fig: go.Figure, height: int = 355) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(16, 18, 40, 0.55)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font=dict(family="Space Grotesk, Inter, sans-serif", color=NEON_TEXT, size=12),
        title_font=dict(size=15, color="#FFFFFF", family="Space Grotesk, Inter, sans-serif"),
        margin=dict(l=18, r=18, t=52, b=22),
        legend=dict(
            bgcolor="rgba(7, 8, 22, 0.45)",
            bordercolor="rgba(168, 85, 247, 0.25)",
            borderwidth=1,
            font=dict(size=11),
        ),
        xaxis=dict(gridcolor=NEON_GRID, zerolinecolor="rgba(255,255,255,0.16)"),
        yaxis=dict(gridcolor=NEON_GRID, zerolinecolor="rgba(255,255,255,0.16)"),
        hoverlabel=dict(bgcolor="#0F1029", bordercolor=NEON_VIOLET, font_color="#FFFFFF"),
    )
    return fig


# ------------------------------------------------------------------
# Gen-Z Aesthetic CSS: Aurora Mesh, Glassmorphism & Floating Tiles
# ------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg: #070816;
    --glass: rgba(18, 20, 44, 0.58);
    --glass-strong: rgba(22, 24, 54, 0.78);
    --border: rgba(168, 85, 247, 0.28);
    --cyan: #22D3EE;
    --violet: #A855F7;
    --lime: #CCFF00;
    --pink: #FF4D8D;
    --txt: #F4F4F5;
    --muted: #A1A1AA;
}

/* Global canvas with animated aurora mesh blobs */
.stApp {
    background:
        radial-gradient(620px circle at 10% 8%, rgba(168, 85, 247, 0.24), transparent 58%),
        radial-gradient(560px circle at 88% 12%, rgba(34, 211, 238, 0.19), transparent 56%),
        radial-gradient(680px circle at 78% 84%, rgba(255, 77, 141, 0.16), transparent 60%),
        radial-gradient(500px circle at 18% 86%, rgba(204, 255, 0, 0.08), transparent 58%),
        linear-gradient(160deg, #070816 0%, #0B0D24 52%, #070816 100%) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    color: var(--txt);
}

/* Hide default top Streamlit chrome softly */
header[data-testid="stHeader"] { background: rgba(7, 8, 22, 0.45) !important; backdrop-filter: blur(10px); }

.block-container { padding-top: 1.2rem; padding-bottom: 2.5rem; max-width: 1420px; }

/* Sidebar frosted glass */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(13, 15, 36, 0.90) 0%, rgba(7, 8, 22, 0.94) 100%) !important;
    border-right: 1px solid rgba(168, 85, 247, 0.22);
    backdrop-filter: blur(20px);
}
section[data-testid="stSidebar"] h2 {
    font-family: 'Space Grotesk', sans-serif;
    background: linear-gradient(90deg, #CCFF00, #22D3EE, #A855F7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 700;
    letter-spacing: -0.02em;
}
/* Pill multiselect tags */
span[data-baseweb="tag"] {
    background: linear-gradient(135deg, rgba(168, 85, 247, 0.35), rgba(34, 211, 238, 0.25)) !important;
    border: 1px solid rgba(168, 85, 247, 0.55) !important;
    border-radius: 999px !important;
    color: #FFFFFF !important;
}

/* Floating keyframes */
@keyframes floatY {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-7px); }
}
@keyframes floatHero {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-4px); }
}
@keyframes pulseDot {
    0%, 100% { box-shadow: 0 0 0 0 rgba(204, 255, 0, 0.75); }
    50% { box-shadow: 0 0 0 8px rgba(204, 255, 0, 0); }
}

/* Hero Banner (floating glass card) */
.hero-wrap {
    position: relative;
    padding: 20px 26px 18px 26px;
    border-radius: 22px;
    background: linear-gradient(135deg, rgba(24, 20, 58, 0.72) 0%, rgba(12, 24, 48, 0.68) 55%, rgba(44, 15, 42, 0.58) 100%);
    border: 1px solid rgba(168, 85, 247, 0.36);
    backdrop-filter: blur(22px);
    -webkit-backdrop-filter: blur(22px);
    box-shadow: 0 20px 55px rgba(0, 0, 0, 0.52), 0 0 38px rgba(168, 85, 247, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    margin-bottom: 1.15rem;
    animation: floatHero 7s ease-in-out infinite;
    overflow: hidden;
}
.hero-pill-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; }
.live-pill {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 4px 12px; border-radius: 999px;
    background: rgba(204, 255, 0, 0.12);
    border: 1px solid rgba(204, 255, 0, 0.55);
    color: #CCFF00; font-family: 'JetBrains Mono', monospace;
    font-size: 0.70rem; font-weight: 700; letter-spacing: 0.06em;
}
.live-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background: #CCFF00; animation: pulseDot 2s infinite;
}
.vibe-pill {
    padding: 4px 11px; border-radius: 999px;
    background: rgba(34, 211, 238, 0.12);
    border: 1px solid rgba(34, 211, 238, 0.42);
    color: #67E8F9; font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem; font-weight: 600;
}
.hero-title {
    margin: 2px 0 4px 0;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2.15rem;
    font-weight: 700;
    line-height: 1.12;
    letter-spacing: -0.03em;
    background: linear-gradient(92deg, #FFFFFF 0%, #67E8F9 42%, #C084FC 76%, #FF6FA5 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-sub {
    margin: 0; font-size: 0.90rem; color: #CBD5E1; line-height: 1.48; max-width: 1080px;
}
.hero-sub b { color: #FFFFFF; }
.verdict-chip {
    display: inline-block; margin-top: 10px;
    padding: 6px 14px; border-radius: 12px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.48);
    color: #6EE7B7; font-size: 0.80rem; font-weight: 600;
}

/* Floating Bento KPI Tiles Grid */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 13px;
    margin: 8px 0 18px 0;
}
@media (max-width: 1200px) {
    .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}
@media (max-width: 720px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

.float-tile {
    position: relative;
    padding: 14px 14px 13px 14px;
    border-radius: 18px;
    background: linear-gradient(155deg, rgba(26, 29, 62, 0.72), rgba(11, 13, 30, 0.62));
    border: 1px solid rgba(255, 255, 255, 0.11);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    box-shadow: 0 14px 34px rgba(0, 0, 0, 0.46), inset 0 1px 0 rgba(255, 255, 255, 0.10);
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.25s ease, box-shadow 0.28s ease;
    animation: floatY 5.6s ease-in-out infinite;
    overflow: hidden;
}
.float-tile::before {
    content: "";
    position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: var(--accent, linear-gradient(90deg, #A855F7, #22D3EE));
}
.float-tile:hover {
    animation-play-state: paused;
    transform: translateY(-11px) scale(1.03);
    border-color: var(--glow, rgba(168, 85, 247, 0.75));
    box-shadow: 0 22px 46px rgba(0, 0, 0, 0.62), 0 0 26px var(--glow, rgba(168, 85, 247, 0.32));
}
.t-d1 { animation-delay: 0.0s; --accent: linear-gradient(90deg, #22D3EE, #A855F7); --glow: rgba(34, 211, 238, 0.40); }
.t-d2 { animation-delay: 0.45s; --accent: linear-gradient(90deg, #A855F7, #FF4D8D); --glow: rgba(168, 85, 247, 0.42); }
.t-d3 { animation-delay: 0.90s; --accent: linear-gradient(90deg, #CCFF00, #22D3EE); --glow: rgba(204, 255, 0, 0.35); }
.t-d4 { animation-delay: 1.35s; --accent: linear-gradient(90deg, #FF4D8D, #FBBF24); --glow: rgba(255, 77, 141, 0.42); }
.t-d4.good { --accent: linear-gradient(90deg, #CCFF00, #10B981); --glow: rgba(16, 185, 129, 0.42); }
.t-d5 { animation-delay: 1.80s; --accent: linear-gradient(90deg, #C084FC, #22D3EE); --glow: rgba(192, 132, 252, 0.42); }
.t-d6 { animation-delay: 2.25s; --accent: linear-gradient(90deg, #34D399, #22D3EE); --glow: rgba(52, 211, 153, 0.40); }
.t-d7 { animation-delay: 2.70s; --accent: linear-gradient(90deg, #FBBF24, #FF4D8D); --glow: rgba(251, 191, 36, 0.38); }

.tile-kicker {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem; font-weight: 700; letter-spacing: 0.08em;
    color: #94A3B8; text-transform: uppercase; margin-bottom: 6px;
}
.tile-val {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.42rem; font-weight: 700; color: #FFFFFF;
    line-height: 1.15; letter-spacing: -0.02em;
}
.tile-sub {
    margin-top: 6px; font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem; color: #CBD5E1;
}
.tile-sub.pos { color: #CCFF00; }
.tile-sub.neg { color: #FF6FA5; }

/* Also float native stMetric tiles inside secondary tabs */
div[data-testid="stMetric"] {
    background: linear-gradient(155deg, rgba(24, 27, 58, 0.72), rgba(11, 13, 30, 0.65)) !important;
    border: 1px solid rgba(168, 85, 247, 0.28) !important;
    border-radius: 16px !important;
    padding: 14px 16px !important;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.42);
    backdrop-filter: blur(14px);
    animation: floatY 6.5s ease-in-out infinite;
    transition: transform 0.22s ease, border-color 0.22s ease;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-6px);
    border-color: rgba(34, 211, 238, 0.75) !important;
}
div[data-testid="stMetricLabel"] p {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.70rem !important; text-transform: uppercase; letter-spacing: 0.05em;
    color: #94A3B8 !important; font-weight: 700;
}
div[data-testid="stMetricValue"] {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.48rem !important; font-weight: 700 !important; color: #FFFFFF !important;
}

/* Pill-styled Floating Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(14, 16, 36, 0.58);
    padding: 6px;
    border-radius: 16px;
    border: 1px solid rgba(255, 255, 255, 0.09);
    backdrop-filter: blur(14px);
    margin-bottom: 14px;
    flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 12px !important;
    padding: 8px 15px !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    color: #CBD5E1 !important;
    border: 1px solid transparent !important;
    background: transparent !important;
    transition: all 0.2s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    color: #FFFFFF !important;
    background: rgba(168, 85, 247, 0.16) !important;
}
.stTabs [aria-selected="true"] {
    color: #070816 !important;
    background: linear-gradient(135deg, #CCFF00 0%, #22D3EE 100%) !important;
    box-shadow: 0 6px 20px rgba(34, 211, 238, 0.36) !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* Floating glass cards around Plotly charts & Dataframes */
div[data-testid="stPlotlyChart"] {
    border-radius: 18px;
    border: 1px solid rgba(168, 85, 247, 0.22);
    background: rgba(13, 15, 34, 0.42);
    padding: 4px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.40);
    transition: transform 0.25s ease, border-color 0.25s ease;
}
div[data-testid="stPlotlyChart"]:hover {
    transform: translateY(-4px);
    border-color: rgba(34, 211, 238, 0.55);
}
div[data-testid="stDataFrame"] {
    border-radius: 14px;
    border: 1px solid rgba(148, 163, 184, 0.20);
    overflow: hidden;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
}

/* Quick-prompt neon buttons in Ask the Data */
div[data-testid="stButton"] button {
    border-radius: 999px !important;
    border: 1px solid rgba(34, 211, 238, 0.38) !important;
    background: rgba(18, 22, 48, 0.72) !important;
    color: #E2E8F0 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.79rem !important;
    transition: all 0.22s ease !important;
}
div[data-testid="stButton"] button:hover {
    border-color: #CCFF00 !important;
    color: #CCFF00 !important;
    transform: translateY(-3px);
    box-shadow: 0 8px 20px rgba(204, 255, 0, 0.20);
}

/* Subheaders */
h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: -0.02em;
    color: #F8FAFC !important;
}

/* Respect reduced-motion preference */
@media (prefers-reduced-motion: reduce) {
    .hero-wrap, .float-tile, div[data-testid="stMetric"], .live-dot {
        animation: none !important;
    }
}

/* Story bento cards for mini highlights */
.bento-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin: 4px 0 16px 0;
}
@media (max-width: 900px) { .bento-row { grid-template-columns: 1fr; } }
.bento-card {
    padding: 16px 18px;
    border-radius: 18px;
    background: linear-gradient(145deg, rgba(20, 23, 50, 0.70), rgba(10, 12, 26, 0.62));
    border: 1px solid rgba(255, 255, 255, 0.10);
    backdrop-filter: blur(16px);
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.42);
    animation: floatY 6.8s ease-in-out infinite;
    transition: transform 0.25s ease, border-color 0.25s ease;
}
.bento-card:nth-child(2) { animation-delay: 0.7s; }
.bento-card:nth-child(3) { animation-delay: 1.4s; }
.bento-card:hover { transform: translateY(-8px); border-color: rgba(168, 85, 247, 0.65); }
.bento-tag {
    font-family: 'JetBrains Mono', monospace; font-size: 0.64rem;
    font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    margin-bottom: 5px;
}
.bento-title { font-size: 1.02rem; font-weight: 700; color: #FFFFFF; margin-bottom: 4px; }
.bento-desc { font-size: 0.80rem; color: #CBD5E1; line-height: 1.42; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading cleaned Zippto dataset...")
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
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("midnight delivery · 00:00–04:00 IST · no cap data")
    st.divider()

    cities = sorted(df_all["city"].unique().tolist())
    sel_cities = st.multiselect("City", cities, default=cities)

    day_parts = ["All", "Night (00–04 IST)", "Day (04–24 IST)"]
    sel_dp = st.radio("Time Window", day_parts, index=0)

    hour_bands = sorted(df_all["hour_band"].unique().tolist())
    sel_bands = st.multiselect("Hour Band", hour_bands, default=hour_bands)

    wk_range = st.slider("Week Range (W9 = Launch Week)", min_value=1, max_value=16, value=(9, 16))

    exp_opts = ["control", "free_delivery"]
    sel_exp = st.multiselect("Experiment Group", exp_opts, default=exp_opts)

    margin_mode = st.radio(
        "Contribution Margin Basis",
        ["Official cost_sheet.json", "Sensitivity (net of refund 22% GM)"],
        index=0,
        help="Official formula: 22% × (GMV − discount) + fee − rider − packaging − allocated ₹2,300/store-night.",
    )
    cm_col = "contribution_margin" if margin_mode.startswith("Official") else "cm_net_of_refund_margin"

    st.divider()
    st.caption(
        f"✨ Clean orders: **{len(df_all):,}**  \n"
        f"Raw CSV rows: **{m1_meta['raw_rows']:,}**  \n"
        f"Window: 3 Aug – 22 Nov 2026 (IST)"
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

# Floating Hero Banner
st.markdown(
    """
<div class="hero-wrap">
    <div class="hero-pill-row">
        <span class="live-pill"><span class="live-dot"></span>NIGHT MODE LIVE · 00–04 IST</span>
        <span class="vibe-pill">4 CITIES · 16 WEEKS · 316,981 CLEAN ORDERS</span>
        <span class="vibe-pill">42K USER A/B TEST</span>
    </div>
    <div class="hero-title">Zippto Night Owl: Midnight Economics</div>
    <p class="hero-sub">
        The CFO says late nights burn cash. Growth says they build a habit. We cleaned the receipts, ran the math, and settled it:
        <b>variable margin is +₹48.71/order</b> (+₹61.99 @ ₹25 fee), but low density in <b>Gurugram &amp; Hyderabad</b> drives <b>83.8%</b> of night losses.
        Free delivery's +36.6% hype? <b>Completely evaporated to −0.03% by Week 16.</b>
    </p>
    <span class="verdict-chip">⚡ VERDICT: CONDITIONAL KEEP — End ₹0 fee waiver · Consolidate GGN/HYD 4→2 hubs · Protect BLR &amp; MUM</span>
</div>
""",
    unsafe_allow_html=True,
)

if len(fdf) == 0:
    st.warning("No orders match the current sidebar filters. Please widen your selection.")
    st.stop()

# Compute Dynamic KPI Metrics
n_orders = len(fdf)
net_gmv = float(fdf["net_gmv"].sum())
aov = float(fdf["gmv"].mean())
cm_per_ord = float(fdf[cm_col].mean())
total_cm = float(fdf[cm_col].sum())
on_time_pct = float(fdf["is_on_time"].mean() * 100)
refund_pct = float(fdf["refund_amount"].sum() / fdf["gmv"].sum() * 100) if fdf["gmv"].sum() > 0 else 0.0
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) > 0 else 0.0

cm_good_cls = "good" if cm_per_ord >= 0 else ""
cm_sub_cls = "pos" if cm_per_ord >= 0 else "neg"
ot_cls = "pos" if on_time_pct >= 75 else ""

# Custom Floating Bento KPI Tiles (staggered bobbing + glow hover)
st.markdown(
    f"""
<div class="kpi-grid">
    <div class="float-tile t-d1">
        <div class="tile-kicker">📦 Orders</div>
        <div class="tile-val">{n_orders:,}</div>
        <div class="tile-sub">W{wk_range[0]}–W{wk_range[1]} filtered</div>
    </div>
    <div class="float-tile t-d2">
        <div class="tile-kicker">💸 Net GMV</div>
        <div class="tile-val">₹{net_gmv/1e6:,.2f}M</div>
        <div class="tile-sub">after refunds</div>
    </div>
    <div class="float-tile t-d3">
        <div class="tile-kicker">🛒 AOV (GMV)</div>
        <div class="tile-val">₹{aov:,.1f}</div>
        <div class="tile-sub">per delivered order</div>
    </div>
    <div class="float-tile t-d4 {cm_good_cls}">
        <div class="tile-kicker">⚡ CM / Order</div>
        <div class="tile-val">₹{cm_per_ord:+.2f}</div>
        <div class="tile-sub {cm_sub_cls}">₹{total_cm/1e5:+.2f}L total</div>
    </div>
    <div class="float-tile t-d5">
        <div class="tile-kicker">🔁 Repeat Rate</div>
        <div class="tile-val">{repeat_rate:.1f}%</div>
        <div class="tile-sub">≥2 orders in view</div>
    </div>
    <div class="float-tile t-d6">
        <div class="tile-kicker">🚀 On-Time %</div>
        <div class="tile-val">{on_time_pct:.1f}%</div>
        <div class="tile-sub {ot_cls}">vs promised SLA</div>
    </div>
    <div class="float-tile t-d7">
        <div class="tile-kicker">↩️ Refund Rate</div>
        <div class="tile-val">{refund_pct:.2f}%</div>
        <div class="tile-sub">refunded / gross</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# Tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "✨ Overview",
    "💸 Unit Economics",
    "🧪 Experiment",
    "📋 12 Questions",
    "🧹 Data Quality",
    "🔮 Spillover & Forecast",
    "💬 Ask the Data",
])

# ------------------------------------------------------------------
# TAB 1: OVERVIEW
# ------------------------------------------------------------------
with tab1:
    st.markdown(
        """
<div class="bento-row">
    <div class="bento-card">
        <div class="bento-tag" style="color:#CCFF00;">01 · DENSITY GAP</div>
        <div class="bento-title">Not every city is losing equally</div>
        <div class="bento-desc">Hyderabad (−₹52.14/ord) &amp; Gurugram (−₹50.65/ord) drive <b>83.8%</b> of night losses. Bengaluru’s <b>SBEN01</b> is already profitable (+₹0.25/ord).</div>
    </div>
    <div class="bento-card">
        <div class="bento-tag" style="color:#FF4D8D;">02 · HYPE FADED</div>
        <div class="bento-title">Free delivery was a sugar rush</div>
        <div class="bento-desc">Lift crashed from <b>+36.6% in W9</b> to <b>−0.03% in W16</b> (p = 0.994), while draining <b>₹12.48/user</b> in variable margin.</div>
    </div>
    <div class="bento-card">
        <div class="bento-tag" style="color:#22D3EE;">03 · HABIT CHECK</div>
        <div class="bento-title">No daytime spillover detected</div>
        <div class="bento-desc">Night owls didn’t buy more by day (exp ITT <b>+0.033 ord</b>, p = 0.275; obs DiD <b>−0.053</b>, p = 0.089). Repricing protects margin.</div>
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
            color_discrete_map={"Day": NEON_CYAN, "Night": NEON_VIOLET},
            labels={"week_num": "Week Number (W9 = Launch)", "orders": "Delivered Orders", "day_part": "Day Part"},
            title="Delivered Orders by Week & Day Part",
        )
        st.plotly_chart(style_fig(fig, 360), width="stretch")

    with c2:
        fig2 = px.line(
            wk_df, x="week_num", y="cm_per_ord", color="day_part", markers=True,
            color_discrete_map={"Day": NEON_LIME, "Night": NEON_PINK},
            labels={"week_num": "Week Number", "cm_per_ord": "CM / Order (₹)", "day_part": "Day Part"},
            title="Contribution Margin per Order by Week",
        )
        fig2.update_traces(line=dict(width=3), marker=dict(size=8))
        fig2.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.5)")
        st.plotly_chart(style_fig(fig2, 360), width="stretch")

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
            color_discrete_map={"Day": NEON_CYAN, "Night": NEON_VIOLET},
            labels={"net_gmv": "Net GMV (₹)", "city": "City"},
            title="Net GMV by City & Day Part",
        )
        st.plotly_chart(style_fig(fig3, 340), width="stretch")

    with c4:
        fig4 = px.bar(
            city_df, x="city", y="cm_per_ord", color="day_part", barmode="group",
            color_discrete_map={"Day": NEON_LIME, "Night": NEON_PINK},
            labels={"cm_per_ord": "CM / Order (₹)", "city": "City"},
            title="Contribution Margin per Order by City",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.5)")
        st.plotly_chart(style_fig(fig4, 340), width="stretch")

    st.subheader("Filtered Segment Summary")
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
    st.subheader("Margin Build-Up (GMV → Net Revenue → Contribution Margin)")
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
            color_discrete_map={"Day": NEON_CYAN, "Night": NEON_PINK},
            labels={"hour_ist": "Hour of Day (IST)", "avg_cm": "CM / Order (₹)"},
            title="24-Hour Contribution Margin Curve (IST)",
        )
        fig_hr.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.5)")
        fig_hr.update_xaxes(dtick=1)
        st.plotly_chart(style_fig(fig_hr, 360), width="stretch")

    with c2:
        band_df = (
            fdf.groupby("hour_band", as_index=False)
            .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), total_cm=(cm_col, "sum"))
            .sort_values("hour_band")
        )
        fig_b = px.bar(
            band_df, x="hour_band", y="total_cm",
            color=band_df["total_cm"] >= 0,
            color_discrete_map={True: NEON_LIME, False: NEON_PINK},
            labels={"hour_band": "Hour Band", "total_cm": "Total CM (₹)"},
            title="Total Contribution Margin by Hour Band",
        )
        fig_b.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_b, 360), width="stretch")

    st.subheader("City Breakeven Density (Post-Launch Night Operations)")
    be_df = load_csv("m2_city_breakeven.csv")
    st.dataframe(be_df, width="stretch")

    st.subheader("Interactive Drill-Down: Store-Level & Night-by-Night")
    drill_city = st.selectbox("Drill into City", ["All"] + cities, key="drill_city")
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

    sel_store = st.selectbox("Select a Store for Daily Drill-Down", store_df["store_id"].tolist())
    sdf = ddf[ddf["store_id"] == sel_store].groupby("order_date_ist", as_index=False).agg(
        orders=("order_id", "count"),
        net_gmv=("net_gmv", "sum"),
        cm_per_ord=(cm_col, "mean"),
    )
    fig_s = px.bar(
        sdf, x="order_date_ist", y="orders", color="cm_per_ord",
        color_continuous_scale=[[0.0, NEON_PINK], [0.5, NEON_VIOLET], [1.0, NEON_LIME]],
        title=f"Daily Orders & CM/Order — Store {sel_store}",
    )
    st.plotly_chart(style_fig(fig_s, 320), width="stretch")

# ------------------------------------------------------------------
# TAB 3: EXPERIMENT READOUT (M4)
# ------------------------------------------------------------------
with tab3:
    st.subheader("Free Delivery (₹0) vs Control (₹25) — Randomization & Causal Readout")
    srm_df = load_csv("m4_srm_check.csv")
    bal_df = load_csv("m4_covariate_balance.csv")
    eff_df = load_csv("m4_experiment_effects.csv")
    nov_df = load_csv("m4_novelty_by_week.csv")
    hte_df = load_csv("m4_hte_by_city.csv")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**1. Sample Ratio Mismatch (SRM) Check**")
        st.dataframe(srm_df, width="stretch")
    with c2:
        st.markdown("**2. Pre-Launch Covariate Balance (W1–W8)**")
        st.dataframe(bal_df, width="stretch")

    st.markdown("**3. Primary & Secondary Treatment Effects (95% Confidence Intervals)**")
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
            fillcolor="rgba(168,85,247,0.22)", name="95% CI",
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_lift_pct"],
            mode="lines+markers+text", text=[f"{v:+.1f}%" for v in nov_df["rel_lift_pct"]],
            textposition="top center", textfont=dict(color="#FFFFFF", size=11),
            line=dict(color=NEON_LIME, width=3), marker=dict(size=9, color=NEON_PINK), name="Lift %",
        ))
        fig_nov.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.5)")
        fig_nov.update_layout(
            title=f"Novelty Decay: Weekly Lift % (slope = {nt['slope_per_week_pct_pts']:+.2f} pp/wk, p = {nt['p_value_slope']:.3f})",
            xaxis_title="Week Number", yaxis_title="Lift in Night Orders / User (%)",
        )
        st.plotly_chart(style_fig(fig_nov, 365), width="stretch")

    with c4:
        fig_hte = px.bar(
            hte_df, x="city", y="night_ord_lift_pct", color="night_cm_var_diff_inr",
            color_continuous_scale=[[0.0, NEON_PINK], [0.5, NEON_VIOLET], [1.0, NEON_CYAN]],
            labels={"night_ord_lift_pct": "Night Order Lift (%)", "night_cm_var_diff_inr": "Δ CM var / User (₹)"},
            title="Heterogeneous Effects by City (Lift % vs Margin Δ)",
        )
        st.plotly_chart(style_fig(fig_hte, 365), width="stretch")

    st.caption("Compliance audit: 100% of control night orders (13,589) paid ₹25; 100% of free_delivery night orders (15,754) paid ₹0; 100% of day orders paid ₹15.")

# ------------------------------------------------------------------
# TAB 4: THE 12 BUSINESS QUESTIONS (M3)
# ------------------------------------------------------------------
with tab4:
    st.subheader("M3 — The 12 Business Questions & Executed DuckDB SQL")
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
    st.subheader("M1 — Data Quality Issues, Row Counts & Fixes")
    st.dataframe(load_csv("m1_data_quality_summary.csv"), width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        wf = load_csv("m1_cleaning_waterfall.csv")
        fig_wf = px.bar(wf, x="stage", y="rows", text="rows", title="Cleaning Waterfall (340,249 → 316,981)")
        fig_wf.update_traces(
            texttemplate="%{text:,}", textposition="outside",
            marker=dict(color=[NEON_VIOLET, NEON_CYAN, NEON_AMBER, NEON_PINK, NEON_LIME]),
        )
        fig_wf.update_yaxes(range=[290000, 355000])
        st.plotly_chart(style_fig(fig_wf, 360), width="stretch")
    with c2:
        cv = load_csv("m1_city_variants.csv")
        st.markdown("**City Spelling Normalization (13 Raw Variants → 4 Canonical Cities)**")
        st.dataframe(cv, width="stretch")

    st.warning(
        f"**Two Hidden Traps Caught:**  \n"
        f"1. **Cross-source duplicates:** Exact row dedup removes only **{m1_meta['exact_dups']:,}** rows, missing **{m1_meta['diff_dups_caught']:,}** duplicate `order_id`s whose copies differed by raw city spelling or UTC/IST timestamp format.  \n"
        f"2. **Refund +6h timestamp trap:** Every refund row is stamped exactly 6 hours after its parent order, flipping **{m1_meta['refund_night_day_flips']:,}** refunds between day and night (and **{m1_meta['refund_launch_boundary_flips']}** across launch date) if you don't join on `order_id`."
    )

# ------------------------------------------------------------------
# TAB 6: BONUS — SPILLOVER & FORECAST
# ------------------------------------------------------------------
with tab6:
    st.subheader("Bonus A — Do Night Users Order More During the Day Too?")
    tiers = load_csv("bonus_spillover_tiers.csv")
    sp = summary_meta["spillover_summary"]
    b1, b2, b3 = st.columns(3)
    b1.metric("Pre-launch Day Orders (Night vs Non)", f"{sp['night_user_pre_day_ord']:.2f} vs {sp['non_night_user_pre_day_ord']:.2f}", "Selection check")
    b2.metric("Obs DiD (Night vs Non, Day Orders)", f"{sp['did_diff_test']['diff']:+.3f}", f"p = {sp['did_diff_test']['p_value']:.3g}")
    b3.metric("Causal Exp DiD (Free Deliv vs Ctrl)", f"{sp['exp_day_did']['diff']:+.3f}", f"p = {sp['exp_day_did']['p_value']:.3g}")
    st.dataframe(tiers, width="stretch")

    st.subheader("Bonus B — 4-Week Night Demand Forecast (Weeks 17–20)")
    fc_df = load_csv("bonus_forecast_daily.csv")
    fc_df["ds"] = pd.to_datetime(fc_df["ds"])
    fc_city = st.selectbox("Select City for Forecast", ["All Cities", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])
    if fc_city == "All Cities":
        fplot = fc_df.groupby(["ds", "is_forecast"], as_index=False)[["forecast", "pi_low_95", "pi_high_95"]].sum()
    else:
        fplot = fc_df[fc_df["city"] == fc_city].copy()
    hist_f = fplot[~fplot["is_forecast"]].sort_values("ds")
    fut_f = fplot[fplot["is_forecast"]].sort_values("ds")
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist_f["ds"], y=hist_f["forecast"], mode="lines", name="Actual (W9–W16)", line=dict(color=NEON_CYAN, width=2.5)))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_high_95"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_low_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(168,85,247,0.22)", name="95% Prediction Interval"))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["forecast"], mode="lines", name="Forecast (W17–W20)", line=dict(color=NEON_LIME, width=2.6, dash="dash")))
    fig_fc.update_layout(title=f"Daily Night Orders Forecast — {fc_city}")
    st.plotly_chart(style_fig(fig_fc, 365), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Backtest Accuracy (Train W9–W14 → Test W15–W16)**")
        st.dataframe(load_csv("bonus_forecast_backtest.csv"), width="stretch")
    with c2:
        st.markdown("**Weekly Projected Volume (W17–W20)**")
        st.dataframe(load_csv("bonus_forecast_weekly.csv"), width="stretch")

# ------------------------------------------------------------------
# TAB 7: BONUS — ASK THE DATA CHAT
# ------------------------------------------------------------------
with tab7:
    st.subheader("💬 Ask the Data (Live DuckDB Chat · Zero API Key)")
    st.caption("Click a vibe chip below, type a natural-language question, or drop a read-only `SELECT` / `WITH` SQL query.")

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
                with st.expander("View executed DuckDB SQL"):
                    st.code(sql_exec, language="sql")
