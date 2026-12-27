"""
Zippto Night Owl — Reproducible ETL Pipeline & Data Quality Audit (DuckDB).

Executes sql/01_cleaning_and_schema.sql, verifies data integrity invariants,
exports processed Parquet files and M1 data quality audit metrics.
"""
from __future__ import annotations

import json
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
OUT_TABLES = ROOT / "outputs" / "tables"
DB_PATH = PROC_DIR / "zippto.duckdb"


def run_pipeline() -> None:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH))
    sql_clean = (ROOT / "sql" / "01_cleaning_and_schema.sql").read_text(encoding="utf-8")
    con.execute(sql_clean)

    # Also build user_experiment_metrics table
    sql_exp = (ROOT / "sql" / "04_experiment_analysis.sql").read_text(encoding="utf-8")
    # Execute only the CREATE TABLE statement
    create_stmt = sql_exp.split(";")[0] + ";"
    con.execute(create_stmt)

    # Integrity assertions
    checks = {
        "unmapped_cities": con.execute("SELECT COUNT(*) FROM staged_orders WHERE city = 'UNKNOWN'").fetchone()[0],
        "city_vs_store_mismatch": con.execute("""
            SELECT COUNT(*) FROM staged_orders o
            JOIN dim_stores s ON o.store_id = s.store_id
            WHERE o.city != s.city
        """).fetchone()[0],
        "dup_ist_timestamp_conflicts": con.execute("""
            SELECT COUNT(*) FROM (
                SELECT order_id FROM staged_orders
                GROUP BY order_id HAVING COUNT(DISTINCT created_at_ist) > 1
            )
        """).fetchone()[0],
        "dup_city_conflicts": con.execute("""
            SELECT COUNT(*) FROM (
                SELECT order_id FROM staged_orders
                GROUP BY order_id HAVING COUNT(DISTINCT city) > 1
            )
        """).fetchone()[0],
        "orphan_clean_customers": con.execute("""
            SELECT COUNT(*) FROM clean_all_events o
            LEFT JOIN dim_customers c ON o.customer_id = c.customer_id
            WHERE c.customer_id IS NULL
        """).fetchone()[0],
        "unmatched_refunds": con.execute("""
            SELECT COUNT(*) FROM clean_refunds r
            LEFT JOIN clean_all_events o ON r.parent_order_id = o.order_id AND o.status = 'DELIVERED'
            WHERE o.order_id IS NULL
        """).fetchone()[0],
        "night_orders_at_non_night_stores": con.execute("""
            SELECT COUNT(*) FROM fact_delivered_orders
            WHERE since_launch AND day_part = 'Night' AND NOT store_night_enabled
        """).fetchone()[0],
        "negative_gmv_in_delivered": con.execute("""
            SELECT COUNT(*) FROM fact_delivered_orders WHERE gmv <= 0
        """).fetchone()[0],
    }
    print("Integrity Checks:", json.dumps(checks, indent=2))
    assert all(v == 0 for v in checks.values()), f"Integrity check failed: {checks}"

    # Build M1 Data Quality Audit Table
    raw_total = con.execute("SELECT COUNT(*) FROM raw_orders").fetchone()[0]
    exact_dups = con.execute("""
        SELECT COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw_orders))
        FROM raw_orders
    """).fetchone()[0]
    oid_dups = con.execute("""
        SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders
    """).fetchone()[0]
    utc_raw = con.execute("SELECT COUNT(*) FROM staged_orders WHERE is_utc_source").fetchone()[0]
    utc_clean = con.execute("SELECT COUNT(*) FROM clean_all_events WHERE is_utc_source").fetchone()[0]
    city_non_canon_raw = con.execute("SELECT COUNT(*) FROM staged_orders WHERE raw_city != city").fetchone()[0]
    city_non_canon_clean = con.execute("SELECT COUNT(*) FROM clean_all_events WHERE raw_city != city").fetchone()[0]
    test_raw = con.execute("SELECT COUNT(*) FROM staged_orders WHERE is_test").fetchone()[0]
    test_after_dedup = con.execute("SELECT COUNT(*) FROM dedup_orders WHERE is_test").fetchone()[0]
    cancelled_clean = con.execute("SELECT COUNT(*) FROM clean_all_events WHERE status = 'CANCELLED'").fetchone()[0]
    refund_raw = con.execute("SELECT COUNT(*) FROM staged_orders WHERE status = 'REFUNDED'").fetchone()[0]
    refund_clean = con.execute("SELECT COUNT(*) FROM clean_refunds").fetchone()[0]
    delivered_clean = con.execute("SELECT COUNT(*) FROM fact_delivered_orders").fetchone()[0]

    # Timezone boundary shifts (on unique non-test rows)
    tz_shifts = con.execute("""
        SELECT
            SUM(CASE
                WHEN EXTRACT(HOUR FROM CAST(strptime(REPLACE(raw_created_at, 'Z', ''), '%Y-%m-%dT%H:%M:%S') AS TIMESTAMP)) < 4
                 AND hour_ist >= 4 THEN 1 ELSE 0 END) AS utc_night_actually_day,
            SUM(CASE
                WHEN EXTRACT(HOUR FROM CAST(strptime(REPLACE(raw_created_at, 'Z', ''), '%Y-%m-%dT%H:%M:%S') AS TIMESTAMP)) >= 4
                 AND hour_ist < 4 THEN 1 ELSE 0 END) AS utc_day_actually_night
        FROM clean_all_events
        WHERE is_utc_source
    """).fetchone()

    # Delivered-only timezone flips since launch
    tz_shifts_deliv = con.execute("""
        SELECT
            SUM(CASE
                WHEN EXTRACT(HOUR FROM (created_at_ist - INTERVAL 330 MINUTE)) < 4
                 AND hour_ist >= 4 THEN 1 ELSE 0 END) AS utc_night_actually_day,
            SUM(CASE
                WHEN EXTRACT(HOUR FROM (created_at_ist - INTERVAL 330 MINUTE)) >= 4
                 AND hour_ist < 4 THEN 1 ELSE 0 END) AS utc_day_actually_night
        FROM fact_delivered_orders
        WHERE is_utc_source AND since_launch
    """).fetchone()

    # Refund timestamp trap (refund row timestamp vs parent order timestamp)
    ref_flips = con.execute("""
        SELECT
            COUNT(*) AS total_refunds,
            SUM(CASE WHEN (EXTRACT(HOUR FROM r.refunded_at_ist) < 4) != (f.hour_ist < 4) THEN 1 ELSE 0 END) AS night_day_flips,
            SUM(CASE WHEN (r.refunded_at_ist >= TIMESTAMP '2026-09-28 00:00:00') != f.since_launch THEN 1 ELSE 0 END) AS launch_boundary_flips
        FROM clean_refunds r
        JOIN fact_delivered_orders f ON r.parent_order_id = f.order_id
    """).fetchone()

    # Naive refund timestamp vs parent linkage for Q9
    refund_city_variants = con.execute("""
        SELECT raw_city, city, COUNT(*) AS row_count
        FROM staged_orders
        GROUP BY raw_city, city
        ORDER BY city, row_count DESC
    """).df()
    refund_city_variants.to_csv(OUT_TABLES / "m1_city_variants.csv", index=False)

    # M1 waterfall
    waterfall = pd.DataFrame([
        {"stage": "1. Raw rows in orders.csv", "rows": raw_total, "delta": 0, "note": "16 weeks, 2026-08-03 to 2026-11-23 IST"},
        {"stage": "2. Deduplicate on order_id (after IST & city normalization)", "rows": raw_total - oid_dups, "delta": -oid_dups, "note": f"{exact_dups:,} exact dups + {oid_dups - exact_dups:,} cross-source/city-variant dups"},
        {"stage": "3. Remove QA/test orders (is_test = True, C_TEST_QA)", "rows": raw_total - oid_dups - test_after_dedup, "delta": -test_after_dedup, "note": f"{test_raw:,} raw test rows ({test_raw - test_after_dedup} were also duplicates)"},
        {"stage": "4. Separate REFUNDED negative rows (joined back by order_id)", "rows": raw_total - oid_dups - test_after_dedup - refund_clean, "delta": -refund_clean, "note": f"{refund_raw:,} raw refund rows; {refund_clean:,} unique; 100% matched parent DELIVERED order"},
        {"stage": "5. Exclude CANCELLED orders", "rows": delivered_clean, "delta": -cancelled_clean, "note": "Delivered orders retained for revenue, SLA, margin & experiment analysis"},
    ])
    waterfall.to_csv(OUT_TABLES / "m1_cleaning_waterfall.csv", index=False)

    dq_summary = pd.DataFrame([
        {"issue": "Duplicate order rows (exact + cross-system/spelling)", "raw_rows_affected": oid_dups, "after_clean_affected": 0, "fix": "Normalize IST & city first, then dedup on order_id (keep app / canonical city). Note: exact dedup alone misses 2,569 rows."},
        {"issue": "Mixed UTC & IST timestamps (source_system = legacy_pos)", "raw_rows_affected": utc_raw, "after_clean_affected": 0, "fix": f"Add +05:30 to legacy_pos ('Z') timestamps. Prevents {tz_shifts[0]+tz_shifts[1]:,} day/night misclassifications ({tz_shifts[0]:,} UTC-night actually IST-day, {tz_shifts[1]:,} UTC-day actually IST-night)."},
        {"issue": "Inconsistent city spellings (13 variants -> 4 cities)", "raw_rows_affected": city_non_canon_raw, "after_clean_affected": 0, "fix": "TRIM + LOWER map (Bombay/mumbai->Mumbai, Bangalore/BLR/bengaluru ->Bengaluru, Gurgaon/gurugram->Gurugram, Hyd/hyderabad ->Hyderabad). 0 mismatches vs stores.csv."},
        {"issue": "Internal QA test orders (is_test = True, C_TEST_QA, ₹1 GMV)", "raw_rows_affected": test_raw, "after_clean_affected": 0, "fix": f"Filter is_test = False ({test_after_dedup} unique test orders removed after dedup)."},
        {"issue": "Refunds as separate negative-GMV rows (+6h timestamp)", "raw_rows_affected": refund_raw, "after_clean_affected": 0, "fix": f"Strip '-R' suffix & join {refund_clean:,} unique refunds to parent DELIVERED order. Avoids {ref_flips[1]:,} night/day flips and {ref_flips[2]} launch-boundary flips."},
        {"issue": "Cancelled orders (no delivered_minutes)", "raw_rows_affected": con.execute("SELECT COUNT(*) FROM staged_orders WHERE status='CANCELLED'").fetchone()[0], "after_clean_affected": 0, "fix": f"Excluded {cancelled_clean:,} unique cancelled orders from delivered-order metrics (tracked separately in DQ)."},
        {"issue": "Null promo_code on non-promo orders", "raw_rows_affected": con.execute("SELECT COUNT(*) FROM staged_orders WHERE promo_code IS NULL").fetchone()[0], "after_clean_affected": 0, "fix": "Coalesced to 'NONE' for reporting; expected for organic orders."},
        {"issue": "Post-cutoff tail date (2026-11-23 00:00–05:03 IST)", "raw_rows_affected": con.execute("SELECT COUNT(*) FROM staged_orders WHERE CAST(created_at_ist AS DATE) = DATE '2026-11-23'").fetchone()[0], "after_clean_affected": 0, "fix": "All 36 events are +6h refund timestamps from Nov 22 evening orders; 0 orders placed. Operating window = 56 exact nights (Sep 28–Nov 22)."},
    ])
    dq_summary.to_csv(OUT_TABLES / "m1_data_quality_summary.csv", index=False)

    # Export clean datasets to parquet for fast Streamlit dashboard loading
    con.execute(f"COPY fact_delivered_orders TO '{(PROC_DIR / 'fact_delivered_orders.parquet').as_posix()}' (FORMAT PARQUET);")
    con.execute(f"COPY store_night_spine TO '{(PROC_DIR / 'store_night_spine.parquet').as_posix()}' (FORMAT PARQUET);")
    con.execute(f"COPY user_experiment_metrics TO '{(PROC_DIR / 'user_experiment_metrics.parquet').as_posix()}' (FORMAT PARQUET);")

    # Export pre-computed M1 stats JSON
    m1_meta = {
        "raw_rows": raw_total,
        "exact_dups": exact_dups,
        "oid_dups_removed": oid_dups,
        "diff_dups_caught": oid_dups - exact_dups,
        "utc_raw_rows": utc_raw,
        "utc_clean_rows": utc_clean,
        "city_non_canon_raw": city_non_canon_raw,
        "city_non_canon_clean": city_non_canon_clean,
        "test_raw": test_raw,
        "test_unique_removed": test_after_dedup,
        "refund_raw": refund_raw,
        "refund_unique": refund_clean,
        "cancelled_unique": cancelled_clean,
        "delivered_clean": delivered_clean,
        "tz_all_utc_night_to_day": tz_shifts[0],
        "tz_all_utc_day_to_night": tz_shifts[1],
        "tz_post_deliv_utc_night_to_day": tz_shifts_deliv[0],
        "tz_post_deliv_utc_day_to_night": tz_shifts_deliv[1],
        "refund_night_day_flips": ref_flips[1],
        "refund_launch_boundary_flips": ref_flips[2],
        "store_nights_operating": con.execute("SELECT COUNT(*) FROM store_night_spine").fetchone()[0],
        "store_nights_zero_orders": con.execute("SELECT SUM(CASE WHEN orders_in_store_night=0 THEN 1 ELSE 0 END) FROM store_night_spine").fetchone()[0],
        "total_night_store_cost": con.execute("SELECT SUM(store_night_cost) FROM store_night_spine").fetchone()[0],
        "integrity_checks": checks,
    }
    (OUT_TABLES / "m1_audit.json").write_text(json.dumps(m1_meta, indent=2), encoding="utf-8")

    # Print key counts
    print("\n=== M1 WATERFALL ===")
    print(waterfall.to_string(index=False))
    print("\n=== M1 META ===")
    print(json.dumps(m1_meta, indent=2))
    con.close()


if __name__ == "__main__":
    run_pipeline()
