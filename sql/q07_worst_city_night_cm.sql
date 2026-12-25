-- Q7: Which city has the most negative contribution margin per night order?
-- Includes all 56-night fixed store costs per city (4 night-enabled stores * 56 nights * 2,300 = 515,200/city).
WITH city_store_cost AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(fixed_store_cost) AS total_fixed_store_cost
    FROM store_nights
    GROUP BY city
),
city_night AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS total_discount,
        SUM(delivery_fee) AS total_delivery_fee,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(store_night_cost_allocated) AS allocated_store_cost,
        SUM(net_revenue_pre_refund) AS net_revenue_pre_refund,
        SUM(net_revenue_refund_adj) AS net_revenue_refund_adj,
        SUM(cm_pre_refund_excl_store) AS cm_pre_refund_excl_store,
        SUM(cm_pre_refund) AS cm_pre_refund,
        SUM(cm_refund_adj_excl_store) AS cm_refund_adj_excl_store,
        SUM(cm_refund_adj) AS cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 1
      AND is_night = 1
    GROUP BY city
)
SELECT
    RANK() OVER (ORDER BY cn.cm_refund_adj / cn.night_orders ASC) AS worst_cm_rank_refund_adj,
    cn.city,
    cn.night_orders,
    cs.store_nights,
    ROUND(cn.gross_gmv / cn.night_orders, 2) AS aov_gross_gmv,
    ROUND(cn.total_delivery_fee / cn.night_orders, 2) AS avg_delivery_fee,
    ROUND(cn.net_revenue_pre_refund / cn.night_orders, 2) AS net_rev_per_order_pre_refund,
    ROUND(cn.net_revenue_refund_adj / cn.night_orders, 2) AS net_rev_per_order_refund_adj,
    ROUND(cn.total_rider_cost / cn.night_orders, 2) AS rider_cost_per_order,
    ROUND(cn.total_packaging_cost / cn.night_orders, 2) AS packaging_cost_per_order,
    ROUND(cs.total_fixed_store_cost, 2) AS fixed_store_cost_total,
    ROUND(cs.total_fixed_store_cost / cn.night_orders, 2) AS store_cost_per_order,
    ROUND(cn.cm_pre_refund_excl_store / cn.night_orders, 2) AS cm_pre_refund_excl_store_per_order,
    ROUND(cn.cm_pre_refund, 2) AS total_cm_pre_refund,
    ROUND(cn.cm_pre_refund / cn.night_orders, 2) AS cm_pre_refund_per_order,
    ROUND(cn.cm_refund_adj, 2) AS total_cm_refund_adj,
    ROUND(cn.cm_refund_adj / cn.night_orders, 2) AS cm_refund_adj_per_order
FROM city_night cn
JOIN city_store_cost cs ON cn.city = cs.city
ORDER BY cm_refund_adj_per_order ASC;
