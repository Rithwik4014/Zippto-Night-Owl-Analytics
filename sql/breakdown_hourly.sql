-- Hour-wise (00-23 IST) performance breakdown post-launch (2026-09-28 to 2026-11-22 IST).
-- Left-joins dim_cost_rider_by_hour so closed hours (04:00-05:59 IST) appear explicitly with 0 orders.
SELECT
    rc.hour AS ist_hour,
    CASE WHEN rc.hour IN (0, 1, 2, 3) THEN 'night' ELSE 'day' END AS period,
    COUNT(d.order_id) AS orders,
    ROUND(COALESCE(SUM(d.gmv), 0.0), 2) AS gross_gmv,
    ROUND(COALESCE(-SUM(d.refund_gmv), 0.0), 2) AS refunded_gmv_abs,
    ROUND(COALESCE(SUM(d.net_gmv), 0.0), 2) AS net_gmv,
    ROUND(AVG(d.gmv), 2) AS aov_gross_gmv,
    ROUND(AVG(d.discount), 2) AS avg_discount,
    ROUND(AVG(d.delivery_fee), 2) AS avg_delivery_fee,
    ROUND(CASE WHEN COUNT(d.order_id) > 0 THEN 100.0 * SUM(d.is_on_time) / COUNT(d.order_id) END, 2) AS on_time_pct,
    ROUND(CASE WHEN SUM(d.gmv) > 0 THEN 100.0 * (-SUM(d.refund_gmv)) / SUM(d.gmv) END, 2) AS refund_rate_gmv_pct,
    rc.rider_cost_per_order AS rider_cost_per_order,
    ROUND(AVG(d.packaging_cost), 2) AS packaging_cost_per_order,
    ROUND(COALESCE(AVG(d.store_night_cost_allocated), 0.0), 2) AS store_cost_per_order,
    ROUND(CASE WHEN COUNT(d.order_id) > 0 THEN SUM(d.cm_pre_refund_excl_store) / COUNT(d.order_id) END, 2) AS cm_pre_refund_excl_store_per_order,
    ROUND(COALESCE(SUM(d.cm_pre_refund), 0.0), 2) AS total_cm_pre_refund,
    ROUND(CASE WHEN COUNT(d.order_id) > 0 THEN SUM(d.cm_pre_refund) / COUNT(d.order_id) END, 2) AS cm_pre_refund_per_order,
    ROUND(COALESCE(SUM(d.cm_refund_adj), 0.0), 2) AS total_cm_refund_adj,
    ROUND(CASE WHEN COUNT(d.order_id) > 0 THEN SUM(d.cm_refund_adj) / COUNT(d.order_id) END, 2) AS cm_refund_adj_per_order
FROM dim_cost_rider_by_hour rc
LEFT JOIN delivered_orders d
    ON rc.hour = d.ist_hour
   AND d.is_post_launch = 1
GROUP BY rc.hour, rc.rider_cost_per_order
ORDER BY rc.hour;
