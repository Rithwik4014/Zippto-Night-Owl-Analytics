-- Customer-level Intention-to-Treat (ITT) table covering ALL 42,000 assigned users.
-- Pre-aggregated CTEs avoid fan-out and double-counting.
WITH pre_launch AS (
    SELECT
        customer_id,
        COUNT(order_id) AS pre_orders,
        SUM(gmv) AS pre_gmv,
        SUM(net_gmv) AS pre_net_gmv,
        SUM(discount) AS pre_discount,
        SUM(delivery_fee) AS pre_delivery_fee,
        SUM(is_on_time) AS pre_on_time_orders,
        SUM(has_refund) AS pre_refunded_orders,
        SUM(cm_refund_adj_excl_store) AS pre_cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 0
    GROUP BY customer_id
),
post_night AS (
    SELECT
        customer_id,
        COUNT(order_id) AS night_orders,
        SUM(gmv) AS night_gmv,
        SUM(net_gmv) AS night_net_gmv,
        SUM(discount) AS night_discount,
        SUM(delivery_fee) AS night_delivery_fee,
        SUM(rider_cost) AS night_rider_cost,
        SUM(packaging_cost) AS night_packaging_cost,
        SUM(store_night_cost_allocated) AS night_store_cost_alloc,
        SUM(refund_gmv) AS night_refund_gmv,
        SUM(has_refund) AS night_refunded_orders,
        SUM(is_on_time) AS night_on_time_orders,
        SUM(CASE WHEN promo_code = 'NIGHT15' THEN 1 ELSE 0 END) AS night_promo_orders,
        SUM(cm_pre_refund_excl_store) AS night_cm_pre_refund_excl_store,
        SUM(cm_refund_adj_excl_store) AS night_cm_refund_adj_excl_store,
        SUM(cm_pre_refund) AS night_cm_pre_refund,
        SUM(cm_refund_adj) AS night_cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 1
      AND is_night = 1
    GROUP BY customer_id
),
post_day AS (
    SELECT
        customer_id,
        COUNT(order_id) AS post_day_orders,
        SUM(gmv) AS post_day_gmv,
        SUM(net_gmv) AS post_day_net_gmv,
        SUM(cm_refund_adj_excl_store) AS post_day_cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 1
      AND is_night = 0
    GROUP BY customer_id
)
SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date,
    CAST(julianday('2026-09-28') - julianday(c.signup_date) AS INTEGER) AS tenure_days_at_launch,
    COALESCE(pre.pre_orders, 0) AS pre_orders,
    COALESCE(pre.pre_gmv, 0.0) AS pre_gmv,
    COALESCE(pre.pre_net_gmv, 0.0) AS pre_net_gmv,
    COALESCE(pre.pre_discount, 0.0) AS pre_discount,
    COALESCE(pre.pre_delivery_fee, 0.0) AS pre_delivery_fee,
    COALESCE(pre.pre_on_time_orders, 0) AS pre_on_time_orders,
    COALESCE(pre.pre_refunded_orders, 0) AS pre_refunded_orders,
    COALESCE(pre.pre_cm_refund_adj, 0.0) AS pre_cm_refund_adj,
    CASE WHEN COALESCE(pn.night_orders, 0) > 0 THEN 1 ELSE 0 END AS night_converted,
    COALESCE(pn.night_orders, 0) AS night_orders,
    COALESCE(pn.night_gmv, 0.0) AS night_gmv,
    COALESCE(pn.night_net_gmv, 0.0) AS night_net_gmv,
    COALESCE(pn.night_discount, 0.0) AS night_discount,
    COALESCE(pn.night_delivery_fee, 0.0) AS night_delivery_fee,
    COALESCE(pn.night_rider_cost, 0.0) AS night_rider_cost,
    COALESCE(pn.night_packaging_cost, 0.0) AS night_packaging_cost,
    COALESCE(pn.night_store_cost_alloc, 0.0) AS night_store_cost_alloc,
    COALESCE(pn.night_refund_gmv, 0.0) AS night_refund_gmv,
    COALESCE(pn.night_refunded_orders, 0) AS night_refunded_orders,
    COALESCE(pn.night_on_time_orders, 0) AS night_on_time_orders,
    COALESCE(pn.night_promo_orders, 0) AS night_promo_orders,
    COALESCE(pn.night_cm_pre_refund_excl_store, 0.0) AS night_cm_pre_refund_excl_store,
    COALESCE(pn.night_cm_refund_adj_excl_store, 0.0) AS night_cm_refund_adj_excl_store,
    COALESCE(pn.night_cm_pre_refund, 0.0) AS night_cm_pre_refund,
    COALESCE(pn.night_cm_refund_adj, 0.0) AS night_cm_refund_adj,
    COALESCE(pd.post_day_orders, 0) AS post_day_orders,
    COALESCE(pd.post_day_gmv, 0.0) AS post_day_gmv,
    COALESCE(pd.post_day_net_gmv, 0.0) AS post_day_net_gmv,
    COALESCE(pd.post_day_cm_refund_adj, 0.0) AS post_day_cm_refund_adj,
    COALESCE(pn.night_orders, 0) + COALESCE(pd.post_day_orders, 0) AS post_total_orders,
    COALESCE(pn.night_gmv, 0.0) + COALESCE(pd.post_day_gmv, 0.0) AS post_total_gmv,
    COALESCE(pn.night_cm_refund_adj_excl_store, 0.0) + COALESCE(pd.post_day_cm_refund_adj, 0.0) AS post_total_cm_excl_store
FROM dim_experiment_assignment e
JOIN dim_customers c ON e.customer_id = c.customer_id
LEFT JOIN pre_launch pre ON e.customer_id = pre.customer_id
LEFT JOIN post_night pn ON e.customer_id = pn.customer_id
LEFT JOIN post_day pd ON e.customer_id = pd.customer_id;
