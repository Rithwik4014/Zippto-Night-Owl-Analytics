-- Q10: How many duplicate order rows did you remove?
-- Reports total removed plus breakdown by duplicate type, status, and is_test.
SELECT
    COUNT(DISTINCT order_id) AS duplicate_order_id_groups,
    SUM(CASE WHEN is_retained = 0 THEN 1 ELSE 0 END) AS duplicate_rows_removed,
    SUM(CASE WHEN is_retained = 0 AND dup_type = 'exact_duplicate' THEN 1 ELSE 0 END) AS exact_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND dup_type = 'format_or_spelling_only' THEN 1 ELSE 0 END) AS format_or_spelling_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND dup_type = 'business_field_conflict' THEN 1 ELSE 0 END) AS business_conflict_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND is_test = 0 THEN 1 ELSE 0 END) AS non_test_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND is_test = 1 THEN 1 ELSE 0 END) AS test_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND status = 'REFUNDED' THEN 1 ELSE 0 END) AS refunded_duplicates_removed,
    SUM(CASE WHEN is_retained = 0 AND status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_duplicates_removed
FROM duplicate_audit_log;
