-- City × Period (Night vs Day) breakdown post-launch (2026-09-28 to 2026-11-22 IST).
WITH city_store_cost AS (
    SELECT city, SUM(fixed_store_cost) AS fixed_store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    d.city,
    d.period,
    COUNT(*) AS orders,
    COUNT(DISTINCT d.customer_id) AS unique_customers,
    ROUND(SUM(d.gmv), 2) AS gross_gmv,
    ROUND(-SUM(d.refund_gmv), 2) AS refunded_gmv_abs,
    ROUND(SUM(d.net_gmv), 2) AS net_gmv,
    ROUND(AVG(d.gmv), 2) AS aov_gross_gmv,
    ROUND(AVG(d.net_gmv), 2) AS aov_net_gmv,
    ROUND(AVG(d.discount), 2) AS avg_discount,
    ROUND(AVG(d.delivery_fee), 2) AS avg_delivery_fee,
    ROUND(100.0 * SUM(d.is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(100.0 * (-SUM(d.refund_gmv)) / SUM(d.gmv), 2) AS refund_rate_gmv_pct,
    ROUND(SUM(d.net_revenue_pre_refund) / COUNT(*), 2) AS net_rev_pre_refund_per_order,
    ROUND(SUM(d.net_revenue_refund_adj) / COUNT(*), 2) AS net_rev_refund_adj_per_order,
    ROUND(SUM(d.rider_cost) / COUNT(*), 2) AS rider_cost_per_order,
    ROUND(SUM(d.packaging_cost) / COUNT(*), 2) AS packaging_cost_per_order,
    ROUND(CASE WHEN d.period = 'night' THEN cs.fixed_store_cost ELSE 0.0 END, 2) AS fixed_store_cost_total,
    ROUND(SUM(d.store_night_cost_allocated) / COUNT(*), 2) AS store_cost_per_order,
    ROUND(SUM(d.cm_pre_refund_excl_store) / COUNT(*), 2) AS cm_pre_refund_excl_store_per_order,
    ROUND(SUM(d.cm_pre_refund), 2) AS total_cm_pre_refund,
    ROUND(SUM(d.cm_pre_refund) / COUNT(*), 2) AS cm_pre_refund_per_order,
    ROUND(SUM(d.cm_refund_adj_excl_store) / COUNT(*), 2) AS cm_refund_adj_excl_store_per_order,
    ROUND(SUM(d.cm_refund_adj), 2) AS total_cm_refund_adj,
    ROUND(SUM(d.cm_refund_adj) / COUNT(*), 2) AS cm_refund_adj_per_order
FROM delivered_orders d
JOIN city_store_cost cs ON d.city = cs.city
WHERE d.is_post_launch = 1
GROUP BY d.city, d.period
ORDER BY d.city, CASE d.period WHEN 'night' THEN 1 ELSE 2 END;
