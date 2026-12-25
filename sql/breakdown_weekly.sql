-- Weekly breakdown across all 16 weeks (Weeks 1-16; Week 1 starts Mon 2026-08-03 IST; Night launch = Week 9, 2026-09-28).
WITH dated AS (
    SELECT
        *,
        CAST((julianday(ist_date) - julianday('2026-08-03')) / 7 AS INTEGER) + 1 AS week_num
    FROM delivered_orders
)
SELECT
    week_num,
    MIN(ist_date) AS week_start_date,
    MAX(ist_date) AS week_end_date,
    period,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(-SUM(refund_gmv), 2) AS refunded_gmv_abs,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(AVG(gmv), 2) AS aov_gross_gmv,
    ROUND(100.0 * SUM(is_on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(100.0 * (-SUM(refund_gmv)) / SUM(gmv), 2) AS refund_rate_gmv_pct,
    ROUND(SUM(store_night_cost_allocated), 2) AS allocated_store_cost,
    ROUND(SUM(cm_pre_refund_excl_store) / COUNT(*), 2) AS cm_pre_refund_excl_store_per_order,
    ROUND(SUM(cm_pre_refund), 2) AS total_cm_pre_refund,
    ROUND(SUM(cm_pre_refund) / COUNT(*), 2) AS cm_pre_refund_per_order,
    ROUND(SUM(cm_refund_adj), 2) AS total_cm_refund_adj,
    ROUND(SUM(cm_refund_adj) / COUNT(*), 2) AS cm_refund_adj_per_order
FROM dated
GROUP BY week_num, period
ORDER BY week_num, CASE period WHEN 'night' THEN 1 ELSE 2 END;
