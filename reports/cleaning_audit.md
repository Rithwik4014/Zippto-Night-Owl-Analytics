# Zippto Night Owl Analytics — Phase 2 Cleaning Audit Log

## 1. Row-Count Conservation & Pipeline Steps

| Step | Operation | Rows Before | Rows After | Delta | Notes |
|---:|---|---:|---:|---:|---|
| 1 | `load_raw_orders` | 340,249 | 340,249 | +0 | Loaded verified copy from data/raw/orders.csv (SHA-256 verified against manifest.json). |
| 2 | `normalize_city_names` | 340,249 | 340,249 | +0 | Mapped 13 raw spellings to 4 canonical cities; 102,359 rows standardized. |
| 3 | `convert_timestamps_to_ist` | 340,249 | 340,249 | +0 | Converted 102,224 UTC rows (legacy_pos/'Z') to IST; 0 parse errors; source_system vs 'Z' mismatches=0; exact 00:00:00=1, exact 04:00:00=0. |
| 4 | `deduplicate_by_order_id` | 340,249 | 336,547 | -3,702 | Retained 1 canonical row per order_id; logged all 7,404 rows across 3,702 duplicate groups (removed 3,702: {'format_or_spelling_only': 2569, 'exact_duplicate': 1133}; business_field_conflicts=0). |
| 5 | `remove_test_orders` | 336,547 | 335,647 | -900 | Removed 900 unique test/QA orders (917 raw rows incl. 17 test duplicates); exported to test_orders_removed.csv. |
| 6 | `split_cancelled_orders` | 335,647 | 326,986 | -8,661 | Separated 8,661 CANCELLED orders into cancelled_orders.csv. |
| 7 | `split_refund_rows` | 326,986 | 316,981 | -10,005 | Separated 10,005 REFUNDED adjustment rows into refunds.csv (attributed to parent delivered orders via base_order_id). |
| 8 | `enrich_and_reconcile_delivered` | 316,981 | 316,981 | +0 | Joined refunds (10,005 orders), rider costs, packaging cost (₹7.00), and fixed night-store cost (₹2,060,800.00 across 896 store-nights; allocated sum=₹2,060,800.00). |

### Row Conservation Check
- `delivered (316,981)` + `refunds (10,005)` + `cancelled (8,661)` + `test_removed (900)` + `duplicates_removed (3,702)` = **`340,249`** (raw = `340,249`, match = `True`)

## 2. Duplicate Audit Breakdown
- **Duplicated `order_id` groups:** `3,702` (all rows logged in `data/processed/duplicate_audit_log.csv`: `7,404` rows)
- **Duplicate rows removed:** `3,702`
- **Group types:** `{'format_or_spelling_only': 2569, 'exact_duplicate': 1133}`
- **Removed by `status`:** `{'DELIVERED': 3477, 'REFUNDED': 123, 'CANCELLED': 102}`
- **Removed by `is_test`:** `{'0': 3685, '1': 17}`
- **Removed by `source_system`:** `{'legacy_pos': 1857, 'app': 1845}`
- **Business field conflicts:** `0`
- **Canonical selection rule:** Prefer source_system=='app' (native IST), then canonical city_raw==city, then lowest raw_row_num

## 3. Timestamp & City Normalization
- **Raw rows stamped in UTC (`legacy_pos` / `'Z'`):** `102,224` (`source_system` vs `'Z'` mismatch: `0`)
- **Boundary checks:** exact `00:00:00 IST` = `1`, exact `04:00:00 IST` = `0`
- **Delivered IST date range:** `2026-08-03 06:00:31` to `2026-11-22 23:59:33`
- **Canonical cities:** `{'Bengaluru': 115003, 'Mumbai': 104103, 'Gurugram': 60956, 'Hyderabad': 60187}`

## 4. Delivered Orders Breakdown & Refund Attribution
- **All 16 weeks delivered (non-test, deduplicated):** `316,981`
  - Pre-launch day: `143,255` | Pre-launch night: `0`
  - Post-launch day: `144,383` | Post-launch night: `29,343`
- **Unique refunds linked via `base_order_id`:** `10,005`
  - Parent pre-launch: `4,328` | Parent post-launch day: `4,320` | Parent post-launch night: `1,357`
- **Refund sum check:** `refunds.refund_gmv` = `₹-3,374,553.45` vs `delivered_orders.refund_gmv` = `₹-3,374,553.45`
- **Margin delta check (`cm_pre_refund − cm_refund_adj`):** `₹742,401.76` vs `0.22 × |refunds|` = `₹742,401.76`

## 5. Fixed Night-Store Cost Reconciliation
- **Window:** `2026-09-28 to 2026-11-22` (56 nights × 16 night-enabled stores = `896` store-nights)
- **Active store-nights:** `896` | **Zero-order store-nights:** `0`
- **Total fixed night-store cost:** `₹2,060,800.00`
- **Sum of allocated cost on `delivered_orders`:** `₹2,060,800.00`
