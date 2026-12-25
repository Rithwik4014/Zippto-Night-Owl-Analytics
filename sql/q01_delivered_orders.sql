-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- Scope: Deduplicated, non-test, DELIVERED orders from 2026-08-03 to 2026-11-22 IST.
SELECT
    COUNT(*) AS delivered_orders_all_16w,
    MIN(ist_date) AS min_date_ist,
    MAX(ist_date) AS max_date_ist,
    SUM(CASE WHEN is_post_launch = 0 THEN 1 ELSE 0 END) AS pre_launch_orders,
    SUM(CASE WHEN is_post_launch = 1 THEN 1 ELSE 0 END) AS post_launch_orders,
    SUM(CASE WHEN is_post_launch = 1 AND is_night = 1 THEN 1 ELSE 0 END) AS post_launch_night_orders,
    SUM(CASE WHEN is_post_launch = 1 AND is_night = 0 THEN 1 ELSE 0 END) AS post_launch_day_orders
FROM delivered_orders;
