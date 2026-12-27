-- Zippto Night Owl: Experiment Analysis Views (M4)
-- User-level table for randomization balance, ITT treatment effects, novelty, and spillover

CREATE OR REPLACE TABLE user_experiment_metrics AS
WITH pre_stats AS (
    SELECT
        customer_id,
        COUNT(*) AS pre_orders,
        SUM(gmv) AS pre_gmv,
        SUM(discount) AS pre_discount,
        SUM(contribution_margin) AS pre_cm,
        AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END) AS pre_on_time_rate,
        SUM(CASE WHEN promo_code != 'NONE' THEN 1 ELSE 0 END) AS pre_promo_orders
    FROM fact_delivered_orders
    WHERE NOT since_launch
    GROUP BY customer_id
),
post_night AS (
    SELECT
        customer_id,
        COUNT(*) AS post_night_orders,
        SUM(gmv) AS post_night_gmv,
        SUM(discount) AS post_night_discount,
        SUM(delivery_fee) AS post_night_delivery_fee,
        SUM(net_revenue) AS post_night_net_revenue,
        SUM(rider_cost) AS post_night_rider_cost,
        SUM(packaging_cost) AS post_night_packaging_cost,
        SUM(night_store_cost_alloc) AS post_night_store_cost,
        SUM(cm_before_store_cost) AS post_night_cm_var,
        SUM(contribution_margin) AS post_night_cm_total,
        SUM(cm_net_of_refund_margin) AS post_night_cm_net_refund,
        SUM(refund_amount) AS post_night_refund_gmv
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Night'
    GROUP BY customer_id
),
post_day AS (
    SELECT
        customer_id,
        COUNT(*) AS post_day_orders,
        SUM(gmv) AS post_day_gmv,
        SUM(contribution_margin) AS post_day_cm
    FROM fact_delivered_orders
    WHERE since_launch AND day_part = 'Day'
    GROUP BY customer_id
)
SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date,
    DATEDIFF('day', c.signup_date, DATE '2026-09-28') AS tenure_days_at_launch,
    COALESCE(p.pre_orders, 0) AS pre_orders,
    COALESCE(p.pre_gmv, 0.0) AS pre_gmv,
    COALESCE(p.pre_discount, 0.0) AS pre_discount,
    COALESCE(p.pre_cm, 0.0) AS pre_cm,
    p.pre_on_time_rate,
    COALESCE(p.pre_promo_orders, 0) AS pre_promo_orders,
    COALESCE(n.post_night_orders, 0) AS post_night_orders,
    (COALESCE(n.post_night_orders, 0) >= 1)::INTEGER AS converted_night,
    (COALESCE(n.post_night_orders, 0) >= 2)::INTEGER AS repeat_night,
    COALESCE(n.post_night_gmv, 0.0) AS post_night_gmv,
    COALESCE(n.post_night_discount, 0.0) AS post_night_discount,
    COALESCE(n.post_night_delivery_fee, 0.0) AS post_night_delivery_fee,
    COALESCE(n.post_night_net_revenue, 0.0) AS post_night_net_revenue,
    COALESCE(n.post_night_cm_var, 0.0) AS post_night_cm_var,
    COALESCE(n.post_night_cm_total, 0.0) AS post_night_cm_total,
    COALESCE(n.post_night_cm_net_refund, 0.0) AS post_night_cm_net_refund,
    COALESCE(n.post_night_refund_gmv, 0.0) AS post_night_refund_gmv,
    COALESCE(d.post_day_orders, 0) AS post_day_orders,
    COALESCE(d.post_day_gmv, 0.0) AS post_day_gmv,
    COALESCE(d.post_day_cm, 0.0) AS post_day_cm,
    COALESCE(n.post_night_orders, 0) + COALESCE(d.post_day_orders, 0) AS post_total_orders,
    COALESCE(n.post_night_gmv, 0.0) + COALESCE(d.post_day_gmv, 0.0) AS post_total_gmv,
    COALESCE(n.post_night_cm_var, 0.0) + COALESCE(d.post_day_cm, 0.0) AS post_total_cm_var,
    COALESCE(n.post_night_cm_total, 0.0) + COALESCE(d.post_day_cm, 0.0) AS post_total_cm_total
FROM dim_experiment e
JOIN dim_customers c ON e.customer_id = c.customer_id
LEFT JOIN pre_stats p ON e.customer_id = p.customer_id
LEFT JOIN post_night n ON e.customer_id = n.customer_id
LEFT JOIN post_day d ON e.customer_id = d.customer_id;

-- Weekly experiment rollup (novelty check across weeks 9 to 16)
SELECT
    w.week_num,
    CAST(MIN(w.week_start) AS DATE) AS week_start,
    e.experiment_group,
    (SELECT COUNT(*) FROM dim_experiment de WHERE de.experiment_group = e.experiment_group) AS assigned_users,
    COUNT(*) AS night_orders,
    COUNT(DISTINCT e.customer_id) AS night_users,
    ROUND(AVG(w.gmv), 2) AS aov,
    ROUND(AVG(w.cm_before_store_cost), 2) AS cm_var_per_order,
    ROUND(AVG(w.contribution_margin), 2) AS cm_total_per_order
FROM fact_delivered_orders w
JOIN dim_experiment e ON w.customer_id = e.customer_id
WHERE w.since_launch AND w.day_part = 'Night'
GROUP BY w.week_num, e.experiment_group
ORDER BY w.week_num, e.experiment_group;
