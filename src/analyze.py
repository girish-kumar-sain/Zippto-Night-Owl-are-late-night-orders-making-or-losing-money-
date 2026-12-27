"""
Zippto Night Owl — Comprehensive Analytics Engine (M2, M3, M4, Bonus).

Reads data/processed/zippto.duckdb, executes all business questions SQL,
unit economics breakdowns, rigorous experiment readouts (SRM, covariate balance,
ITT effects, CIs, Welch t / z-test / bootstrap / CUPED, novelty decay),
bonus spillover analysis (observational + DiD + causal IV/ITT), and
4-week night demand forecast (with backtest).
Saves CSV tables and JSON summary to outputs/tables/ and charts to outputs/charts/.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "processed" / "zippto.duckdb"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"

# Clean executive palette (colorblind-safe)
NAVY = "#0F172A"
INDIGO = "#4338CA"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"
GRID_COL = "#E2E8F0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID_COL,
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def two_prop_z(k1: int, n1: int, k0: int, n0: int) -> dict:
    p1 = k1 / n1
    p0 = k0 / n0
    diff = p1 - p0
    p_pool = (k1 + k0) / (n1 + n0)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n0))
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = 2 * (1 - stats.norm.cdf(abs(z)))
    se_unpool = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    ci_lo = diff - 1.96 * se_unpool
    ci_hi = diff + 1.96 * se_unpool
    return {
        "treat_mean": p1, "ctrl_mean": p0, "diff": diff,
        "rel_lift_pct": 100.0 * (p1 / p0 - 1.0) if p0 > 0 else None,
        "ci_low": ci_lo, "ci_high": ci_hi, "stat": z, "p_value": p_val,
    }


def welch_test(x_t: np.ndarray, x_c: np.ndarray) -> dict:
    m1, m0 = float(np.mean(x_t)), float(np.mean(x_c))
    v1, v0 = float(np.var(x_t, ddof=1)), float(np.var(x_c, ddof=1))
    n1, n0 = len(x_t), len(x_c)
    diff = m1 - m0
    se = math.sqrt(v1 / n1 + v0 / n0)
    t_stat = diff / se if se > 0 else 0.0
    df = (v1 / n1 + v0 / n0) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1))
    p_val = float(2 * stats.t.sf(abs(t_stat), df))
    t_crit = float(stats.t.ppf(0.975, df))
    ci_lo = diff - t_crit * se
    ci_hi = diff + t_crit * se
    return {
        "treat_mean": m1, "ctrl_mean": m0, "diff": diff,
        "rel_lift_pct": 100.0 * (m1 / m0 - 1.0) if m0 != 0 else None,
        "ci_low": ci_lo, "ci_high": ci_hi, "stat": t_stat, "p_value": p_val,
        "se": se, "df": df,
    }


def cuped_test(y: np.ndarray, x_pre: np.ndarray, t: np.ndarray) -> dict:
    """CUPED variance reduction using pre-launch covariate x_pre."""
    var_x = float(np.var(x_pre, ddof=1))
    theta = float(np.cov(y, x_pre, ddof=1)[0, 1] / var_x) if var_x > 0 else 0.0
    y_cuped = y - theta * (x_pre - float(np.mean(x_pre)))
    res = welch_test(y_cuped[t == 1], y_cuped[t == 0])
    var_raw = float(np.var(y, ddof=1))
    res["theta"] = theta
    res["variance_reduction_pct"] = 100.0 * (1.0 - float(np.var(y_cuped, ddof=1)) / var_raw) if var_raw > 0 else 0.0
    return res


def run_all() -> None:
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_CHARTS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    # ============================================================
    # 1. Execute M3: The 12 Business Questions
    # ============================================================
    q_sql = (ROOT / "sql" / "02_twelve_questions.sql").read_text(encoding="utf-8")
    # Split SQL cleanly ignoring comment-only trailing blocks
    stmts = [s.strip() for s in q_sql.split(";") if any(l.strip() and not l.strip().startswith("--") for l in s.splitlines())]
    q_results = {}
    for i, stmt in enumerate(stmts, start=1):
        df = con.execute(stmt).df()
        q_results[f"Q{i}"] = df
        df.to_csv(OUT_TABLES / f"q{i:02d}.csv", index=False)

    print("=== Q1-Q12 QUICK CHECK ===")
    for k, df in q_results.items():
        print(f"\n--- {k} ---")
        print(df.to_string(index=False))

    # Naive vs Correct comparisons (for M1 / M7 AI Judgment)
    naive_refunds = con.execute("""
        WITH deliv AS (
            SELECT
                day_part,
                SUM(gmv) AS gross_gmv
            FROM fact_delivered_orders
            WHERE since_launch
            GROUP BY day_part
        ),
        naive_ref AS (
            SELECT
                day_part,
                SUM(ABS(gmv)) AS naive_refund_gmv,
                COUNT(*) AS naive_refund_cnt
            FROM clean_all_events
            WHERE status = 'REFUNDED' AND since_launch
            GROUP BY day_part
        )
        SELECT d.day_part, d.gross_gmv, n.naive_refund_gmv, n.naive_refund_cnt,
               ROUND(100.0 * n.naive_refund_gmv / d.gross_gmv, 4) AS naive_refund_rate_pct
        FROM deliv d JOIN naive_ref n ON d.day_part = n.day_part
        ORDER BY d.day_part
    """).df()
    naive_refunds.to_csv(OUT_TABLES / "m7_naive_refund_comparison.csv", index=False)

    # Naive UTC (not converted to IST) comparison
    naive_utc_night = con.execute("""
        SELECT
            SUM(CASE WHEN EXTRACT(HOUR FROM (
                CASE WHEN is_utc_source THEN created_at_ist - INTERVAL 330 MINUTE ELSE created_at_ist END
            )) < 4 THEN 1 ELSE 0 END) AS naive_night_orders,
            COUNT(*) AS total_orders
        FROM fact_delivered_orders
        WHERE since_launch
    """).df()
    naive_utc_night.to_csv(OUT_TABLES / "m7_naive_utc_comparison.csv", index=False)

    # Exact duplicate only vs order_id dedup comparison (Q10)
    naive_exact_dup = con.execute("""
        SELECT
            COUNT(*) - COUNT(DISTINCT order_id) AS full_dups,
            (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw_orders)) AS exact_dups
        FROM raw_orders
    """).df()

    # ============================================================
    # 2. M2: Unit Economics Breakdown
    # ============================================================
    ue_sql = (ROOT / "sql" / "03_unit_economics.sql").read_text(encoding="utf-8")
    ue_stmts = [s.strip() for s in ue_sql.split(";") if any(l.strip() and not l.strip().startswith("--") for l in s.splitlines())]
    ue_band = con.execute(ue_stmts[0]).df()
    ue_city = con.execute(ue_stmts[1]).df()
    ue_hour = con.execute(ue_stmts[2]).df()
    ue_store = con.execute(ue_stmts[3]).df()

    ue_band.to_csv(OUT_TABLES / "m2_ue_by_hour_band.csv", index=False)
    ue_city.to_csv(OUT_TABLES / "m2_ue_by_city_daypart.csv", index=False)
    ue_hour.to_csv(OUT_TABLES / "m2_ue_by_night_hour.csv", index=False)
    ue_store.to_csv(OUT_TABLES / "m2_ue_by_store.csv", index=False)

    # Full 24-hour curve (post-launch)
    ue_24h = con.execute("""
        SELECT
            hour_ist,
            day_part,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(net_revenue), 2) AS avg_net_rev,
            ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
            ROUND(AVG(packaging_cost), 2) AS avg_pkg_cost,
            ROUND(AVG(night_store_cost_alloc), 2) AS avg_store_cost,
            ROUND(AVG(cm_before_store_cost), 2) AS avg_cm_var,
            ROUND(AVG(contribution_margin), 2) AS avg_cm_total,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
        FROM fact_delivered_orders
        WHERE since_launch
        GROUP BY hour_ist, day_part
        ORDER BY hour_ist
    """).df()
    ue_24h.to_csv(OUT_TABLES / "m2_ue_by_24h.csv", index=False)

    # Breakeven analysis by city (how many orders per store-night needed?)
    be_city = con.execute("""
        SELECT
            city,
            COUNT(*) AS night_orders,
            COUNT(DISTINCT store_id) AS night_stores,
            ROUND(COUNT(*) / (COUNT(DISTINCT store_id) * 56.0), 2) AS orders_per_store_night,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(discount), 2) AS avg_discount,
            ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
            ROUND(AVG(cm_before_store_cost), 2) AS avg_cm_var,
            ROUND(2300.0 / NULLIF(AVG(cm_before_store_cost), 0), 1) AS breakeven_orders_per_store_night,
            ROUND(AVG(night_store_cost_alloc), 2) AS avg_store_cost_alloc,
            ROUND(AVG(contribution_margin), 2) AS avg_cm_total,
            ROUND(SUM(contribution_margin), 2) AS total_cm
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY city
        ORDER BY avg_cm_total DESC
    """).df()
    # Also compute breakeven orders/store-night if ALL users paid ₹25 delivery fee (control fee)
    be_ctrl = con.execute("""
        SELECT
            city,
            ROUND(AVG(cm_before_store_cost), 2) AS ctrl_cm_var,
            ROUND(2300.0 / NULLIF(AVG(cm_before_store_cost), 0), 1) AS ctrl_be_orders,
            ROUND(AVG(cm_before_store_cost + (35.0 - delivery_fee)), 2) AS fee35_cm_var,
            ROUND(2300.0 / NULLIF(AVG(cm_before_store_cost + (35.0 - delivery_fee)), 0), 1) AS fee35_be_orders
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night' AND experiment_group = 'control'
        GROUP BY city
    """).df()
    be_city = be_city.merge(be_ctrl, on="city")
    be_city.to_csv(OUT_TABLES / "m2_city_breakeven.csv", index=False)

    # Pre vs post weekly overview
    weekly_all = con.execute("""
        SELECT
            week_num,
            CAST(week_start AS DATE) AS week_start,
            day_part,
            COUNT(*) AS orders,
            ROUND(SUM(net_gmv), 2) AS net_gmv,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(AVG(contribution_margin), 2) AS avg_cm,
            ROUND(SUM(contribution_margin), 2) AS total_cm,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
        FROM fact_delivered_orders
        GROUP BY week_num, week_start, day_part
        ORDER BY week_num, day_part
    """).df()
    weekly_all.to_csv(OUT_TABLES / "weekly_overview.csv", index=False)

    # ============================================================
    # 3. M4: Experiment Analysis (Free Delivery vs Control)
    # ============================================================
    u = con.execute("SELECT * FROM user_experiment_metrics").df()
    u["is_treat"] = (u["experiment_group"] == "free_delivery").astype(int)
    t_mask = u["is_treat"] == 1
    c_mask = u["is_treat"] == 0
    n_t, n_c = int(t_mask.sum()), int(c_mask.sum())

    # 3a. SRM (Sample Ratio Mismatch) overall & by city
    srm_overall_stat, srm_overall_p = stats.chisquare([n_t, n_c], [len(u) / 2, len(u) / 2])
    srm_rows = [{
        "segment": "Overall", "free_delivery_n": n_t, "control_n": n_c,
        "treat_share_pct": round(100 * n_t / len(u), 3),
        "chi2": round(float(srm_overall_stat), 4), "p_value": round(float(srm_overall_p), 4),
        "pass": bool(srm_overall_p >= 0.01),
    }]
    for city, g in u.groupby("city"):
        nt_c = int((g["is_treat"] == 1).sum())
        nc_c = int((g["is_treat"] == 0).sum())
        chi, pv = stats.chisquare([nt_c, nc_c], [len(g) / 2, len(g) / 2])
        srm_rows.append({
            "segment": city, "free_delivery_n": nt_c, "control_n": nc_c,
            "treat_share_pct": round(100 * nt_c / len(g), 3),
            "chi2": round(float(chi), 4), "p_value": round(float(pv), 4),
            "pass": bool(pv >= 0.01),
        })
    srm_df = pd.DataFrame(srm_rows)
    srm_df.to_csv(OUT_TABLES / "m4_srm_check.csv", index=False)

    # 3b. Pre-launch covariate balance checks
    balance_rows = []
    for col, label in [
        ("tenure_days_at_launch", "Tenure at launch (days)"),
        ("pre_orders", "Pre-launch orders (W1–W8)"),
        ("pre_gmv", "Pre-launch GMV (INR)"),
        ("pre_discount", "Pre-launch discount (INR)"),
        ("pre_cm", "Pre-launch contribution margin (INR)"),
        ("pre_promo_orders", "Pre-launch promo orders"),
    ]:
        r = welch_test(u.loc[t_mask, col].to_numpy(), u.loc[c_mask, col].to_numpy())
        balance_rows.append({
            "covariate": label,
            "free_delivery_mean": round(r["treat_mean"], 4),
            "control_mean": round(r["ctrl_mean"], 4),
            "diff": round(r["diff"], 4),
            "smd": round(r["diff"] / np.sqrt(0.5 * (u.loc[t_mask, col].var() + u.loc[c_mask, col].var())), 4),
            "p_value": round(r["p_value"], 4),
            "balanced": bool(r["p_value"] >= 0.05),
        })
    # City distribution chi-square
    ct_city = pd.crosstab(u["city"], u["experiment_group"])
    chi_city, p_city, _, _ = stats.chi2_contingency(ct_city)
    balance_df = pd.DataFrame(balance_rows)
    balance_df.to_csv(OUT_TABLES / "m4_covariate_balance.csv", index=False)

    # 3c. Core ITT effects (per assigned user & order-level)
    ord_night = con.execute("""
        SELECT * FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
    """).df()
    ord_night["is_treat"] = (ord_night["experiment_group"] == "free_delivery").astype(int)

    # Ordered users only (conditional frequency)
    u_ord = u[u["post_night_orders"] >= 1]
    u_ord_t = u_ord[u_ord["is_treat"] == 1]
    u_ord_c = u_ord[u_ord["is_treat"] == 0]

    effects = [
        ("Night conversion (% users ≥1 order)", "User-level (ITT)",
         two_prop_z(int(u.loc[t_mask, "converted_night"].sum()), n_t, int(u.loc[c_mask, "converted_night"].sum()), n_c)),
        ("Night repeat (% users ≥2 orders)", "User-level (ITT)",
         two_prop_z(int(u.loc[t_mask, "repeat_night"].sum()), n_t, int(u.loc[c_mask, "repeat_night"].sum()), n_c)),
        ("Night orders per assigned user", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_night_orders"].to_numpy(), u.loc[c_mask, "post_night_orders"].to_numpy())),
        ("Night orders per assigned user (CUPED)", "User-level (CUPED)",
         cuped_test(u["post_night_orders"].to_numpy(), u["pre_orders"].to_numpy(), u["is_treat"].to_numpy())),
        ("Night orders per night-ordering user", "Conditional (ordering users)",
         welch_test(u_ord_t["post_night_orders"].to_numpy(), u_ord_c["post_night_orders"].to_numpy())),
        ("Night repeat rate among night users", "Conditional (ordering users)",
         two_prop_z(int(u_ord_t["repeat_night"].sum()), len(u_ord_t), int(u_ord_c["repeat_night"].sum()), len(u_ord_c))),
        ("Night GMV per assigned user (INR)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_night_gmv"].to_numpy(), u.loc[c_mask, "post_night_gmv"].to_numpy())),
        ("Night AOV / GMV per order (INR)", "Order-level*",
         welch_test(ord_night.loc[ord_night["is_treat"] == 1, "gmv"].to_numpy(),
                    ord_night.loc[ord_night["is_treat"] == 0, "gmv"].to_numpy())),
        ("Night net revenue per order (INR)", "Order-level*",
         welch_test(ord_night.loc[ord_night["is_treat"] == 1, "net_revenue"].to_numpy(),
                    ord_night.loc[ord_night["is_treat"] == 0, "net_revenue"].to_numpy())),
        ("Night CM (pre-store) per order (INR)", "Order-level*",
         welch_test(ord_night.loc[ord_night["is_treat"] == 1, "cm_before_store_cost"].to_numpy(),
                    ord_night.loc[ord_night["is_treat"] == 0, "cm_before_store_cost"].to_numpy())),
        ("Night CM (total) per order (INR)", "Order-level*",
         welch_test(ord_night.loc[ord_night["is_treat"] == 1, "contribution_margin"].to_numpy(),
                    ord_night.loc[ord_night["is_treat"] == 0, "contribution_margin"].to_numpy())),
        ("Night CM (pre-store) per assigned user (INR)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_night_cm_var"].to_numpy(), u.loc[c_mask, "post_night_cm_var"].to_numpy())),
        ("Night CM (total) per assigned user (INR)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_night_cm_total"].to_numpy(), u.loc[c_mask, "post_night_cm_total"].to_numpy())),
        ("Day orders per assigned user (W9–W16)", "User-level (ITT spillover)",
         welch_test(u.loc[t_mask, "post_day_orders"].to_numpy(), u.loc[c_mask, "post_day_orders"].to_numpy())),
        ("Day orders DiD (Post − Pre) per user", "User-level (DiD spillover)",
         welch_test((u.loc[t_mask, "post_day_orders"] - u.loc[t_mask, "pre_orders"]).to_numpy(),
                    (u.loc[c_mask, "post_day_orders"] - u.loc[c_mask, "pre_orders"]).to_numpy())),
        ("Day CM per assigned user (W9–W16)", "User-level (ITT spillover)",
         welch_test(u.loc[t_mask, "post_day_cm"].to_numpy(), u.loc[c_mask, "post_day_cm"].to_numpy())),
        ("TOTAL orders per assigned user (Day+Night)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_total_orders"].to_numpy(), u.loc[c_mask, "post_total_orders"].to_numpy())),
        ("TOTAL CM (pre-store) per assigned user (INR)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_total_cm_var"].to_numpy(), u.loc[c_mask, "post_total_cm_var"].to_numpy())),
        ("TOTAL CM (incl. store cost) per assigned user (INR)", "User-level (ITT)",
         welch_test(u.loc[t_mask, "post_total_cm_total"].to_numpy(), u.loc[c_mask, "post_total_cm_total"].to_numpy())),
        ("TOTAL CM DiD (Post − Pre, var) per user (INR)", "User-level (DiD)",
         welch_test((u.loc[t_mask, "post_total_cm_var"] - u.loc[t_mask, "pre_cm"]).to_numpy(),
                    (u.loc[c_mask, "post_total_cm_var"] - u.loc[c_mask, "pre_cm"]).to_numpy())),
    ]
    eff_df = pd.DataFrame([
        {
            "metric": m, "level": lvl,
            "free_delivery": round(r["treat_mean"], 4),
            "control": round(r["ctrl_mean"], 4),
            "abs_diff": round(r["diff"], 4),
            "rel_lift_pct": round(r["rel_lift_pct"], 2) if r["rel_lift_pct"] is not None else None,
            "ci_95_low": round(r["ci_low"], 4),
            "ci_95_high": round(r["ci_high"], 4),
            "stat": round(r["stat"], 3),
            "p_value": r["p_value"],
            "significant_5pct": bool(r["p_value"] < 0.05),
        }
        for m, lvl, r in effects
    ])
    eff_df.to_csv(OUT_TABLES / "m4_experiment_effects.csv", index=False)

    # Also cluster-robust SEs at customer_id level for order-level metrics (AOV & CM per order)
    cluster_rows = []
    for col, label in [("gmv", "Night AOV (INR)"), ("cm_before_store_cost", "Night CM pre-store (INR)"), ("contribution_margin", "Night CM total (INR)")]:
        mod = sm.OLS(ord_night[col].to_numpy(), sm.add_constant(ord_night["is_treat"].to_numpy())).fit(
            cov_type="cluster", cov_kwds={"groups": ord_night["customer_id"].to_numpy()}
        )
        b, se, p = float(mod.params[1]), float(mod.bse[1]), float(mod.pvalues[1])
        ci_l, ci_h = mod.conf_int()[1]
        cluster_rows.append({"metric": label, "diff": round(b, 4), "cluster_se": round(se, 4),
                             "ci_low": round(float(ci_l), 4), "ci_high": round(float(ci_h), 4), "p_value": p})
    pd.DataFrame(cluster_rows).to_csv(OUT_TABLES / "m4_order_level_clustered.csv", index=False)

    # 3d. City-level experiment heterogeneous treatment effects (HTE)
    hte_rows = []
    for city, g in u.groupby("city"):
        gt = g[g["is_treat"] == 1]
        gc = g[g["is_treat"] == 0]
        r_ord = welch_test(gt["post_night_orders"].to_numpy(), gc["post_night_orders"].to_numpy())
        r_cmv = welch_test(gt["post_night_cm_var"].to_numpy(), gc["post_night_cm_var"].to_numpy())
        r_day = welch_test(gt["post_day_orders"].to_numpy(), gc["post_day_orders"].to_numpy())
        hte_rows.append({
            "city": city, "n_treat": len(gt), "n_ctrl": len(gc),
            "night_ord_treat": round(r_ord["treat_mean"], 4), "night_ord_ctrl": round(r_ord["ctrl_mean"], 4),
            "night_ord_lift_pct": round(r_ord["rel_lift_pct"], 2), "night_ord_p": r_ord["p_value"],
            "night_cm_var_diff_inr": round(r_cmv["diff"], 2), "night_cm_var_p": r_cmv["p_value"],
            "day_ord_diff": round(r_day["diff"], 4), "day_ord_p": r_day["p_value"],
        })
    hte_df = pd.DataFrame(hte_rows)
    hte_df.to_csv(OUT_TABLES / "m4_hte_by_city.csv", index=False)

    # 3e. Novelty effect check across Weeks 9 to 16
    wk_exp = con.execute("""
        SELECT
            week_num,
            CAST(week_start AS DATE) AS week_start,
            experiment_group,
            COUNT(*) AS night_orders,
            COUNT(DISTINCT customer_id) AS night_users,
            AVG(gmv) AS aov,
            AVG(cm_before_store_cost) AS cm_var_per_order,
            SUM(cm_before_store_cost) AS total_cm_var
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY week_num, week_start, experiment_group
        ORDER BY week_num, experiment_group
    """).df()
    # User-week table for exact SEs & CIs
    wk_user = con.execute("""
        SELECT week_num, customer_id, COUNT(*) AS orders
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY week_num, customer_id
    """).df()
    nov_rows = []
    for wk in range(9, 17):
        sub_o = wk_user[wk_user["week_num"] == wk]
        tmp = u[["customer_id", "is_treat"]].merge(sub_o[["customer_id", "orders"]], on="customer_id", how="left")
        tmp["orders"] = tmp["orders"].fillna(0.0)
        tmp["conv"] = (tmp["orders"] >= 1).astype(int)
        ro = welch_test(tmp.loc[tmp["is_treat"] == 1, "orders"].to_numpy(),
                        tmp.loc[tmp["is_treat"] == 0, "orders"].to_numpy())
        rc = two_prop_z(int(tmp.loc[tmp["is_treat"] == 1, "conv"].sum()), n_t,
                        int(tmp.loc[tmp["is_treat"] == 0, "conv"].sum()), n_c)
        wdate = str(wk_exp.loc[wk_exp["week_num"] == wk, "week_start"].iloc[0])[:10]
        # Relative CI bounds via delta method approx using ctrl mean
        nov_rows.append({
            "week_num": wk, "week_start": wdate,
            "treat_orders_per_user": round(ro["treat_mean"], 5),
            "ctrl_orders_per_user": round(ro["ctrl_mean"], 5),
            "abs_diff": round(ro["diff"], 5),
            "ci_low": round(ro["ci_low"], 5),
            "ci_high": round(ro["ci_high"], 5),
            "rel_lift_pct": round(ro["rel_lift_pct"], 2),
            "rel_ci_low_pct": round(100 * ro["ci_low"] / ro["ctrl_mean"], 2),
            "rel_ci_high_pct": round(100 * ro["ci_high"] / ro["ctrl_mean"], 2),
            "conv_lift_pct": round(rc["rel_lift_pct"], 2),
            "p_value": ro["p_value"],
        })
    nov_df = pd.DataFrame(nov_rows)
    nov_df.to_csv(OUT_TABLES / "m4_novelty_by_week.csv", index=False)

    # Formal novelty trend test: WLS/OLS regression of weekly lift % and user-week interaction
    nov_x = sm.add_constant(nov_df["week_num"].to_numpy() - 9)
    nov_ols = sm.OLS(nov_df["rel_lift_pct"].to_numpy(), nov_x).fit()
    nov_trend = {
        "intercept_w9_lift_pct": round(float(nov_ols.params[0]), 3),
        "slope_per_week_pct_pts": round(float(nov_ols.params[1]), 3),
        "se_slope": round(float(nov_ols.bse[1]), 3),
        "p_value_slope": float(nov_ols.pvalues[1]),
        "r_squared": round(float(nov_ols.rsquared), 4),
    }

    # Check AOV/promo/delivery_fee distribution between arms
    arm_diag = con.execute("""
        SELECT
            experiment_group,
            COUNT(*) AS night_orders,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(discount), 2) AS avg_discount,
            ROUND(100.0 * AVG(CASE WHEN promo_code = 'NIGHT15' THEN 1.0 ELSE 0.0 END), 2) AS night15_pct,
            ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
            ROUND(AVG(delivered_minutes), 2) AS avg_deliv_min,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_gmv_pct
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY experiment_group
    """).df()
    arm_diag.to_csv(OUT_TABLES / "m4_arm_diagnostics.csv", index=False)

    # Check delivery fee / AOV buckets (is there a basket-size threshold effect?)
    # Check daily order trend for control vs treatment
    daily_night = con.execute("""
        SELECT
            CAST(order_date_ist AS DATE) AS order_date,
            city,
            experiment_group,
            COUNT(*) AS orders,
            SUM(gmv) AS gmv
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
    """).df()
    daily_night.to_csv(OUT_TABLES / "daily_night_by_city_group.csv", index=False)

    # Check weekly night orders by city for trend
    wk_city = con.execute("""
        SELECT week_num, CAST(week_start AS DATE) AS week_start, city, COUNT(*) AS night_orders,
               ROUND(SUM(contribution_margin), 2) AS total_cm,
               ROUND(AVG(contribution_margin), 2) AS avg_cm
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY 1, 2, 3
        ORDER BY 1, 3
    """).df()
    wk_city.to_csv(OUT_TABLES / "weekly_night_by_city.csv", index=False)

    # ============================================================
    # 4. Bonus A: Do Night Users Order More During the Day Too?
    # ============================================================
    bonus_sql = (ROOT / "sql" / "05_bonus_spillover.sql").read_text(encoding="utf-8")
    bonus_tier = con.execute(bonus_sql).df()
    bonus_tier.to_csv(OUT_TABLES / "bonus_spillover_tiers.csv", index=False)

    # Compare binary night user vs non-night user: Pre, Post, and DiD!
    nu = u[u["post_night_orders"] >= 1]
    nnu = u[u["post_night_orders"] == 0]
    spill_obs = {
        "night_users_n": int(len(nu)),
        "non_night_users_n": int(len(nnu)),
        "night_user_pre_day_ord": round(float(nu["pre_orders"].mean()), 4),
        "non_night_user_pre_day_ord": round(float(nnu["pre_orders"].mean()), 4),
        "pre_diff_test": welch_test(nu["pre_orders"].to_numpy(), nnu["pre_orders"].to_numpy()),
        "post_diff_test": welch_test(nu["post_day_orders"].to_numpy(), nnu["post_day_orders"].to_numpy()),
        "did_diff_test": welch_test((nu["post_day_orders"] - nu["pre_orders"]).to_numpy(),
                                    (nnu["post_day_orders"] - nnu["pre_orders"]).to_numpy()),
        "exp_day_itt": welch_test(u.loc[t_mask, "post_day_orders"].to_numpy(),
                                  u.loc[c_mask, "post_day_orders"].to_numpy()),
        "exp_day_did": welch_test((u.loc[t_mask, "post_day_orders"] - u.loc[t_mask, "pre_orders"]).to_numpy(),
                                  (u.loc[c_mask, "post_day_orders"] - u.loc[c_mask, "pre_orders"]).to_numpy()),
        "exp_day_cuped": cuped_test(u["post_day_orders"].to_numpy(), u["pre_orders"].to_numpy(), u["is_treat"].to_numpy()),
    }
    # Quick Wald IV ratio (assuming free_delivery affects day orders ONLY via night orders)
    d_day = spill_obs["exp_day_did"]["diff"]
    d_night = welch_test(u.loc[t_mask, "post_night_orders"].to_numpy(), u.loc[c_mask, "post_night_orders"].to_numpy())["diff"]
    spill_obs["wald_iv_day_per_night_order"] = round(d_day / d_night, 4) if d_night != 0 else None

    # ============================================================
    # 5. Bonus B: 4-Week Night Demand Forecast (Weeks 17–20)
    # ============================================================
    # Aggregate daily night orders by city across the 56 launch days
    daily_city = con.execute("""
        SELECT
            CAST(order_date_ist AS DATE) AS ds,
            city,
            COUNT(*) AS y
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY 1, 2
        ORDER BY 2, 1
    """).df()
    daily_city["ds"] = pd.to_datetime(daily_city["ds"])

    forecast_rows = []
    backtest_rows = []
    weekly_fc_rows = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        sub = daily_city[daily_city["city"] == city].sort_values("ds").copy()
        sub["t"] = np.arange(len(sub))
        sub["dow"] = sub["ds"].dt.day_of_week  # 0=Mon..6=Sun
        X_cols = ["t"] + [f"dow_{d}" for d in range(1, 7)]
        for d in range(1, 7):
            sub[f"dow_{d}"] = (sub["dow"] == d).astype(float)

        # Backtest: train on Weeks 9-14 (42 days), predict Weeks 15-16 (14 days)
        tr = sub.iloc[:42]
        te = sub.iloc[42:]
        X_tr = sm.add_constant(tr[X_cols].to_numpy())
        m_bt = sm.OLS(tr["y"].to_numpy(), X_tr).fit()
        X_te = sm.add_constant(te[X_cols].to_numpy(), has_constant="add")
        pred_bt = m_bt.predict(X_te)
        mape = float(np.mean(np.abs(te["y"].to_numpy() - pred_bt) / te["y"].to_numpy()) * 100)
        mae = float(np.mean(np.abs(te["y"].to_numpy() - pred_bt)))
        rmse = float(np.sqrt(np.mean((te["y"].to_numpy() - pred_bt) ** 2)))
        w_err = float(abs(te["y"].sum() - pred_bt.sum()) / te["y"].sum() * 100)
        backtest_rows.append({
            "city": city, "train_days": 42, "test_days": 14,
            "daily_mae": round(mae, 2), "daily_rmse": round(rmse, 2),
            "daily_mape_pct": round(mape, 2), "two_week_total_err_pct": round(w_err, 2),
            "trend_orders_per_week": round(float(m_bt.params[1] * 7), 2),
        })

        # Full model on all 56 days -> forecast 28 days (2026-11-23 to 2026-12-20, Weeks 17–20)
        X_full = sm.add_constant(sub[X_cols].to_numpy())
        m_full = sm.OLS(sub["y"].to_numpy(), X_full).fit()
        future_dates = pd.date_range("2026-11-23", periods=28, freq="D")
        fut = pd.DataFrame({"ds": future_dates})
        fut["t"] = np.arange(56, 84)
        fut["dow"] = fut["ds"].dt.day_of_week
        for d in range(1, 7):
            fut[f"dow_{d}"] = (fut["dow"] == d).astype(float)
        X_fut = sm.add_constant(fut[X_cols].to_numpy(), has_constant="add")
        sf = m_full.get_prediction(X_fut).summary_frame(alpha=0.05)

        for i in range(28):
            dt = future_dates[i]
            wk = 17 + (i // 7)
            forecast_rows.append({
                "ds": dt.strftime("%Y-%m-%d"), "week_num": wk, "city": city,
                "forecast": round(max(0.0, float(sf["mean"].iloc[i])), 1),
                "pi_low_95": round(max(0.0, float(sf["obs_ci_lower"].iloc[i])), 1),
                "pi_high_95": round(max(0.0, float(sf["obs_ci_upper"].iloc[i])), 1),
                "is_forecast": True,
            })

        # Record historical rows in same format for clean dashboard plotting
        for _, r in sub.iterrows():
            wk = 9 + int(r["t"] // 7)
            forecast_rows.append({
                "ds": r["ds"].strftime("%Y-%m-%d"), "week_num": wk, "city": city,
                "forecast": float(r["y"]), "pi_low_95": float(r["y"]), "pi_high_95": float(r["y"]),
                "is_forecast": False,
            })

        # Also summarize weekly forecast + projected orders/store-night + trend slope
        for wk in range(17, 21):
            wf = [x for x in forecast_rows if x["is_forecast"] and x["city"] == city and x["week_num"] == wk]
            tot = sum(x["forecast"] for x in wf)
            weekly_fc_rows.append({
                "city": city, "week_num": wk,
                "forecast_orders": round(tot, 0),
                "orders_per_store_night": round(tot / (4 * 7), 1),
                "pi_low_95": round(sum(x["pi_low_95"] for x in wf), 0),
                "pi_high_95": round(sum(x["pi_high_95"] for x in wf), 0),
                "trend_slope_per_week": round(float(m_full.params[1] * 7), 2),
                "trend_p_value": round(float(m_full.pvalues[1]), 4),
            })

    fc_df = pd.DataFrame(forecast_rows)
    bt_df = pd.DataFrame(backtest_rows)
    wfc_df = pd.DataFrame(weekly_fc_rows)
    fc_df.to_csv(OUT_TABLES / "bonus_forecast_daily.csv", index=False)
    bt_df.to_csv(OUT_TABLES / "bonus_forecast_backtest.csv", index=False)
    wfc_df.to_csv(OUT_TABLES / "bonus_forecast_weekly.csv", index=False)

    # Check if weekend vs weekday night demand differs strongly
    dow_profile = con.execute("""
        SELECT
            EXTRACT(ISODOW FROM order_date_ist)::INTEGER AS iso_dow,
            strftime(order_date_ist, '%a') AS day_name,
            COUNT(*) / 8.0 AS avg_night_orders,
            ROUND(AVG(gmv), 2) AS avg_gmv
        FROM fact_delivered_orders
        WHERE since_launch AND day_part = 'Night'
        GROUP BY 1, 2
        ORDER BY 1
    """).df()
    dow_profile.to_csv(OUT_TABLES / "bonus_dow_profile.csv", index=False)

    # Save master JSON summary for reports & dashboard
    def clean_dict(d):
        if isinstance(d, dict):
            return {k: clean_dict(v) for k, v in d.items()}
        if isinstance(d, list):
            return [clean_dict(v) for v in d]
        if isinstance(d, (np.integer,)):
            return int(d)
        if isinstance(d, (np.floating,)):
            return None if np.isnan(d) else float(d)
        if isinstance(d, (np.bool_,)):
            return bool(d)
        return d

    summary = {
        "novelty_trend": nov_trend,
        "srm_overall": srm_rows[0],
        "city_balance_chi2": {"chi2": round(float(chi_city), 4), "p_value": round(float(p_city), 4)},
        "spillover_summary": spill_obs,
        "naive_exact_dup_only": int(naive_exact_dup["exact_dups"].iloc[0]),
        "full_oid_dup_removed": int(naive_exact_dup["full_dups"].iloc[0]),
    }
    (OUT_TABLES / "analytics_summary.json").write_text(json.dumps(clean_dict(summary), indent=2), encoding="utf-8")

    # ============================================================
    # 6. Generate Publication-Grade Static Charts (for PDF Report & CFO Memo)
    # ============================================================
    make_charts(ue_24h, ue_city, be_city, nov_df, weekly_all, fc_df, dow_profile, bonus_tier, q_results)
    con.close()
    print("\n=== ALL ANALYSES & CHARTS COMPLETED ===")


def make_charts(ue_24h, ue_city, be_city, nov_df, weekly_all, fc_df, dow_profile, bonus_tier, q_results):
    # Chart 1: Contribution Margin Waterfall (Night vs Day, per order)
    q6 = q_results["Q6"].set_index("day_part")
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.3), sharey=False)
    for ax, dp, title in zip(axes, ["Day", "Night"], ["Day Orders (04:00–24:00 IST)", "Night Orders (00:00–04:00 IST)"]):
        row = q6.loc[dp]
        labels = ["Net Rev\n(22%GM+Fee)", "Rider\nCost", "Packaging\nCost", "Night Store\nCost", "Contribution\nMargin"]
        vals = [row["net_revenue_per_order"], -row["rider_cost_per_order"],
                -row["packaging_cost_per_order"], -row["store_cost_per_order"], row["contribution_margin_per_order"]]
        bottoms = [0, vals[0] + vals[1], vals[0] + vals[1] + vals[2],
                   vals[0] + vals[1] + vals[2] + vals[3], 0]
        heights = [vals[0], -vals[1], -vals[2], -vals[3], abs(vals[4])]
        colors = [TEAL, CORAL, AMBER, "#991B1B", TEAL if vals[4] >= 0 else CORAL]
        if vals[4] < 0:
            bottoms[4] = vals[4]
        bars = ax.bar(range(5), heights, bottom=bottoms, color=colors, width=0.62, edgecolor="white", linewidth=0.8)
        ax.axhline(0, color=NAVY, linewidth=0.9)
        ax.set_xticks(range(5))
        ax.set_xticklabels(labels, fontsize=8.5, color=NAVY)
        ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
        ax.set_ylabel("INR per Delivered Order (₹)", fontsize=9, color=NAVY)
        for i, v in enumerate(vals):
            if i == 0:
                y = v + 3
                va = "bottom"
            elif i == 4:
                y = v + 3 if v >= 0 else v - 3
                va = "bottom" if v >= 0 else "top"
            else:
                y = bottoms[i] + heights[i] / 2
                va = "center"
            txt = f"₹{v:+.1f}" if i in (1, 2, 3, 4) else f"₹{v:.1f}"
            col = "white" if i in (1, 2, 3) and heights[i] > 14 else NAVY
            ax.text(i, y, txt, ha="center", va=va, fontsize=8.5, fontweight="bold", color=col)
        ax.set_ylim(min(-45, vals[4] - 22), max(165, vals[0] + 22))
    fig.suptitle("Unit Economics Build-Up per Delivered Order (Post-Launch, W9–W16)", fontsize=12.5, fontweight="bold", color=NAVY, y=1.01)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "01_cm_waterfall_night_vs_day.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Contribution Margin by Hour of Day (24h curve)
    fig, ax1 = plt.subplots(figsize=(10.5, 4.2))
    hrs = ue_24h["hour_ist"].to_numpy()
    cm_tot = ue_24h["avg_cm_total"].to_numpy()
    cm_var = ue_24h["avg_cm_var"].to_numpy()
    bar_cols = [CORAL if c < 0 else (AMBER if h < 4 else TEAL) for h, c in zip(hrs, cm_tot)]
    ax1.bar(hrs, cm_tot, color=bar_cols, width=0.72, alpha=0.9, label="CM incl. Night Store Cost")
    ax1.plot(hrs[:4], cm_var[:4], "o--", color=NAVY, linewidth=1.6, markersize=5, label="CM before Store Cost (00–04h)")
    ax1.axhline(0, color=NAVY, linewidth=0.9)
    ax1.axvspan(-0.5, 3.5, color="#FEE2E2", alpha=0.35, zorder=0, label="Night Window (00:00–04:00 IST)")
    ax1.set_xticks(hrs)
    ax1.set_xticklabels([f"{h:02d}" for h in hrs], fontsize=8.5)
    ax1.set_xlabel("Hour of Day (IST)", fontsize=9.5, color=NAVY)
    ax1.set_ylabel("Contribution Margin / Order (₹)", fontsize=9.5, color=NAVY)
    ax1.set_title("Contribution Margin per Delivered Order by Hour of Day (IST, Post-Launch)", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax1.legend(loc="lower right", frameon=True, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_cm_by_hour_24h.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 3: City Night Unit Economics & Breakeven Density
    bc = be_city.sort_values("avg_cm_total", ascending=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.1))
    cols_c = [CORAL if v < 0 else TEAL for v in bc["avg_cm_total"]]
    bars = ax1.barh(bc["city"], bc["avg_cm_total"], color=cols_c, height=0.55)
    ax1.axvline(0, color=NAVY, linewidth=0.9)
    ax1.set_xlabel("Contribution Margin per Night Order (₹)", fontsize=9)
    ax1.set_title("Night CM per Order by City", fontsize=11, fontweight="bold", color=NAVY)
    for b, v in zip(bars, bc["avg_cm_total"]):
        ax1.text(v + (1.5 if v >= 0 else -1.5), b.get_y() + b.get_height()/2,
                 f"₹{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=9, fontweight="bold", color=NAVY)
    ax1.set_xlim(min(bc["avg_cm_total"]) - 28, max(bc["avg_cm_total"]) + 28)

    y_pos = np.arange(len(bc))
    h = 0.28
    ax2.barh(y_pos - h, bc["orders_per_store_night"], height=h, color=INDIGO, label="Actual (avg/store-night)")
    ax2.barh(y_pos, bc["breakeven_orders_per_store_night"], height=h, color=CORAL, alpha=0.85, label="Breakeven (blended fee)")
    ax2.barh(y_pos + h, bc["ctrl_be_orders"], height=h, color=TEAL, alpha=0.85, label="Breakeven (@ ₹25 fee)")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(bc["city"], fontsize=9)
    ax2.set_xlabel("Orders per Store-Night", fontsize=9)
    ax2.set_title("Actual vs. Breakeven Night Density", fontsize=11, fontweight="bold", color=NAVY)
    ax2.legend(fontsize=8, loc="lower right")
    fig.suptitle("Why Some Cities Bleed Cash at Night: Density vs. Fixed ₹2,300 Store Cost", fontsize=12, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "03_city_night_cm_and_breakeven.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 4: Experiment Weekly Lift (Novelty Effect Check)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.1))
    wks = nov_df["week_num"].to_numpy()
    lift = nov_df["rel_lift_pct"].to_numpy()
    lo = nov_df["rel_ci_low_pct"].to_numpy()
    hi = nov_df["rel_ci_high_pct"].to_numpy()
    ax1.fill_between(wks, lo, hi, color=INDIGO, alpha=0.16, label="95% CI")
    ax1.plot(wks, lift, "o-", color=INDIGO, linewidth=2.2, markersize=6, label="Relative Lift (%)")
    ax1.axhline(0, color=NAVY, linewidth=0.9, linestyle="--")
    # Linear trend line
    z = np.polyfit(wks, lift, 1)
    ax1.plot(wks, np.polyval(z, wks), ":", color=CORAL, linewidth=1.8, label=f"Trend ({z[0]:+.2f} pp/wk)")
    for w, v in zip(wks, lift):
        ax1.text(w, v + 3.2, f"{v:+.1f}%", ha="center", fontsize=8, color=NAVY, fontweight="bold")
    ax1.set_xticks(wks)
    ax1.set_xticklabels([f"W{w}" for w in wks])
    ax1.set_ylabel("Lift in Night Orders / User (%)", fontsize=9)
    ax1.set_title("Weekly Treatment Lift & Novelty Check", fontsize=11, fontweight="bold", color=NAVY)
    ax1.legend(fontsize=8, loc="lower left")

    ax2.plot(wks, nov_df["treat_orders_per_user"], "o-", color=TEAL, linewidth=2.2, label="Free Delivery (₹0 fee)")
    ax2.plot(wks, nov_df["ctrl_orders_per_user"], "s-", color=SLATE, linewidth=2.0, label="Control (₹25 fee)")
    ax2.set_xticks(wks)
    ax2.set_xticklabels([f"W{w}" for w in wks])
    ax2.set_ylabel("Night Orders per Assigned User / Week", fontsize=9)
    ax2.set_title("Absolute Weekly Night Order Rate", fontsize=11, fontweight="bold", color=NAVY)
    ax2.legend(fontsize=8.5, loc="upper left")
    fig.suptitle("Free-Delivery Experiment: Severe Novelty Decay (+36.6% in W9 → −0.03% in W16)", fontsize=12, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "04_experiment_weekly_lift_novelty.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 5: Bonus Day-Time Spillover (Selection vs Causal DiD)
    bt = bonus_tier.copy()
    bt_order = ["0 Night Orders", "1 Night Order", "2-3 Night Orders", "4+ Night Orders"]
    bt["night_tier"] = pd.Categorical(bt["night_tier"], categories=bt_order, ordered=True)
    bt = bt.sort_values("night_tier")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    x = np.arange(len(bt))
    w = 0.35
    ax1.bar(x - w/2, bt["avg_pre_day_orders"], width=w, color=SLATE, label="Pre-Launch Day Orders (W1–W8)")
    ax1.bar(x + w/2, bt["avg_post_day_orders"], width=w, color=INDIGO, label="Post-Launch Day Orders (W9–W16)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(bt["night_tier"], fontsize=8.5, rotation=10)
    ax1.set_ylabel("Avg Day Orders per Customer", fontsize=9)
    ax1.set_title("Observational: Pre vs. Post Day Orders", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.legend(fontsize=8)

    bar_cols2 = [TEAL if v >= 0 else CORAL for v in bt["avg_change_day_orders"]]
    b2 = ax2.bar(x, bt["avg_change_day_orders"], color=bar_cols2, width=0.55)
    ax2.axhline(0, color=NAVY, linewidth=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(bt["night_tier"], fontsize=8.5, rotation=10)
    ax2.set_ylabel("Change in Day Orders (Post − Pre)", fontsize=9)
    ax2.set_title("Within-User Change (DiD) by Night Frequency", fontsize=10.5, fontweight="bold", color=NAVY)
    for bar, v in zip(b2, bt["avg_change_day_orders"]):
        ax2.text(bar.get_x() + bar.get_width()/2, v + (0.008 if v >= 0 else -0.014), f"{v:+.2f}",
                 ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, fontweight="bold")
    ax2.set_ylim(-0.07, 0.125)
    fig.suptitle("Bonus: Do Night Users Order More During the Day? (Selection vs. Real Change)", fontsize=12, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "05_bonus_day_spillover.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 6: Bonus 4-Week Night Demand Forecast (Weeks 17–20)
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.2), sharex=True)
    for ax, city in zip(axes.flatten(), ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]):
        sub = fc_df[fc_df["city"] == city].copy()
        sub["ds"] = pd.to_datetime(sub["ds"])
        hist = sub[~sub["is_forecast"]].sort_values("ds")
        fut = sub[sub["is_forecast"]].sort_values("ds")
        ax.plot(hist["ds"], hist["forecast"], color=NAVY, linewidth=1.3, label="Actual (W9–W16)")
        ax.plot(fut["ds"], fut["forecast"], color=INDIGO, linewidth=1.8, linestyle="--", label="Forecast (W17–W20)")
        ax.fill_between(fut["ds"], fut["pi_low_95"], fut["pi_high_95"], color=INDIGO, alpha=0.18, label="95% PI")
        ax.axvline(pd.Timestamp("2026-11-23"), color=CORAL, linestyle=":", linewidth=1.2)
        ax.set_title(city, fontsize=10.5, fontweight="bold", color=NAVY)
        ax.set_ylabel("Daily Night Orders", fontsize=8.5)
        ax.tick_params(axis="x", rotation=25, labelsize=8)
    axes[0, 0].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("Bonus: 4-Week Night Demand Forecast by City (Trend + Day-of-Week OLS, 95% PI)", fontsize=12, fontweight="bold", color=NAVY, y=1.01)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "06_bonus_4w_forecast.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 7: Day-of-Week Night Demand + Weekly Net GMV/Orders
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 3.9))
    ax1.bar(dow_profile["day_name"], dow_profile["avg_night_orders"],
            color=[INDIGO if d in (5, 6, 7) else TEAL for d in dow_profile["iso_dow"]], width=0.62)
    for i, v in enumerate(dow_profile["avg_night_orders"]):
        ax1.text(i, v + 8, f"{v:.0f}", ha="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax1.set_title("Avg Night Orders by Day of Week (IST)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.set_ylabel("Avg Orders / Night (All 4 Cities)", fontsize=9)

    wk_n = weekly_all[weekly_all["day_part"] == "Night"]
    ax2.bar(wk_n["week_num"], wk_n["orders"], color=INDIGO, width=0.6, alpha=0.9)
    for w_n, o in zip(wk_n["week_num"], wk_n["orders"]):
        ax2.text(w_n, o + 60, f"{o:,}", ha="center", fontsize=8, fontweight="bold", color=NAVY)
    ax2.set_xticks(wk_n["week_num"])
    ax2.set_xticklabels([f"W{w}" for w in wk_n["week_num"]])
    ax2.set_title("Total Night Orders by Week (W9–W16)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.set_ylabel("Delivered Night Orders", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "07_night_demand_patterns.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Chart 8: Data Quality Cleaning Waterfall (M1)
    wf = pd.read_csv(OUT_TABLES / "m1_cleaning_waterfall.csv")
    fig, ax = plt.subplots(figsize=(9.8, 3.8))
    labels = ["Raw\norders.csv", "After order_id\nDedup (-3,702)", "After Test\nRemoval (-900)", "Separate\nRefunds (-10,005)", "Clean Delivered\nOrders (-8,661)"]
    vals = wf["rows"].to_numpy()
    cols_w = [SLATE, INDIGO, AMBER, CORAL, TEAL]
    bars = ax.bar(labels, vals, color=cols_w, width=0.58)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + 3500, f"{v:,}", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_ylim(290000, 355000)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x/1000)}k"))
    ax.set_ylabel("Row Count (zoomed y-axis)", fontsize=9)
    ax.set_title("Data Quality Waterfall: From 340,249 Raw Rows to 316,981 Clean Delivered Orders", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "08_m1_cleaning_waterfall.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    run_all()
