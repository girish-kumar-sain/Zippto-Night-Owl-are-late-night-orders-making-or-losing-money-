-- Zippto Night Owl: Bonus Analysis — Do Night Users Order More During the Day Too?
-- Separates (A) observational selection bias from (B) pre-vs-post DiD & (C) experimental ITT spillover

WITH user_periods AS (
    SELECT
        u.customer_id,
        u.city,
        u.experiment_group,
        (u.post_night_orders >= 1) AS is_night_user,
        CASE
            WHEN u.post_night_orders = 0 THEN '0 Night Orders'
            WHEN u.post_night_orders = 1 THEN '1 Night Order'
            WHEN u.post_night_orders BETWEEN 2 AND 3 THEN '2-3 Night Orders'
            ELSE '4+ Night Orders'
        END AS night_tier,
        u.pre_orders AS pre_day_orders,
        u.pre_gmv AS pre_day_gmv,
        u.post_day_orders,
        u.post_day_gmv,
        u.post_day_orders - u.pre_orders AS did_day_orders,
        u.post_day_gmv - u.pre_gmv AS did_day_gmv
    FROM user_experiment_metrics u
)
SELECT
    night_tier,
    COUNT(*) AS users,
    ROUND(AVG(pre_day_orders), 4) AS avg_pre_day_orders,
    ROUND(AVG(post_day_orders), 4) AS avg_post_day_orders,
    ROUND(AVG(did_day_orders), 4) AS avg_change_day_orders,
    ROUND(100.0 * (AVG(post_day_orders) / NULLIF(AVG(pre_day_orders), 0) - 1.0), 2) AS pct_change_day_orders,
    ROUND(AVG(pre_day_gmv), 2) AS avg_pre_day_gmv,
    ROUND(AVG(post_day_gmv), 2) AS avg_post_day_gmv,
    ROUND(AVG(did_day_gmv), 2) AS avg_change_day_gmv
FROM user_periods
GROUP BY night_tier
ORDER BY night_tier;
