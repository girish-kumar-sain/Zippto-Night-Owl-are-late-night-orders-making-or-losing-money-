"""
Safe, deterministic 'Ask the Data' DuckDB query engine (Bonus feature).
No external LLM API key required — works offline and on Streamlit Community Cloud.
Translates natural-language questions (or direct read-only SQL) into live DuckDB queries
against data/processed/zippto.duckdb.
"""
from __future__ import annotations

import re
from pathlib import Path
import duckdb
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "zippto.duckdb"
PROC_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def _get_connection() -> duckdb.DuckDBPyConnection:
    if DB_PATH.exists():
        return duckdb.connect(str(DB_PATH), read_only=True)
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE VIEW fact_delivered_orders AS SELECT * FROM read_parquet('{(PROC_DIR / 'fact_delivered_orders.parquet').as_posix()}')")
    con.execute(f"CREATE VIEW store_night_spine AS SELECT * FROM read_parquet('{(PROC_DIR / 'store_night_spine.parquet').as_posix()}')")
    con.execute(f"CREATE VIEW user_experiment_metrics AS SELECT * FROM read_parquet('{(PROC_DIR / 'user_experiment_metrics.parquet').as_posix()}')")
    con.execute(f"CREATE VIEW dim_customers AS SELECT * FROM read_csv_auto('{(RAW_DIR / 'customers.csv').as_posix()}')")
    con.execute(f"CREATE VIEW dim_experiment AS SELECT * FROM read_csv_auto('{(RAW_DIR / 'experiment_assignment.csv').as_posix()}')")
    return con

SUGGESTED_QUESTIONS = [
    "Which city has the worst night contribution margin per order?",
    "Show unit economics by hour band since launch",
    "Compare free delivery vs control experiment results",
    "Which store has the highest night order volume?",
    "Which store loses the most money at night?",
    "What is the night repeat rate by city?",
    "Show weekly night orders and margin trend",
    "What is the refund rate by city for night vs day?",
    "How does promo code usage compare across night and day?",
    "Which night hour (00, 01, 02, 03) is most profitable?",
    "Show on-time % by city and day part",
    "What are the 10 busiest nights since launch?",
]

_FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|COPY|PRAGMA|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)


def _extract_city(q: str) -> str | None:
    ql = q.lower()
    for city, aliases in [
        ("Bengaluru", ["bengaluru", "bangalore", "blr"]),
        ("Mumbai", ["mumbai", "bombay"]),
        ("Gurugram", ["gurugram", "gurgaon"]),
        ("Hyderabad", ["hyderabad", "hyd"]),
    ]:
        if any(a in ql for a in aliases):
            return city
    return None


def _extract_daypart(q: str) -> str | None:
    ql = q.lower()
    has_night = "night" in ql
    has_day = re.search(r"\bday\b", ql) is not None
    if has_night and not has_day:
        return "Night"
    if has_day and not has_night:
        return "Day"
    return None


def answer_question(question: str) -> tuple[str, str, pd.DataFrame]:
    """Return (summary_markdown, sql_executed, result_dataframe)."""
    q = question.strip()
    if not q:
        return "Ask a question about Zippto Night Owl data.", "", pd.DataFrame()

    con = _get_connection()
    try:
        # Power-user direct read-only SQL mode (reject any mutating SQL keywords upfront)
        if _FORBIDDEN_SQL.search(q) and any(kw in q.upper() for kw in ("TABLE", "FROM", "INTO", "DATABASE", "INDEX", "VIEW")):
            return "Only read-only `SELECT` / `WITH` queries are permitted.", "", pd.DataFrame()
        if q.upper().startswith(("SELECT", "WITH")):
            if _FORBIDDEN_SQL.search(q):
                return "Only read-only `SELECT` / `WITH` queries are permitted.", "", pd.DataFrame()
            df = con.execute(q).df()
            return f"Executed custom read-only SQL query ({len(df):,} rows returned).", q, df

        ql = q.lower()
        city = _extract_city(q)
        dp = _extract_daypart(q)
        where_parts = ["since_launch"]
        if city:
            where_parts.append(f"city = '{city}'")
        if dp:
            where_parts.append(f"day_part = '{dp}'")
        where_sql = " AND ".join(where_parts)

        # Intent 1: Worst/best store or store-level breakdown
        if "store" in ql:
            order_dir = "ASC" if any(w in ql for w in ["worst", "lose", "loses", "negative", "lowest", "bad"]) else "DESC"
            metric_col = "total_cm" if any(w in ql for w in ["lose", "loses", "money", "profit", "margin", "cm"]) else "orders"
            sql = f"""
                SELECT
                    store_id, city,
                    COUNT(*) AS orders,
                    ROUND(COUNT(*) / 56.0, 1) AS orders_per_night,
                    ROUND(AVG(gmv), 2) AS aov,
                    ROUND(AVG(cm_before_store_cost), 2) AS cm_before_store,
                    ROUND(AVG(night_store_cost_alloc), 2) AS store_cost_per_order,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                    ROUND(SUM(contribution_margin), 2) AS total_cm,
                    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
                FROM fact_delivered_orders
                WHERE since_launch AND day_part = '{dp or "Night"}'
                {f"AND city = '{city}'" if city else ""}
                GROUP BY store_id, city
                ORDER BY {metric_col} {order_dir}
            """.strip()
            df = con.execute(sql).df()
            top = df.iloc[0]
            msg = (
                f"**{top['store_id']} ({top['city']})** ranks #1 for your query: "
                f"**{int(top['orders']):,}** orders ({top['orders_per_night']}/night), "
                f"CM/order **₹{top['cm_per_order']:+.2f}**, total CM **₹{top['total_cm']:,.0f}**."
            )
            return msg, sql, df

        # Intent 2: Hour band or specific night hours
        if "hour band" in ql or "time band" in ql:
            sql = f"""
                SELECT
                    hour_band,
                    COUNT(*) AS orders,
                    ROUND(AVG(gmv), 2) AS aov,
                    ROUND(AVG(net_revenue), 2) AS net_rev_per_order,
                    ROUND(AVG(rider_cost), 2) AS rider_cost,
                    ROUND(AVG(night_store_cost_alloc), 2) AS store_cost,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                    ROUND(SUM(contribution_margin), 2) AS total_cm,
                    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY hour_band
                ORDER BY hour_band
            """.strip()
            df = con.execute(sql).df()
            return f"Post-launch unit economics across **{len(df)} hour bands**{f' in {city}' if city else ''}.", sql, df

        if any(w in ql for w in ["hour", "00", "01", "02", "03", "hourly"]):
            sql = f"""
                SELECT
                    hour_ist,
                    day_part,
                    COUNT(*) AS orders,
                    ROUND(AVG(gmv), 2) AS aov,
                    ROUND(AVG(rider_cost), 2) AS rider_cost,
                    ROUND(AVG(night_store_cost_alloc), 2) AS store_cost,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY hour_ist, day_part
                ORDER BY hour_ist
            """.strip()
            df = con.execute(sql).df()
            return f"Hourly breakdown ({len(df)} hours IST) post-launch{f' for {city}' if city else ''}.", sql, df

        # Intent 3: Experiment comparison
        if any(w in ql for w in ["experiment", "free delivery", "control", "lift", "a/b", "ab test", "waiv"]):
            sql = f"""
                WITH grp_users AS (
                    SELECT e.experiment_group, COUNT(*) AS assigned_users
                    FROM dim_experiment e
                    JOIN dim_customers c ON e.customer_id = c.customer_id
                    {f"WHERE c.city = '{city}'" if city else ""}
                    GROUP BY e.experiment_group
                ),
                grp_ord AS (
                    SELECT
                        experiment_group,
                        COUNT(*) AS orders,
                        COUNT(DISTINCT customer_id) AS ordering_users,
                        AVG(gmv) AS aov,
                        AVG(cm_before_store_cost) AS cm_var_per_order,
                        AVG(contribution_margin) AS cm_total_per_order,
                        SUM(cm_before_store_cost) AS total_cm_var
                    FROM fact_delivered_orders
                    WHERE since_launch AND day_part = '{dp or "Night"}'
                    {f"AND city = '{city}'" if city else ""}
                    GROUP BY experiment_group
                )
                SELECT
                    u.experiment_group,
                    u.assigned_users,
                    o.ordering_users,
                    ROUND(100.0 * o.ordering_users / u.assigned_users, 2) AS conv_pct,
                    o.orders,
                    ROUND(CAST(o.orders AS DOUBLE) / u.assigned_users, 4) AS orders_per_user,
                    ROUND(o.aov, 2) AS aov,
                    ROUND(o.cm_var_per_order, 2) AS cm_before_store_per_ord,
                    ROUND(o.total_cm_var / u.assigned_users, 2) AS cm_before_store_per_user,
                    ROUND(o.cm_total_per_order, 2) AS cm_total_per_ord
                FROM grp_users u JOIN grp_ord o ON u.experiment_group = o.experiment_group
                ORDER BY u.experiment_group
            """.strip()
            df = con.execute(sql).df()
            ctrl = df[df["experiment_group"] == "control"].iloc[0]
            trt = df[df["experiment_group"] == "free_delivery"].iloc[0]
            lift = 100 * (trt["orders_per_user"] / ctrl["orders_per_user"] - 1)
            msg = (
                f"Free delivery drove **{lift:+.2f}%** more {dp or 'Night'} orders per assigned user "
                f"({trt['orders_per_user']:.4f} vs {ctrl['orders_per_user']:.4f}), "
                f"but CM (before store cost) per order dropped **₹{trt['cm_before_store_per_ord'] - ctrl['cm_before_store_per_ord']:+.2f}** "
                f"(per user: **₹{trt['cm_before_store_per_user'] - ctrl['cm_before_store_per_user']:+.2f}**)."
            )
            return msg, sql, df

        # Intent 4: Repeat rate
        if "repeat" in ql or "retention" in ql:
            sql = f"""
                WITH cust AS (
                    SELECT city, day_part, customer_id, COUNT(*) AS cnt
                    FROM fact_delivered_orders
                    WHERE {where_sql}
                    GROUP BY city, day_part, customer_id
                )
                SELECT
                    city, day_part,
                    COUNT(*) AS customers,
                    SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
                    ROUND(100.0 * SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
                FROM cust
                GROUP BY city, day_part
                ORDER BY day_part DESC, repeat_rate_pct DESC
            """.strip()
            df = con.execute(sql).df()
            return "Post-launch customer repeat rate (% placing ≥2 delivered orders).", sql, df

        # Intent 5: Weekly trend
        if any(w in ql for w in ["week", "trend", "over time", "novelty"]):
            sql = f"""
                SELECT
                    week_num,
                    CAST(week_start AS DATE) AS week_start,
                    day_part,
                    COUNT(*) AS orders,
                    ROUND(SUM(net_gmv), 2) AS net_gmv,
                    ROUND(AVG(gmv), 2) AS aov,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                    ROUND(SUM(contribution_margin), 2) AS total_cm,
                    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY week_num, week_start, day_part
                ORDER BY week_num, day_part
            """.strip()
            df = con.execute(sql).df()
            return f"Weekly trend across **W{int(df['week_num'].min())}–W{int(df['week_num'].max())}**.", sql, df

        # Intent 6: Busiest nights/days
        if any(w in ql for w in ["busiest", "top date", "top 10", "peak day", "peak night"]):
            sql = f"""
                SELECT
                    CAST(order_date_ist AS DATE) AS order_date,
                    strftime(order_date_ist, '%a') AS dow,
                    COUNT(*) AS orders,
                    ROUND(SUM(net_gmv), 2) AS net_gmv,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                    ROUND(SUM(contribution_margin), 2) AS total_cm
                FROM fact_delivered_orders
                WHERE since_launch AND day_part = '{dp or "Night"}'
                {f"AND city = '{city}'" if city else ""}
                GROUP BY 1, 2
                ORDER BY orders DESC
                LIMIT 10
            """.strip()
            df = con.execute(sql).df()
            top = df.iloc[0]
            return f"Busiest {dp or 'Night'} date was **{str(top['order_date'])[:10]} ({top['dow']})** with **{int(top['orders']):,}** orders.", sql, df

        # Intent 7: Promo code / discount
        if any(w in ql for w in ["promo", "discount", "coupon", "save15", "night15"]):
            sql = f"""
                SELECT
                    day_part,
                    promo_code,
                    COUNT(*) AS orders,
                    ROUND(AVG(gmv), 2) AS aov,
                    ROUND(AVG(discount), 2) AS avg_discount,
                    ROUND(AVG(delivery_fee), 2) AS avg_fee,
                    ROUND(AVG(contribution_margin), 2) AS cm_per_order
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY day_part, promo_code
                ORDER BY day_part DESC, orders DESC
            """.strip()
            df = con.execute(sql).df()
            return "Post-launch promo code breakdown showing average GMV, discount, delivery fee, and contribution margin.", sql, df

        # Intent 8: Refund
        if "refund" in ql:
            sql = f"""
                SELECT
                    city, day_part,
                    COUNT(*) AS orders,
                    SUM(CASE WHEN is_refunded THEN 1 ELSE 0 END) AS refunded_orders,
                    ROUND(SUM(gmv), 2) AS gross_gmv,
                    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
                    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY city, day_part
                ORDER BY day_part DESC, refund_rate_pct DESC
            """.strip()
            df = con.execute(sql).df()
            return "Refunded GMV as % of gross GMV (refunds linked via parent `order_id`, NOT refund timestamp).", sql, df

        # Intent 9: On-time / SLA / delivery time
        if any(w in ql for w in ["on-time", "ontime", "on time", "sla", "late", "minutes", "fast"]):
            sql = f"""
                SELECT
                    city, day_part,
                    AVG(promised_minutes) AS promised_min,
                    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
                    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                    COUNT(*) AS orders
                FROM fact_delivered_orders
                WHERE {where_sql}
                GROUP BY city, day_part
                ORDER BY day_part DESC, on_time_pct DESC
            """.strip()
            df = con.execute(sql).df()
            return "SLA on-time delivery % (delivered_minutes ≤ promised_minutes; 15 min at night, 10 min day).", sql, df

        # Default Intent: City-level summary (covers margin, GMV, orders, AOV, worst city)
        sort_col = "cm_per_order ASC" if any(w in ql for w in ["worst", "negative", "lose", "lowest"]) else "total_net_gmv DESC"
        sql = f"""
            SELECT
                city, day_part,
                COUNT(*) AS orders,
                ROUND(SUM(net_gmv), 2) AS total_net_gmv,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(AVG(net_revenue), 2) AS net_rev_per_order,
                ROUND(AVG(rider_cost), 2) AS rider_cost,
                ROUND(AVG(night_store_cost_alloc), 2) AS store_cost,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                ROUND(SUM(contribution_margin), 2) AS total_cm,
                ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
            FROM fact_delivered_orders
            WHERE {where_sql}
            GROUP BY city, day_part
            ORDER BY {sort_col}
        """.strip()
        df = con.execute(sql).df()
        top = df.iloc[0]
        msg = (
            f"Summary by city & day part post-launch. Top row: **{top['city']} ({top['day_part']})** — "
            f"**{int(top['orders']):,}** orders, Net GMV **₹{top['total_net_gmv']:,.0f}**, "
            f"CM/order **₹{top['cm_per_order']:+.2f}**."
        )
        return msg, sql, df
    except Exception as exc:
        return f"Query error: `{exc}`", "", pd.DataFrame()
    finally:
        con.close()
