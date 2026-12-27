-- Zippto Night Owl: The 12 Business Questions (DuckDB SQL)
-- All answers computed on cleaned, deduplicated, IST-normalized delivered orders.
-- Night = 00:00-04:00 IST. Since launch = >= 2026-09-28 00:00 IST.

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS q1_delivered_orders_all_16w
FROM fact_delivered_orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS rank,
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM fact_delivered_orders
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night orders (%).
SELECT
    SUM(CASE WHEN day_part = 'Night' THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN day_part = 'Night' THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM fact_delivered_orders
WHERE since_launch;

-- Q4: Average order value (GMV) of night and day orders since launch.
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(AVG(net_gmv), 2) AS aov_net_gmv
FROM fact_delivered_orders
WHERE since_launch
GROUP BY day_part
ORDER BY day_part;

-- Q5: On-time % (delivered within promised minutes) for night and day orders since launch.
SELECT
    day_part,
    AVG(promised_minutes) AS promised_min,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
    SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 4) AS on_time_pct
FROM fact_delivered_orders
WHERE since_launch
GROUP BY day_part
ORDER BY day_part;

-- Q6: Contribution margin per order for night and day orders since launch
--     (including store-nights with no orders via store_night_spine).
WITH order_totals AS (
    SELECT
        day_part,
        COUNT(*) AS orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(cm_before_store_cost) AS total_cm_before_store
    FROM fact_delivered_orders
    WHERE since_launch
    GROUP BY day_part
),
store_night_total AS (
    SELECT
        SUM(store_night_cost) AS total_night_store_cost,
        COUNT(*) AS total_store_nights,
        SUM(CASE WHEN orders_in_store_night = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights
    FROM store_night_spine
)
SELECT
    o.day_part,
    o.orders,
    ROUND(o.total_net_revenue / o.orders, 2) AS net_revenue_per_order,
    ROUND(o.total_rider_cost / o.orders, 2) AS rider_cost_per_order,
    ROUND(o.total_packaging_cost / o.orders, 2) AS packaging_cost_per_order,
    ROUND(CASE WHEN o.day_part = 'Night' THEN s.total_night_store_cost / o.orders ELSE 0 END, 2) AS store_cost_per_order,
    ROUND(o.total_cm_before_store / o.orders, 2) AS cm_before_store_per_order,
    ROUND((o.total_cm_before_store - CASE WHEN o.day_part = 'Night' THEN s.total_night_store_cost ELSE 0 END) / o.orders, 2) AS contribution_margin_per_order,
    s.total_store_nights,
    s.zero_order_store_nights
FROM order_totals o
CROSS JOIN store_night_total s
ORDER BY o.day_part;

-- Q7: Which city has the most negative contribution margin per night order?
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(gmv) AS gmv,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(cm_before_store_cost) AS total_cm_before_store
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Night'
    GROUP BY city
),
city_stores AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(store_night_cost) AS total_store_cost
    FROM store_night_spine
    GROUP BY city
)
SELECT
    o.city,
    o.night_orders,
    ROUND(o.gmv / o.night_orders, 2) AS aov,
    ROUND(o.total_net_revenue / o.night_orders, 2) AS net_rev_per_order,
    ROUND(s.total_store_cost / o.night_orders, 2) AS store_cost_per_order,
    ROUND(o.total_cm_before_store / o.night_orders, 2) AS cm_before_store_per_order,
    ROUND((o.total_cm_before_store - s.total_store_cost) / o.night_orders, 2) AS cm_per_night_order,
    ROUND(o.total_cm_before_store - s.total_store_cost, 2) AS total_night_cm
FROM city_orders o
JOIN city_stores s ON o.city = s.city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate: of customers with >=1 night order since launch, % with >=2.
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
--     Refunds linked to parent delivered order via order_id (not refund timestamp).
SELECT
    day_part,
    COUNT(*) AS orders,
    SUM(CASE WHEN is_refunded THEN 1 ELSE 0 END) AS refunded_orders,
    ROUND(100.0 * SUM(CASE WHEN is_refunded THEN 1.0 ELSE 0.0 END) / COUNT(*), 4) AS refund_order_rate_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_gmv_rate_pct
FROM fact_delivered_orders
WHERE since_launch
GROUP BY day_part
ORDER BY day_part;

-- Q10: How many duplicate order rows did you remove?
SELECT
    (SELECT COUNT(*) FROM raw_orders) AS raw_rows,
    (SELECT COUNT(DISTINCT order_id) FROM raw_orders) AS unique_order_ids,
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(DISTINCT order_id) FROM raw_orders) AS duplicate_order_id_rows_removed,
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw_orders)) AS exact_duplicate_rows_only;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT
    COUNT(*) AS utc_raw_rows,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 4) AS utc_share_pct
FROM raw_orders
WHERE source_system = 'legacy_pos' OR ENDS_WITH(created_at, 'Z');

-- Q12: Experiment: night orders per assigned user in free_delivery vs control since launch, and % lift.
WITH assigned AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM dim_experiment
    GROUP BY experiment_group
),
night_orders AS (
    SELECT
        experiment_group,
        COUNT(*) AS night_orders,
        COUNT(DISTINCT customer_id) AS ordering_users
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Night'
    GROUP BY experiment_group
),
rates AS (
    SELECT
        a.experiment_group,
        a.assigned_users,
        n.ordering_users,
        n.night_orders,
        CAST(n.night_orders AS DOUBLE) / a.assigned_users AS orders_per_assigned_user
    FROM assigned a
    JOIN night_orders n ON a.experiment_group = n.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    ordering_users,
    night_orders,
    ROUND(orders_per_assigned_user, 6) AS orders_per_assigned_user,
    ROUND(
        100.0 * (
            orders_per_assigned_user /
            MAX(CASE WHEN experiment_group = 'control' THEN orders_per_assigned_user END) OVER () - 1.0
        ),
        4
    ) AS pct_lift_vs_control
FROM rates
ORDER BY experiment_group;
