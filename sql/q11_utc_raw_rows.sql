-- Q11: How many raw rows have timestamps stamped in UTC?
-- Reconciled across all 5 mutually exclusive partitions covering all 340,249 raw rows.
WITH all_raw_partitions AS (
    SELECT 'delivered_orders' AS partition_name, COUNT(*) AS rows, SUM(was_utc) AS utc_rows FROM delivered_orders
    UNION ALL
    SELECT 'refunds', COUNT(*), SUM(refund_was_utc) FROM refunds
    UNION ALL
    SELECT 'cancelled_orders', COUNT(*), SUM(was_utc) FROM cancelled_orders
    UNION ALL
    SELECT 'test_orders_removed', COUNT(*), SUM(was_utc) FROM test_orders_removed
    UNION ALL
    SELECT 'duplicates_removed', COUNT(*), SUM(was_utc) FROM duplicate_audit_log WHERE is_retained = 0
)
SELECT
    SUM(rows) AS total_raw_rows_reconciled,
    SUM(utc_rows) AS raw_rows_stamped_in_utc,
    SUM(rows) - SUM(utc_rows) AS raw_rows_stamped_in_ist,
    ROUND(100.0 * SUM(utc_rows) / SUM(rows), 4) AS utc_share_pct
FROM all_raw_partitions;
