-- Order-level post-launch night orders joined to experiment group.
-- Supports AOV, delivery fee compliance, promo usage, refund, and on-time comparisons.
SELECT
    d.order_id,
    d.customer_id,
    e.experiment_group,
    d.city,
    d.store_id,
    d.ist_date,
    d.ist_hour,
    CAST((julianday(d.ist_date) - julianday('2026-08-03')) / 7 AS INTEGER) + 1 AS week_num,
    d.gmv,
    d.discount,
    d.delivery_fee,
    COALESCE(d.promo_code, 'NONE') AS promo_code,
    d.net_gmv,
    d.refund_gmv,
    d.has_refund,
    d.promised_minutes,
    d.delivered_minutes,
    d.is_on_time,
    d.cm_pre_refund_excl_store,
    d.cm_refund_adj_excl_store,
    d.cm_pre_refund,
    d.cm_refund_adj
FROM delivered_orders d
JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
WHERE d.is_post_launch = 1
  AND d.is_night = 1;
