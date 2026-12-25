# Zippto Night Owl Analytics — Dataset Inventory & Inspection Report

**Dataset Path (Unmodified):** `1797833337810-zippto_night_owl_v1.1/`  
**Inspection Mode:** Read-only (no files modified, cleaned, or moved)

---

## 1. File Inventory

| File | Size (Bytes) | Format | Rows | Columns | Primary Key | Exact Duplicate Rows | Missing Values |
|---|---:|---|---:|---:|---|---:|---|
| `orders.csv` | 36,922,116 | CSV | 340,249 | 15 | `order_id` *(not unique raw: 336,547 unique)* | 1,133 *(3,702 duplicate `order_id` pairs)* | `promo_code`: 280,899 (82.56%); `delivered_minutes`: 18,921 (5.56%) |
| `customers.csv` | 1,172,579 | CSV | 42,000 | 3 | `customer_id` *(unique)* | 0 | None |
| `experiment_assignment.csv` | 1,260,629 | CSV | 42,000 | 3 | `customer_id` *(unique)* | 0 | None |
| `riders.csv` | 4,094 | CSV | 240 | 2 | `rider_id` *(unique)* | 0 | None |
| `stores.csv` | 628 | CSV | 28 | 3 | `store_id` *(unique)* | 0 | None |
| `cost_rider_by_hour.csv` | 208 | CSV | 24 | 2 | `hour` *(unique)* | 0 | None |
| `cost_sheet.json` | 324 | JSON | 4 keys | — | — | — | None |
| `questions.md` | 1,811 | Markdown | — | — | — | — | Documentation (12 business questions & definitions) |
| `README.md` | 810 | Markdown | — | — | — | — | Dataset README (v1.1) |

*(Note: No whitespace-only strings or literal `"NA"`/`"null"`/`"None"`/`"NaN"` placeholder strings were found in any CSV column.)*

---

## 2. Schema, Data Types & Domain Summary

### `orders.csv` (340,249 rows × 15 cols)

| Column | Observed Type | Empty / Null | Unique (Non-empty) | Values / Range Summary |
|---|---|---:|---:|---|
| `order_id` | string | 0 | 336,547 | `O\d{7}` (orders), `O\d{7}-R` (refunds), `T\d{7}` (test orders) |
| `customer_id` | string | 0 | 40,403 | `C000000`–`C041999` + 1 QA ID: `C_TEST_QA` (917 rows) |
| `store_id` | string | 0 | 28 | Matches `stores.csv` (`SBEN00`–`SHYD06`) |
| `rider_id` | string | 0 | 240 | Matches `riders.csv` (`RBEN000`–`RHYD059`) |
| `city` | string | 0 | 13 | 13 raw variants across 4 cities (case, trailing spaces, legacy names, abbreviations) |
| `created_at` | string (mixed TZ) | 0 | 333,070 | `YYYY-MM-DD HH:MM:SS` (`app`, IST) and `YYYY-MM-DDTHH:MM:SSZ` (`legacy_pos`, UTC) |
| `source_system` | categorical | 0 | 2 | `app`: 238,025 (69.96%); `legacy_pos`: 102,224 (30.04%) |
| `status` | categorical | 0 | 3 | `DELIVERED`: 321,328; `REFUNDED`: 10,128; `CANCELLED`: 8,793 |
| `gmv` | float | 0 | 105,242 | `DELIVERED`: 1.00 to 4,088.40 (mean 565.15, median 510.32); `CANCELLED`: 1.00 to 3,243.64 (mean 557.71); `REFUNDED`: -3,166.67 to -24.55 (mean -337.16) |
| `discount` | float | 0 | 5,120 | 0.00 to 75.00; always 0.00 on `REFUNDED` rows |
| `delivery_fee` | float | 0 | 3 | `{0.0, 15.0, 25.0}`; always 0.00 on `REFUNDED` rows |
| `promo_code` | categorical | 280,899 (82.56%) | 2 | `SAVE15`: 53,726; `NIGHT15`: 5,624; empty: 280,899 (100% aligned with `discount > 0`) |
| `promised_minutes` | integer | 0 | 2 | `{10, 15}` |
| `delivered_minutes` | float | 18,921 (5.56%) | 24 | Null for all `CANCELLED` (8,793) and `REFUNDED` (10,128); `DELIVERED`: 4.0 to 27.0 (median 9.0, mean 9.44) |
| `is_test` | boolean string | 0 | 2 | `False`: 339,332; `True`: 917 |

### `customers.csv` (42,000 rows × 3 cols)
- `customer_id`: unique `C000000`–`C041999` (42,000)
- `city`: clean 4 values — Bengaluru (14,374), Mumbai (12,641), Gurugram (7,527), Hyderabad (7,458)
- `signup_date`: `2025-06-30` to `2026-08-03` (400 unique dates)

### `experiment_assignment.csv` (42,000 rows × 3 cols)
- `customer_id`: unique, 100% identical key set to `customers.csv`
- `experiment_group`: `free_delivery` (21,098) vs `control` (20,902)
- `assigned_at`: single constant value `2026-09-28`

### `stores.csv` (28 rows × 3 cols)
- `store_id`: unique (28)
- `city` × `night_enabled`: 4 `True` + 3 `False` per city (16 night-enabled stores total, 12 day-only stores)

### `riders.csv` (240 rows × 2 cols)
- `rider_id`: unique (240), 60 riders per city

### `cost_rider_by_hour.csv` (24 rows × 2 cols)
- `hour`: 0 through 23 (all 24 hours present)
- `rider_cost_per_order`: `₹58.0` (hours 0–3), `₹42.0` (hours 4–5, 22–23), `₹34.0` (hours 6–21)

### `cost_sheet.json`
- `gross_margin_on_goods`: `0.22`
- `packaging_cost_per_order`: `7.0`
- `night_store_cost_per_store_per_night_inr`: `2300.0`
- `notes`: `"Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."`

---

## 3. Relationships (Entity-Relationship Diagram)

```mermaid
erDiagram
    CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : "customer_id (1:1, exact match)"
    CUSTOMERS ||--o{ ORDERS : "customer_id (1,598 customers have 0 orders; 917 test rows use C_TEST_QA)"
    STORES ||--o{ ORDERS : "store_id (0 missing)"
    RIDERS ||--o{ ORDERS : "rider_id (0 missing)"
    COST_RIDER_BY_HOUR ||--o{ ORDERS : "hour (derived in IST)"
    ORDERS ||--o| ORDERS : "refund order_id (-R) -> base order_id"
```

- **City consistency:** After normalizing the 13 raw `orders.city` spellings, there are **0** city mismatches between `orders` and `stores`, `riders`, or `customers`.
- **Refund linkage:** All 10,128 `REFUNDED` rows (10,005 unique `order_id`s after deduplicating 123 refund duplicates) end in `-R`. Zero non-refund rows end in `-R`. All 10,005 unique base IDs match a `DELIVERED`, non-test parent order (`is_test = False`).
  - Partial refunds (`|gmv_refund| < gmv_parent`): 9,939
  - Full refunds (`|gmv_refund| ≈ gmv_parent`): 66
  - Over-refunds (`|gmv_refund| > gmv_parent`): 0
  - Refund timestamp before parent timestamp (in IST): 0
  - Refund `source_system` differs from parent `source_system`: 4,202
- **Customers vs Orders:** 1,598 of the 42,000 customers have zero rows in `orders.csv` (important denominator detail for experiment analysis).
- **Orders before signup:** 0 rows placed prior to `customers.signup_date`.

---

## 4. Date Ranges & Coverage (IST vs UTC)

- **`legacy_pos` (UTC, 102,224 rows):** `2026-08-03 00:30:34Z` to `2026-11-22 23:33:47Z` → in IST: `2026-08-03 06:00:34` to `2026-11-23 05:03:47`.
- **`app` (IST, 238,025 rows):** `2026-08-03 06:00:31` to `2026-11-23 04:49:10`.
- **Combined IST range (all raw rows):** `2026-08-03 06:00:31` to `2026-11-23 05:03:47` (111.96 days).
- **Non-test `DELIVERED` IST range:** `2026-08-03 06:00:31` (Mon, Week 1) to `2026-11-22 23:59:33` (Sun, Week 16) — exactly **16 full weeks (112 days)**.
- **2026-11-23 IST spillover:** All 36 rows timestamped on `2026-11-23` (hours 00–05 IST) are `REFUNDED` rows (`app`: 23, `legacy_pos`: 13). There are **0** `DELIVERED` non-test orders on `2026-11-23`.
- **Post-launch window (`>= 2026-09-28 00:00:00 IST`):** `2026-09-28` (Mon, Week 9) to `2026-11-22` (Sun, Week 16) = **56 nights** across **16 night-enabled stores** = **896 store-nights**. All 896 store-nights have ≥1 delivered non-test night order.

---

## 5. Data Quality Issues Identified (No Cleaning Applied Yet)

1. **Duplicate `order_id` records (3,702 extra rows; every duplicate group has size 2):**
   - `1,133` pairs are 100% exact duplicates across all 15 columns.
   - `2,569` pairs differ only in representation:
     - `created_at` + `source_system`: `1,547` pairs (identical once converted to IST; **0** pairs have differing IST timestamps)
     - `city` spelling/casing/whitespace: `1,794` pairs (overlaps with the 1,547 above)
   - Extra rows by status: `DELIVERED` = 3,477, `REFUNDED` = 123, `CANCELLED` = 102.
   - Extra rows by `is_test`: `False` = 3,685, `True` = 17.
   - Extra rows by `source_system`: `app` = 2,615, `legacy_pos` = 1,087.

2. **Mixed timezones & timestamp formats (`102,224` raw UTC rows):**
   - Exact 1:1 match between `source_system == 'legacy_pos'` and trailing `'Z'` ISO format (`YYYY-MM-DDTHH:MM:SSZ`).
   - All `238,025` `app` rows use space-separated naive IST format (`YYYY-MM-DD HH:MM:SS`).
   - Zero parse errors. Failing to convert UTC → IST shifts 10,206 night-hour rows out of 00:00–03:59 IST (and moves `legacy_pos` evening orders from 18:00–23:59 UTC into 00:00–05:29 IST).

3. **Inconsistent `city` spellings (13 distinct raw values → 4 canonical cities):**
   - Bengaluru: `'Bengaluru'` (80,300), `'bengaluru '` (11,624), `'Bangalore'` (11,578), `'BLR'` (11,501)
   - Mumbai: `'Mumbai'` (72,839), `'Bombay'` (15,687), `'mumbai'` (15,577)
   - Gurugram: `'Gurugram'` (42,640), `'Gurgaon'` (9,228), `'gurugram'` (9,088)
   - Hyderabad: `'Hyderabad'` (42,111), `'hyderabad '` (9,041), `'Hyd'` (9,035)

4. **Test / QA orders (`917` raw rows; `900` unique `order_id`s):**
   - Flagged `is_test == True`, `customer_id == 'C_TEST_QA'` (absent from `customers.csv` and `experiment_assignment.csv`), `order_id` prefix `'T'`, and synthetic `gmv == 1.0`.
   - Status: `DELIVERED` = 886, `CANCELLED` = 31 (0 `REFUNDED`).
   - Cause all `163` instances of `discount > gmv` (`SAVE15`: 155, `NIGHT15`: 8) and all `886` instances of `DELIVERED` `gmv < 50`.
   - Non-test rows have **0** unusual `order_id`s, **0** unusual `customer_id`s, and **0** `gmv < 50`.

5. **Refund row timestamps vs parent order timestamps (critical attribution edge case):**
   - All `1,473` pre-launch night-hour rows (`00:00–03:59 IST` before `2026-09-28`) are `REFUNDED` rows.
   - All `1,267` night-hour rows on `night_enabled == False` stores are `REFUNDED` rows.
   - All `36` rows on `2026-11-23 IST` are `REFUNDED` rows.
   - **Implication to confirm before cleaning:** Refund rows reflect the *refund event timestamp*, not the original order placement timestamp. Attributing refunds by parent `order_id` placement time vs refund row timestamp will change night vs day and pre- vs post-launch refund attribution.

6. **Duplicate `source_system` discrepancy across parent/refund:**
   - `4,202` unique refund rows have a different `source_system` than their parent order (no issue once both are converted to IST, since IST timestamps are valid and refund never precedes parent).

7. **Missing values (`orders.csv` only):**
   - `promo_code`: empty on 280,899 rows (expected when `discount == 0` and on all `REFUNDED` rows; 0 inconsistencies between `discount > 0` and non-empty `promo_code`).
   - `delivered_minutes`: empty on all 8,793 `CANCELLED` and 10,128 `REFUNDED` rows (0 missing on `DELIVERED` rows).

8. **Order status filtering & cost scope:**
   - `CANCELLED` rows total 8,793 raw (8,762 non-test).
   - `REFUNDED` rows represent negative `gmv` adjustments to `DELIVERED` orders rather than separate orders.
   - `2026-11-23` has no delivered orders, confirming the 56-night window (`2026-09-28` to `2026-11-22`) is exact for Week 9–16 deliveries.
