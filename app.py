"""
Zippto Night Owl — Interactive Executive Dashboard (Streamlit + Plotly + DuckDB).

Covers M5 (orders, GMV, AOV, margin/order, repeat rate, on-time %, filtered by
city, hour band, week, experiment group, with store & date drill-down), M1-M4 views,
Bonus Spillover & 4W Forecast, and Bonus 'Ask the Data' chat.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ask_data import SUGGESTED_QUESTIONS, answer_question

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"

st.set_page_config(
    page_title="Zippto Night Owl — Analytics Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle executive styling
st.markdown("""
<style>
    .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
    }
    div[data-testid="stMetricLabel"] p { font-size: 0.80rem !important; color: #475569 !important; font-weight: 600; }
    div[data-testid="stMetricValue"] { font-size: 1.45rem !important; color: #0F172A !important; }
    .decision-banner {
        background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        padding: 14px 20px;
        border-radius: 10px;
        border-left: 5px solid #0D9488;
        margin-bottom: 1rem;
    }
    .decision-banner h4 { margin: 0 0 4px 0; color: #5EEAD4; font-size: 1.0rem; }
    .decision-banner p { margin: 0; font-size: 0.88rem; color: #E2E8F0; }
</style>
""", unsafe_allow_html=True)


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
    st.caption("Midnight–4 AM Delivery Profitability & Experiment Readout")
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
    st.caption(f"Cleaned rows: **{len(df_all):,}** delivered orders  \nRaw rows: **{m1_meta['raw_rows']:,}**  \nData: 3 Aug – 22 Nov 2026 (IST)")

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

# Header & CFO decision banner
st.title("Zippto Night Owl: Midnight Delivery Analytics")
st.markdown(
    """<div class="decision-banner">
    <h4>RECOMMENDATION TO CFO: CONDITIONAL KEEP — REPRICE &amp; FOCUS ON DENSE CITIES</h4>
    <p>Night delivery is <b>variable-margin negative in aggregate</b> (and heavily dragged by Gurugram &amp; Hyderabad below breakeven store density),
    <b>NOT</b> because nights inherently cannot work: <b>Bengaluru &amp; Mumbai</b> generate strong density, while the <b>free-delivery waiver (+14.8% orders)</b> destroys margin per user with <b>no proven daytime habit lift</b>.
    Action: End free delivery (raise night fee), pause or consolidate low-density night stores in Gurugram/Hyderabad, and protect high-density hubs in Bengaluru/Mumbai.</p>
    </div>""",
    unsafe_allow_html=True,
)

if len(fdf) == 0:
    st.warning("No orders match the current sidebar filters. Please widen your selection.")
    st.stop()

# KPI Row (dynamic to all sidebar filters)
n_orders = len(fdf)
net_gmv = float(fdf["net_gmv"].sum())
aov = float(fdf["gmv"].mean())
cm_per_ord = float(fdf[cm_col].mean())
total_cm = float(fdf[cm_col].sum())
on_time_pct = float(fdf["is_on_time"].mean() * 100)
refund_pct = float(fdf["refund_amount"].sum() / fdf["gmv"].sum() * 100) if fdf["gmv"].sum() > 0 else 0.0
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) > 0 else 0.0

k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
k1.metric("Delivered Orders", f"{n_orders:,}")
k2.metric("Net GMV", f"₹{net_gmv/1e6:,.2f}M")
k3.metric("AOV (GMV)", f"₹{aov:,.1f}")
k4.metric("CM / Order", f"₹{cm_per_ord:+.2f}", delta=f"₹{total_cm/1e5:+.2f}L total", delta_color="normal" if cm_per_ord >= 0 else "inverse")
k5.metric("Repeat Rate", f"{repeat_rate:.1f}%")
k6.metric("On-Time %", f"{on_time_pct:.1f}%")
k7.metric("Refund Rate", f"{refund_pct:.2f}%")

# Tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📊 Overview",
    "💰 Unit Economics & Drill-Down",
    "🧪 Experiment (M4)",
    "📋 12 Questions (M3)",
    "🧹 Data Quality (M1)",
    "🚀 Bonus: Spillover & Forecast",
    "💬 Ask the Data",
])

# ------------------------------------------------------------------
# TAB 1: OVERVIEW
# ------------------------------------------------------------------
with tab1:
    c1, c2 = st.columns(2)
    wk_df = (
        fdf.groupby(["week_num", "day_part"], as_index=False)
        .agg(orders=("order_id", "count"), net_gmv=("net_gmv", "sum"), cm_per_ord=(cm_col, "mean"), total_cm=(cm_col, "sum"))
    )
    with c1:
        fig = px.bar(
            wk_df, x="week_num", y="orders", color="day_part", barmode="stack",
            color_discrete_map={"Day": "#0D9488", "Night": "#4338CA"},
            labels={"week_num": "Week Number (W9 = Launch)", "orders": "Delivered Orders", "day_part": "Day Part"},
            title="Delivered Orders by Week & Day Part",
        )
        fig.update_layout(height=360, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig, width="stretch")

    with c2:
        fig2 = px.line(
            wk_df, x="week_num", y="cm_per_ord", color="day_part", markers=True,
            color_discrete_map={"Day": "#0D9488", "Night": "#DC2626"},
            labels={"week_num": "Week Number", "cm_per_ord": "CM / Order (₹)", "day_part": "Day Part"},
            title="Contribution Margin per Order by Week",
        )
        fig2.add_hline(y=0, line_dash="dash", line_color="#0F172A")
        fig2.update_layout(height=360, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig2, width="stretch")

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
            color_discrete_map={"Day": "#0D9488", "Night": "#4338CA"},
            labels={"net_gmv": "Net GMV (₹)", "city": "City"},
            title="Net GMV by City & Day Part",
        )
        fig3.update_layout(height=340, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig3, width="stretch")

    with c4:
        fig4 = px.bar(
            city_df, x="city", y="cm_per_ord", color="day_part", barmode="group",
            color_discrete_map={"Day": "#0D9488", "Night": "#DC2626"},
            labels={"cm_per_ord": "CM / Order (₹)", "city": "City"},
            title="Contribution Margin per Order by City",
        )
        fig4.add_hline(y=0, line_dash="dash", line_color="#0F172A")
        fig4.update_layout(height=340, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig4, width="stretch")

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
            color_discrete_map={"Day": "#0D9488", "Night": "#DC2626"},
            labels={"hour_ist": "Hour of Day (IST)", "avg_cm": "CM / Order (₹)"},
            title="24-Hour Contribution Margin Curve (IST)",
        )
        fig_hr.add_hline(y=0, line_dash="dash", line_color="#0F172A")
        fig_hr.update_xaxes(dtick=1)
        fig_hr.update_layout(height=360)
        st.plotly_chart(fig_hr, width="stretch")

    with c2:
        band_df = (
            fdf.groupby("hour_band", as_index=False)
            .agg(orders=("order_id", "count"), avg_cm=(cm_col, "mean"), total_cm=(cm_col, "sum"))
            .sort_values("hour_band")
        )
        fig_b = px.bar(
            band_df, x="hour_band", y="total_cm",
            color=band_df["total_cm"] >= 0,
            color_discrete_map={True: "#0D9488", False: "#DC2626"},
            labels={"hour_band": "Hour Band", "total_cm": "Total CM (₹)"},
            title="Total Contribution Margin by Hour Band",
        )
        fig_b.update_layout(showlegend=False, height=360)
        st.plotly_chart(fig_b, width="stretch")

    # Breakeven Density Table (Full Post-Launch Reference)
    st.subheader("City Breakeven Density (Post-Launch Night Operations)")
    be_df = load_csv("m2_city_breakeven.csv")
    st.dataframe(be_df, width="stretch")

    # Interactive Drill-Down: Store & Date
    st.subheader("Interactive Drill-Down: Store-Level & Night-by-Night")
    dcol1, dcol2 = st.columns([1, 2])
    with dcol1:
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
    fig_s = px.bar(sdf, x="order_date_ist", y="orders", color="cm_per_ord",
                   color_continuous_scale="RdYlGn", title=f"Daily Orders & CM/Order — Store {sel_store}")
    fig_s.update_layout(height=300)
    st.plotly_chart(fig_s, width="stretch")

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
            fillcolor="rgba(67,56,202,0.18)", name="95% CI",
        ))
        fig_nov.add_trace(go.Scatter(
            x=nov_df["week_num"], y=nov_df["rel_lift_pct"],
            mode="lines+markers+text", text=[f"{v:+.1f}%" for v in nov_df["rel_lift_pct"]],
            textposition="top center", line=dict(color="#4338CA", width=2.5), name="Lift %",
        ))
        fig_nov.add_hline(y=0, line_dash="dash", line_color="#0F172A")
        fig_nov.update_layout(
            title=f"Novelty Check: Weekly Lift % (slope = {nt['slope_per_week_pct_pts']:+.2f} pp/wk, p = {nt['p_value_slope']:.3f})",
            xaxis_title="Week Number", yaxis_title="Lift in Night Orders / User (%)", height=360,
        )
        st.plotly_chart(fig_nov, width="stretch")

    with c4:
        fig_hte = px.bar(
            hte_df, x="city", y="night_ord_lift_pct", color="night_cm_var_diff_inr",
            color_continuous_scale="RdYlGn",
            labels={"night_ord_lift_pct": "Night Order Lift (%)", "night_cm_var_diff_inr": "Δ CM var / User (₹)"},
            title="Heterogeneous Effects by City (Lift % vs Margin Δ)",
        )
        fig_hte.update_layout(height=360)
        st.plotly_chart(fig_hte, width="stretch")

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
        fig_wf.update_traces(texttemplate="%{text:,}", textposition="outside", marker_color="#4338CA")
        fig_wf.update_yaxes(range=[290000, 355000])
        fig_wf.update_layout(height=360)
        st.plotly_chart(fig_wf, width="stretch")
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
    b1.metric("Pre-launch Day Orders (Night Users vs Non)", f"{sp['night_user_pre_day_ord']:.2f} vs {sp['non_night_user_pre_day_ord']:.2f}", "Selection check")
    b2.metric("Obs DiD (Night vs Non, Day Orders)", f"{sp['did_diff_test']['diff']:+.3f}", f"p = {sp['did_diff_test']['p_value']:.3g}")
    b3.metric("Causal Exp DiD (Free Deliv vs Ctrl, Day)", f"{sp['exp_day_did']['diff']:+.3f}", f"p = {sp['exp_day_did']['p_value']:.3g}")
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
    fig_fc.add_trace(go.Scatter(x=hist_f["ds"], y=hist_f["forecast"], mode="lines", name="Actual (W9–W16)", line=dict(color="#0F172A")))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_high_95"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["pi_low_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(67,56,202,0.18)", name="95% Prediction Interval"))
    fig_fc.add_trace(go.Scatter(x=fut_f["ds"], y=fut_f["forecast"], mode="lines", name="Forecast (W17–W20)", line=dict(color="#4338CA", dash="dash")))
    fig_fc.update_layout(title=f"Daily Night Orders Forecast — {fc_city}", height=360)
    st.plotly_chart(fig_fc, width="stretch")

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
    st.subheader("💬 Ask the Data (Live DuckDB Chat — No API Key Required)")
    st.caption("Ask a natural-language question below, click a suggested prompt, or enter a read-only `SELECT` / `WITH` SQL query directly.")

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
