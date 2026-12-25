-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
-- Also reports net AOV (after parent-attributed refunds) and avg discount/delivery fee for context.
SELECT
    period,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS aov_gross_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(AVG(net_gmv), 2) AS aov_net_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(gmv - discount), 2) AS avg_gmv_after_discount,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee
FROM delivered_orders
WHERE is_post_launch = 1
GROUP BY period
ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END;
