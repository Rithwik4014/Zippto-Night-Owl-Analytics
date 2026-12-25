-- Customer order-frequency distribution post-launch (night vs day).
WITH cust_counts AS (
    SELECT
        period,
        customer_id,
        COUNT(*) AS order_count,
        SUM(gmv) AS customer_gmv
    FROM delivered_orders
    WHERE is_post_launch = 1
    GROUP BY period, customer_id
),
bucketed AS (
    SELECT
        period,
        CASE
            WHEN order_count = 1 THEN '1'
            WHEN order_count = 2 THEN '2'
            WHEN order_count = 3 THEN '3'
            WHEN order_count = 4 THEN '4'
            WHEN order_count BETWEEN 5 AND 9 THEN '5-9'
            ELSE '10+'
        END AS freq_bucket,
        CASE
            WHEN order_count = 1 THEN 1
            WHEN order_count = 2 THEN 2
            WHEN order_count = 3 THEN 3
            WHEN order_count = 4 THEN 4
            WHEN order_count BETWEEN 5 AND 9 THEN 5
            ELSE 6
        END AS bucket_sort,
        order_count,
        customer_gmv
    FROM cust_counts
)
SELECT
    period,
    freq_bucket,
    COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY period), 2) AS customer_share_pct,
    SUM(order_count) AS orders,
    ROUND(100.0 * SUM(order_count) / SUM(SUM(order_count)) OVER (PARTITION BY period), 2) AS order_share_pct,
    ROUND(SUM(customer_gmv), 2) AS gross_gmv
FROM bucketed
GROUP BY period, freq_bucket, bucket_sort
ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END, bucket_sort;
