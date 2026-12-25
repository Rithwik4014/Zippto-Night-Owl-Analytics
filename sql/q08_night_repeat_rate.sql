-- Q8: Night repeat rate: of customers with >=1 night order since launch, what % placed 2 or more?
WITH cust_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_post_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS unique_night_customers,
    SUM(CASE WHEN night_order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct,
    ROUND(AVG(night_order_count), 4) AS avg_night_orders_per_active_customer,
    MAX(night_order_count) AS max_night_orders_single_customer
FROM cust_night_orders;
