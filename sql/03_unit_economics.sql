-- Zippto Night Owl: Unit Economics Deep-Dive (M2)
-- Contribution margin build-up by hour band, city, and city x day_part

-- 1. Post-launch unit economics by hour band (all cities)
SELECT
    hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(gmv - discount), 2) AS avg_discounted_gmv,
    ROUND(AVG(gross_margin_on_goods * (gmv - discount)), 2) AS avg_goods_margin,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_store_cost,
    ROUND(AVG(cm_before_store_cost), 2) AS avg_cm_before_store,
    ROUND(AVG(contribution_margin), 2) AS avg_cm,
    ROUND(AVG(cm_net_of_refund_margin), 2) AS avg_cm_net_refund,
    ROUND(SUM(contribution_margin), 2) AS total_cm
FROM fact_delivered_orders
WHERE since_launch
GROUP BY hour_band
ORDER BY hour_band;

-- 2. Post-launch unit economics by city x day_part
SELECT
    city,
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_store_cost,
    ROUND(AVG(cm_before_store_cost), 2) AS avg_cm_before_store,
    ROUND(AVG(contribution_margin), 2) AS avg_cm,
    ROUND(AVG(cm_net_of_refund_margin), 2) AS avg_cm_net_refund,
    ROUND(SUM(contribution_margin), 2) AS total_cm,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM fact_delivered_orders
WHERE since_launch
GROUP BY city, day_part
ORDER BY day_part DESC, avg_cm ASC;

-- 3. Post-launch night unit economics by single hour (0, 1, 2, 3 IST)
SELECT
    hour_ist,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_gmv,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_store_cost,
    ROUND(AVG(cm_before_store_cost), 2) AS avg_cm_before_store,
    ROUND(AVG(contribution_margin), 2) AS avg_cm,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM fact_delivered_orders
WHERE since_launch AND day_part = 'Night'
GROUP BY hour_ist
ORDER BY hour_ist;

-- 4. Store-level night economics (all 16 night-enabled stores)
WITH store_orders AS (
    SELECT
        store_id,
        city,
        COUNT(*) AS night_orders,
        AVG(gmv) AS avg_gmv,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost + packaging_cost) AS total_var_cost,
        SUM(cm_before_store_cost) AS total_cm_before_store
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Night'
    GROUP BY store_id, city
),
store_fixed AS (
    SELECT store_id, COUNT(*) AS active_nights, SUM(store_night_cost) AS total_store_cost
    FROM store_night_spine
    GROUP BY store_id
)
SELECT
    f.store_id,
    o.city,
    f.active_nights,
    o.night_orders,
    ROUND(CAST(o.night_orders AS DOUBLE) / f.active_nights, 2) AS orders_per_night,
    ROUND(o.avg_gmv, 2) AS avg_gmv,
    ROUND(o.total_cm_before_store / o.night_orders, 2) AS cm_before_store_per_order,
    ROUND(f.total_store_cost / o.night_orders, 2) AS store_cost_per_order,
    ROUND((o.total_cm_before_store - f.total_store_cost) / o.night_orders, 2) AS cm_per_order,
    ROUND(o.total_cm_before_store - f.total_store_cost, 2) AS total_cm
FROM store_fixed f
JOIN store_orders o ON f.store_id = o.store_id
ORDER BY cm_per_order ASC;
