-- Q3: What share of orders since launch are night orders (%)?
-- Night = 00:00 to 03:59:59 IST (ist_hour IN 0, 1, 2, 3). Since launch = >= 2026-09-28 00:00 IST.
SELECT
    COUNT(*) AS total_orders_post_launch,
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    SUM(CASE WHEN is_night = 0 THEN 1 ELSE 0 END) AS day_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct,
    ROUND(100.0 * SUM(CASE WHEN is_night = 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS day_share_pct
FROM delivered_orders
WHERE is_post_launch = 1;
