-- Q6: Contribution margin per order for night and day orders since launch.
-- Follows cost_sheet.json:
--   Net revenue (pre-refund)     = 0.22 * (gmv - discount) + delivery_fee
--   Net revenue (refund-adj)     = 0.22 * (net_gmv - discount) + delivery_fee
--   Fixed night-store cost       = 896 store-nights * 2,300 = 2,060,800 INR (all night-enabled stores)
-- Reports pre-refund, refund-adjusted, and ex-store-cost CM for full transparency.
WITH fixed_store_total AS (
    SELECT
        COUNT(*) AS store_nights,
        SUM(fixed_store_cost) AS total_fixed_store_cost
    FROM store_nights
),
period_agg AS (
    SELECT
        period,
        COUNT(*) AS orders,
        SUM(gmv) AS gross_gmv,
        SUM(discount) AS total_discount,
        SUM(refund_gmv) AS refund_gmv_negative,
        SUM(net_gmv) AS net_gmv,
        SUM(delivery_fee) AS total_delivery_fee,
        SUM(gross_margin_pre_refund) AS gross_margin_pre_refund,
        SUM(net_revenue_pre_refund) AS net_revenue_pre_refund,
        SUM(gross_margin_refund_adj) AS gross_margin_refund_adj,
        SUM(net_revenue_refund_adj) AS net_revenue_refund_adj,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(store_night_cost_allocated) AS allocated_store_cost,
        SUM(cm_pre_refund_excl_store) AS total_cm_pre_refund_excl_store,
        SUM(cm_pre_refund) AS total_cm_pre_refund,
        SUM(cm_refund_adj_excl_store) AS total_cm_refund_adj_excl_store,
        SUM(cm_refund_adj) AS total_cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 1
    GROUP BY period
)
SELECT
    p.period,
    p.orders,
    ROUND(p.gross_gmv, 2) AS gross_gmv,
    ROUND(p.net_gmv, 2) AS net_gmv,
    ROUND(p.total_discount, 2) AS total_discount,
    ROUND(p.total_delivery_fee, 2) AS total_delivery_fee,
    ROUND(p.net_revenue_pre_refund, 2) AS net_revenue_pre_refund,
    ROUND(p.net_revenue_pre_refund / p.orders, 4) AS net_rev_per_order_pre_refund,
    ROUND(p.net_revenue_refund_adj, 2) AS net_revenue_refund_adj,
    ROUND(p.net_revenue_refund_adj / p.orders, 4) AS net_rev_per_order_refund_adj,
    ROUND(p.total_rider_cost / p.orders, 4) AS rider_cost_per_order,
    ROUND(p.total_packaging_cost / p.orders, 4) AS packaging_cost_per_order,
    ROUND(CASE WHEN p.period = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END, 2) AS fixed_store_cost_total,
    ROUND(p.allocated_store_cost, 2) AS allocated_store_cost_check,
    ROUND(CASE WHEN p.period = 'night' THEN f.total_fixed_store_cost / p.orders ELSE 0.0 END, 4) AS store_cost_per_order,
    ROUND(p.total_cm_pre_refund_excl_store / p.orders, 4) AS cm_per_order_pre_refund_excl_store,
    ROUND(p.total_cm_pre_refund, 2) AS total_cm_pre_refund,
    ROUND(p.total_cm_pre_refund / p.orders, 4) AS cm_per_order_pre_refund,
    ROUND(p.total_cm_refund_adj_excl_store / p.orders, 4) AS cm_per_order_refund_adj_excl_store,
    ROUND(p.total_cm_refund_adj, 2) AS total_cm_refund_adj,
    ROUND(p.total_cm_refund_adj / p.orders, 4) AS cm_per_order_refund_adj,
    ROUND((p.total_cm_refund_adj - p.total_cm_pre_refund) / p.orders, 4) AS refund_margin_impact_per_order,
    -- Conservative sensitivity (NOT primary cost_sheet formula): deduct 100% of refunded GMV from pre-refund CM.
    ROUND((p.total_cm_pre_refund + p.refund_gmv_negative) / p.orders, 4) AS sensitivity_cm_100pct_refund_loss_per_order
FROM period_agg p
CROSS JOIN fixed_store_total f
ORDER BY CASE p.period WHEN 'night' THEN 1 ELSE 2 END;
