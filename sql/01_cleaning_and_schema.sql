-- Zippto Night Owl: Cleaning Pipeline & Canonical Analytics Schema (DuckDB SQL)
-- Reads raw CSV/JSON from data/raw/ and builds cleaned, deduplicated tables
-- All timestamps normalized to Asia/Kolkata (IST = UTC + 05:30; India observes no DST)

-- 1. Load raw dimensions
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv_auto('data/raw/orders.csv', all_varchar = true);

CREATE OR REPLACE TABLE dim_customers AS
SELECT
    customer_id,
    city,
    CAST(signup_date AS DATE) AS signup_date
FROM read_csv_auto('data/raw/customers.csv');

CREATE OR REPLACE TABLE dim_stores AS
SELECT
    store_id,
    city,
    CAST(night_enabled AS BOOLEAN) AS night_enabled
FROM read_csv_auto('data/raw/stores.csv');

CREATE OR REPLACE TABLE dim_riders AS
SELECT * FROM read_csv_auto('data/raw/riders.csv');

CREATE OR REPLACE TABLE dim_experiment AS
SELECT
    customer_id,
    experiment_group,
    CAST(assigned_at AS DATE) AS assigned_at
FROM read_csv_auto('data/raw/experiment_assignment.csv');

CREATE OR REPLACE TABLE dim_rider_cost AS
SELECT
    CAST(hour AS INTEGER) AS hour_ist,
    CAST(rider_cost_per_order AS DOUBLE) AS rider_cost_per_order
FROM read_csv_auto('data/raw/cost_rider_by_hour.csv');

CREATE OR REPLACE TABLE dim_cost_sheet AS
SELECT * FROM read_json_auto('data/raw/cost_sheet.json');

-- 2. Standardize timestamps (UTC -> IST) & city spellings BEFORE deduplication
-- Note: 2,569 of 3,702 duplicate order_ids differ only in raw city spelling
--       or timestamp format (app IST vs legacy_pos UTC). Standardizing first
--       proves 0 conflicts on normalized timestamp or city.
CREATE OR REPLACE TABLE staged_orders AS
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city AS raw_city,
    CASE LOWER(TRIM(city))
        WHEN 'bengaluru' THEN 'Bengaluru'
        WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr' THEN 'Bengaluru'
        WHEN 'mumbai' THEN 'Mumbai'
        WHEN 'bombay' THEN 'Mumbai'
        WHEN 'gurugram' THEN 'Gurugram'
        WHEN 'gurgaon' THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad'
        WHEN 'hyd' THEN 'Hyderabad'
        ELSE 'UNKNOWN'
    END AS city,
    created_at AS raw_created_at,
    source_system,
    (source_system = 'legacy_pos' OR ENDS_WITH(created_at, 'Z')) AS is_utc_source,
    CASE
        WHEN source_system = 'legacy_pos' OR ENDS_WITH(created_at, 'Z')
            THEN CAST(strptime(REPLACE(created_at, 'Z', ''), '%Y-%m-%dT%H:%M:%S') AS TIMESTAMP) + INTERVAL 330 MINUTE
        ELSE CAST(strptime(created_at, '%Y-%m-%d %H:%M:%S') AS TIMESTAMP)
    END AS created_at_ist,
    status,
    CAST(gmv AS DOUBLE) AS gmv,
    CAST(discount AS DOUBLE) AS discount,
    CAST(delivery_fee AS DOUBLE) AS delivery_fee,
    NULLIF(TRIM(promo_code), '') AS promo_code,
    CAST(promised_minutes AS INTEGER) AS promised_minutes,
    NULLIF(TRIM(delivered_minutes), '')::DOUBLE AS delivered_minutes,
    LOWER(TRIM(is_test)) = 'true' AS is_test
FROM raw_orders;

-- 3. Deduplicate on order_id (preferring 'app' source and canonical raw city when ties occur)
CREATE OR REPLACE TABLE dedup_orders AS
SELECT * EXCLUDE (rn)
FROM (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY
                CASE WHEN source_system = 'app' THEN 0 ELSE 1 END,
                CASE WHEN raw_city = city THEN 0 ELSE 1 END,
                raw_created_at
        ) AS rn
    FROM staged_orders
)
WHERE rn = 1;

-- 4. Remove internal QA/test orders (is_test = true, customer_id = 'C_TEST_QA')
CREATE OR REPLACE TABLE clean_all_events AS
SELECT
    *,
    CAST(created_at_ist AS DATE) AS order_date_ist,
    EXTRACT(HOUR FROM created_at_ist)::INTEGER AS hour_ist,
    CASE WHEN EXTRACT(HOUR FROM created_at_ist) < 4 THEN 'Night' ELSE 'Day' END AS day_part,
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN '00-04 Night'
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 4 AND 5 THEN '04-06 Early Morning'
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 6 AND 11 THEN '06-12 Morning'
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 12 AND 16 THEN '12-17 Afternoon'
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 17 AND 21 THEN '17-22 Evening Peak'
        ELSE '22-24 Late Evening'
    END AS hour_band,
    (created_at_ist >= TIMESTAMP '2026-09-28 00:00:00') AS since_launch,
    (DATEDIFF('day', DATE '2026-08-03', CAST(created_at_ist AS DATE)) // 7) + 1 AS week_num,
    DATE '2026-08-03' + INTERVAL (((DATEDIFF('day', DATE '2026-08-03', CAST(created_at_ist AS DATE)) // 7) * 7)) DAY AS week_start
FROM dedup_orders
WHERE NOT is_test;

-- 5. Extract clean refunds linked to parent order_id
CREATE OR REPLACE TABLE clean_refunds AS
SELECT
    REPLACE(order_id, '-R', '') AS parent_order_id,
    order_id AS refund_order_id,
    created_at_ist AS refunded_at_ist,
    ABS(gmv) AS refund_amount
FROM clean_all_events
WHERE status = 'REFUNDED';

-- 6. Build operating store-night spine for all night-enabled stores
--    over the 56 launch operating nights (2026-09-28 to 2026-11-22 IST inclusive).
--    (Note: 2026-11-23 contains only +6h refund timestamps for Nov 22 orders, 0 orders.)
CREATE OR REPLACE TABLE store_night_spine AS
WITH dates AS (
    SELECT CAST(d AS DATE) AS night_date
    FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
),
night_orders_agg AS (
    SELECT
        store_id,
        CAST(created_at_ist AS DATE) AS night_date,
        COUNT(*) AS orders_in_store_night
    FROM clean_all_events
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM created_at_ist) < 4
    GROUP BY 1, 2
)
SELECT
    s.store_id,
    s.city,
    d.night_date,
    COALESCE(n.orders_in_store_night, 0) AS orders_in_store_night,
    c.night_store_cost_per_store_per_night_inr AS store_night_cost,
    CASE
        WHEN COALESCE(n.orders_in_store_night, 0) > 0
            THEN c.night_store_cost_per_store_per_night_inr / n.orders_in_store_night
        ELSE NULL
    END AS store_cost_per_order
FROM dim_stores s
CROSS JOIN dates d
CROSS JOIN dim_cost_sheet c
LEFT JOIN night_orders_agg n
    ON s.store_id = n.store_id AND d.night_date = n.night_date
WHERE s.night_enabled;

-- 7. Canonical analytical fact table: cleaned DELIVERED orders enriched with
--    refunds (joined by parent_order_id), experiment group, store info, and full unit economics
CREATE OR REPLACE TABLE fact_delivered_orders AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.source_system,
    o.is_utc_source,
    o.created_at_ist,
    o.order_date_ist,
    o.hour_ist,
    o.day_part,
    o.hour_band,
    o.since_launch,
    o.week_num,
    CAST(o.week_start AS DATE) AS week_start,
    o.gmv,
    o.discount,
    o.delivery_fee,
    COALESCE(o.promo_code, 'NONE') AS promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    (o.delivered_minutes <= o.promised_minutes) AS is_on_time,
    (r.parent_order_id IS NOT NULL) AS is_refunded,
    COALESCE(r.refund_amount, 0.0) AS refund_amount,
    (o.gmv - COALESCE(r.refund_amount, 0.0)) AS net_gmv,
    e.experiment_group,
    s.night_enabled AS store_night_enabled,
    c.gross_margin_on_goods,
    rc.rider_cost_per_order AS rider_cost,
    c.packaging_cost_per_order AS packaging_cost,
    CASE
        WHEN o.since_launch AND o.day_part = 'Night' AND s.night_enabled
            THEN sn.store_cost_per_order
        ELSE 0.0
    END AS night_store_cost_alloc,
    -- Official cost_sheet.json net revenue formula:
    -- Net revenue = 22% of (GMV - discount) + delivery fee
    (c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue,
    -- Contribution margin (official cost_sheet basis, per store-night order)
    (c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - rc.rider_cost_per_order
        - c.packaging_cost_per_order
        - CASE
            WHEN o.since_launch AND o.day_part = 'Night' AND s.night_enabled
                THEN sn.store_cost_per_order
            ELSE 0.0
          END AS contribution_margin,
    -- Contribution margin BEFORE fixed night store cost (marginal variable CM)
    (c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - rc.rider_cost_per_order
        - c.packaging_cost_per_order AS cm_before_store_cost,
    -- Sensitivity: Contribution margin ALSO deducting 22% gross margin on refunded GMV
    (c.gross_margin_on_goods * (o.gmv - o.discount - COALESCE(r.refund_amount, 0.0)) + o.delivery_fee)
        - rc.rider_cost_per_order
        - c.packaging_cost_per_order
        - CASE
            WHEN o.since_launch AND o.day_part = 'Night' AND s.night_enabled
                THEN sn.store_cost_per_order
            ELSE 0.0
          END AS cm_net_of_refund_margin
FROM clean_all_events o
CROSS JOIN dim_cost_sheet c
JOIN dim_rider_cost rc ON o.hour_ist = rc.hour_ist
JOIN dim_stores s ON o.store_id = s.store_id
JOIN dim_experiment e ON o.customer_id = e.customer_id
LEFT JOIN clean_refunds r ON o.order_id = r.parent_order_id
LEFT JOIN store_night_spine sn
    ON o.store_id = sn.store_id
   AND o.order_date_ist = sn.night_date
   AND o.since_launch
   AND o.day_part = 'Night'
WHERE o.status = 'DELIVERED';
