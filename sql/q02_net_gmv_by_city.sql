-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
-- Refunds are attributed to the parent order's placement timestamp via base_order_id.
WITH city_gmv AS (
    SELECT
        d.city,
        COUNT(*) AS delivered_orders,
        SUM(d.gmv) AS gross_gmv,
        SUM(d.refund_gmv) AS refund_gmv_negative,
        SUM(d.net_gmv) AS net_gmv,
        SUM(d.discount) AS total_discount,
        SUM(CASE WHEN d.has_refund = 1 THEN 1 ELSE 0 END) AS refunded_orders
    FROM delivered_orders d
    WHERE d.is_post_launch = 1
    GROUP BY d.city
)
SELECT
    RANK() OVER (ORDER BY net_gmv DESC) AS city_rank,
    city,
    delivered_orders,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refund_gmv_negative, 2) AS refund_gmv_negative,
    ROUND(net_gmv, 2) AS net_gmv,
    ROUND(net_gmv * 100.0 / SUM(net_gmv) OVER (), 2) AS net_gmv_share_pct,
    ROUND(total_discount, 2) AS total_discount,
    refunded_orders
FROM city_gmv
ORDER BY city_rank;
