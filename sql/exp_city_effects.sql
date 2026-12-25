-- City × Experiment Group ITT summary (post-launch night orders & variable/loaded CM).
WITH user_city_night AS (
    SELECT
        e.customer_id,
        c.city,
        e.experiment_group,
        COUNT(d.order_id) AS night_orders,
        COALESCE(SUM(d.gmv), 0.0) AS night_gmv,
        COALESCE(SUM(d.cm_refund_adj_excl_store), 0.0) AS night_cm_excl_store,
        COALESCE(SUM(d.cm_refund_adj), 0.0) AS night_cm_loaded
    FROM dim_experiment_assignment e
    JOIN dim_customers c ON e.customer_id = c.customer_id
    LEFT JOIN delivered_orders d
        ON e.customer_id = d.customer_id
       AND d.is_post_launch = 1
       AND d.is_night = 1
    GROUP BY e.customer_id, c.city, e.experiment_group
)
SELECT
    city,
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) AS active_night_users,
    ROUND(100.0 * SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS conversion_pct,
    SUM(night_orders) AS total_night_orders,
    ROUND(AVG(night_orders), 6) AS orders_per_assigned_user,
    ROUND(SUM(night_gmv) / NULLIF(SUM(night_orders), 0), 2) AS aov_gross_gmv,
    ROUND(AVG(night_cm_excl_store), 4) AS cm_excl_store_per_assigned_user,
    ROUND(AVG(night_cm_loaded), 4) AS cm_loaded_per_assigned_user
FROM user_city_night
GROUP BY city, experiment_group
ORDER BY city, CASE experiment_group WHEN 'free_delivery' THEN 1 ELSE 2 END;
