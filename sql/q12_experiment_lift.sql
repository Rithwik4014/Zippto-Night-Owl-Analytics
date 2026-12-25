-- Q12: Experiment (ITT): night orders per assigned user for free_delivery vs control since launch, and % lift.
-- Uses vw_experiment_itt covering ALL 42,000 assigned users (including customers with 0 orders).
WITH arm_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(CASE WHEN post_launch_night_orders > 0 THEN 1 ELSE 0 END) AS active_night_users,
        SUM(post_launch_night_orders) AS total_night_orders,
        AVG(post_launch_night_orders) AS night_orders_per_assigned_user,
        SUM(post_launch_night_gmv) AS total_night_gmv,
        SUM(post_launch_night_net_gmv) AS total_night_net_gmv,
        SUM(post_launch_night_delivery_fee) AS total_delivery_fee,
        SUM(post_launch_night_cm_pre_refund) AS total_cm_pre_refund,
        SUM(post_launch_night_cm_refund_adj) AS total_cm_refund_adj
    FROM vw_experiment_itt
    GROUP BY experiment_group
),
pivoted AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_assigned_user END) AS fd_rate,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_assigned_user END) AS ctrl_rate
    FROM arm_stats
)
SELECT
    a.experiment_group,
    a.assigned_users,
    a.active_night_users,
    ROUND(100.0 * a.active_night_users / a.assigned_users, 4) AS night_conversion_pct,
    a.total_night_orders,
    ROUND(a.night_orders_per_assigned_user, 6) AS night_orders_per_assigned_user,
    ROUND(p.fd_rate - p.ctrl_rate, 6) AS abs_diff_fd_minus_ctrl,
    ROUND(100.0 * (p.fd_rate - p.ctrl_rate) / p.ctrl_rate, 4) AS pct_lift_fd_vs_ctrl,
    ROUND(a.total_night_gmv / a.assigned_users, 4) AS gmv_per_assigned_user,
    ROUND(a.total_delivery_fee / a.total_night_orders, 4) AS avg_delivery_fee_per_order,
    ROUND(a.total_cm_pre_refund / a.assigned_users, 4) AS cm_pre_refund_per_assigned_user,
    ROUND(a.total_cm_refund_adj / a.assigned_users, 4) AS cm_refund_adj_per_assigned_user
FROM arm_stats a
CROSS JOIN pivoted p
ORDER BY CASE a.experiment_group WHEN 'free_delivery' THEN 1 ELSE 2 END;
