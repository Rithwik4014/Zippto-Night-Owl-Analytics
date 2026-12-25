-- Q5: What is the on-time % (delivered_minutes <= promised_minutes) for night and day since launch?
SELECT
    period,
    COUNT(*) AS orders,
    SUM(is_on_time) AS on_time_orders,
    COUNT(*) - SUM(is_on_time) AS late_orders,
    ROUND(100.0 * SUM(is_on_time) / COUNT(*), 4) AS on_time_pct,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
    ROUND(AVG(delivered_minutes - promised_minutes), 2) AS avg_delay_min
FROM delivered_orders
WHERE is_post_launch = 1
GROUP BY period
ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END;
