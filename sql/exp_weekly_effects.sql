-- Weekly post-launch night outcomes by experiment group (Weeks 9-16) for novelty-effect analysis.
WITH arm_sizes AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM dim_experiment_assignment
    GROUP BY experiment_group
),
weekly_night AS (
    SELECT
        CAST((julianday(d.ist_date) - julianday('2026-08-03')) / 7 AS INTEGER) + 1 AS week_num,
        MIN(d.ist_date) AS week_start_date,
        MAX(d.ist_date) AS week_end_date,
        e.experiment_group,
        COUNT(DISTINCT d.customer_id) AS active_night_users,
        COUNT(d.order_id) AS night_orders,
        SUM(d.gmv) AS night_gmv,
        SUM(d.net_gmv) AS night_net_gmv,
        SUM(d.delivery_fee) AS night_delivery_fee,
        SUM(d.cm_refund_adj_excl_store) AS night_cm_refund_adj_excl_store,
        SUM(d.cm_refund_adj) AS night_cm_refund_adj
    FROM delivered_orders d
    JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
    WHERE d.is_post_launch = 1
      AND d.is_night = 1
    GROUP BY week_num, e.experiment_group
)
SELECT
    w.week_num,
    w.week_start_date,
    w.week_end_date,
    w.experiment_group,
    a.assigned_users,
    w.active_night_users,
    ROUND(100.0 * w.active_night_users / a.assigned_users, 4) AS weekly_conversion_pct,
    w.night_orders,
    ROUND(1.0 * w.night_orders / a.assigned_users, 6) AS orders_per_assigned_user,
    ROUND(w.night_gmv / w.night_orders, 2) AS aov_gross_gmv,
    ROUND(1.0 * w.night_orders / w.active_night_users, 4) AS orders_per_active_user,
    ROUND(w.night_cm_refund_adj_excl_store / a.assigned_users, 4) AS cm_excl_store_per_assigned_user,
    ROUND(w.night_cm_refund_adj / a.assigned_users, 4) AS cm_loaded_per_assigned_user
FROM weekly_night w
JOIN arm_sizes a ON w.experiment_group = a.experiment_group
ORDER BY w.week_num, CASE w.experiment_group WHEN 'free_delivery' THEN 1 ELSE 2 END;
