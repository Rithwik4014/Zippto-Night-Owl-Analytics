-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
-- Refunds are attributed to the parent order's placement timestamp via base_order_id.
SELECT
    period,
    COUNT(*) AS delivered_orders,
    SUM(has_refund) AS refunded_orders,
    ROUND(100.0 * SUM(has_refund) / COUNT(*), 4) AS refunded_order_rate_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(-SUM(refund_gmv), 2) AS refunded_gmv_abs,
    ROUND(100.0 * (-SUM(refund_gmv)) / SUM(gmv), 4) AS refund_rate_gmv_pct
FROM delivered_orders
WHERE is_post_launch = 1
GROUP BY period
ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END;
