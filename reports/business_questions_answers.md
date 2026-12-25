# Zippto Night Owl Analytics — Business Questions Answers (Phase 3)

**Source Database:** `data/processed/zippto_night_owl.db` (read-only SQLite URI mode)  
**All 12 standalone SQL queries:** [`sql/`](../sql/) | **Exported CSVs:** [`reports/analysis/`](analysis/)

## Definitions, Formulas & Assumptions

- **Night:** Orders placed between `00:00:00` and `03:59:59 IST` (`ist_hour IN (0, 1, 2, 3)`). Everything else is **day**.
- **Since launch (post-launch window):** `2026-09-28 00:00:00 IST` through `2026-11-22 23:59:59 IST` (**56 nights** × **16 night-enabled stores** = **896 store-nights**; total fixed night-store cost = `896 × ₹2,300 = ₹20,60,800.00`).
- **Cleaned data scope:** Deduplicated by `order_id` after city normalization and UTC→IST conversion; test/QA orders (`is_test = True`, `C_TEST_QA`) removed; `DELIVERED` orders only for order KPIs.
- **Refund attribution:** Negative refund rows (`-R`) are linked 1:1 to parent `DELIVERED` orders via `base_order_id`, preserving `refund_event_at_ist` separately. Refunds are attributed to the **parent order's** placement timestamp and period (no double-counting).
- **Cost parameters (`cost_sheet.json`):** `gross_margin_on_goods = 0.22`, `packaging_cost_per_order = ₹7.00`, `night_store_cost_per_store_per_night_inr = ₹2,300.00`.
- **Rider costs (`cost_rider_by_hour.csv`):** `₹58/order` (00–03 IST), `₹42/order` (04–05 & 22–23 IST), `₹34/order` (06–21 IST).
- **Unit economics formulas:**
  - `net_gmv = gmv + refund_gmv` *(where `refund_gmv <= 0`)*
  - `net_revenue_pre_refund = 0.22 × (gmv − discount) + delivery_fee`
  - `cm_pre_refund = net_revenue_pre_refund − rider_cost − packaging_cost − store_night_cost_allocated`
  - `net_revenue_refund_adj = 0.22 × (net_gmv − discount) + delivery_fee`
  - `cm_refund_adj = net_revenue_refund_adj − rider_cost − packaging_cost − store_night_cost_allocated`
  - *Note:* `cm_pre_refund − cm_refund_adj == 0.22 × |refund_gmv|`. A conservative 100%-refund-GMV-loss sensitivity column is also reported in Q6 solely as a stress test.
- **Experiment (Q12):** Intention-to-treat (ITT) denominator includes **all 42,000** assigned users in `experiment_assignment.csv`, including users with zero orders. *(Formal hypothesis tests, confidence intervals, SRM checks, and causal profitability belong to Phase 4.)*

---

## Executive Summary Table (All 12 Answers)

| # | Question | Headline Answer | SQL File |
|---:|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** (143,255 pre-launch; 173,726 post-launch) | `sql/q01_delivered_orders.sql` |
| 2 | Net GMV by city since launch (ranked) | 1. **Bengaluru** ₹32,123,771.74 · 2. **Mumbai** ₹29,164,027.49 · 3. **Gurugram** ₹17,017,372.66 · 4. **Hyderabad** ₹16,815,852.52 | `sql/q02_net_gmv_by_city.sql` |
| 3 | Night share of orders since launch | **16.89%** (29,343 / 173,726) | `sql/q03_night_order_share.sql` |
| 4 | AOV (gross GMV), night vs day since launch | Night: **₹475.08** · Day: **₹575.30** | `sql/q04_aov_night_vs_day.sql` |
| 5 | On-time %, night vs day since launch | Night: **80.31%** · Day: **66.58%** | `sql/q05_on_time_pct.sql` |
| 6 | Contribution margin / order, night vs day | Night: **₹-24.36** refund-adj (**₹-21.52** pre-refund) · Day: **₹94.88** refund-adj (**₹97.17** pre-refund) | `sql/q06_contribution_margin.sql` |
| 7 | Most negative CM / night order city | **Hyderabad** (**₹-54.67**/order refund-adj; **₹-52.14** pre-refund) | `sql/q07_worst_city_night_cm.sql` |
| 8 | Night repeat rate (2+ orders since launch) | **85.72%** (7,687 / 8,968 active night customers) | `sql/q08_night_repeat_rate.sql` |
| 9 | Refund rate (refunded GMV % of GMV), night vs day | Night: **2.72%** · Day: **1.81%** | `sql/q09_refund_rate.sql` |
| 10 | Duplicate order rows removed | **3,702** (1,133 exact + 2,569 format/spelling-only; 0 conflicts) | `sql/q10_duplicates_removed.sql` |
| 11 | Raw rows stamped in UTC | **102,224** (30.04% of 340,249 raw rows) | `sql/q11_utc_raw_rows.sql` |
| 12 | Experiment: night orders / assigned user & % lift | Free delivery: **0.7467** · Control: **0.6501** · Lift: **+14.86%** | `sql/q12_experiment_lift.sql` |

---

## Detailed Results & Business Implications

### Q1. Delivered Orders After Cleaning (All 16 Weeks)
| delivered_orders_all_16w | min_date_ist | max_date_ist | pre_launch_orders | post_launch_orders | post_launch_night_orders | post_launch_day_orders |
| --- | --- | --- | --- | --- | --- | --- |
| 316,981 | 2026-08-03 | 2026-11-22 | 143,255 | 173,726 | 29,343 | 144,383 |
- **SQL Logic:** Counts rows in `delivered_orders` (deduplicated, non-test, `status = 'DELIVERED'`).
- **Implication:** Full 16-week span runs `2026-08-03` to `2026-11-22` IST, split evenly between pre-launch Weeks 1–8 (`143,255`) and post-launch Weeks 9–16 (`173,726`).

### Q2. Net GMV by City Since Launch (Ranked)
| city_rank | city | delivered_orders | gross_gmv | refund_gmv_negative | net_gmv | net_gmv_share_pct | total_discount | refunded_orders |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bengaluru | 58,749 | 32,768,928.7 | -645,156.96 | 32,123,771.74 | 33.77 | 677,725.79 | 1,918 |
| 2 | Mumbai | 53,326 | 29,750,190 | -586,162.51 | 29,164,027.49 | 30.66 | 612,236.89 | 1,780 |
| 3 | Gurugram | 31,009 | 17,351,666.92 | -334,294.26 | 17,017,372.66 | 17.89 | 363,302.5 | 1,003 |
| 4 | Hyderabad | 30,642 | 17,133,019.82 | -317,167.3 | 16,815,852.52 | 17.68 | 357,920.58 | 976 |
- **SQL Logic:** Aggregates `net_gmv = gmv + refund_gmv` for `is_post_launch = 1` grouped by normalized `city`, ranked descending with `RANK() OVER (...)`.
- **Implication:** Bengaluru and Mumbai dominate scale, generating 64.43% of post-launch net GMV combined.

### Q3. Share of Orders Since Launch That Are Night Orders (%)
| total_orders_post_launch | night_orders | day_orders | night_share_pct | day_share_pct |
| --- | --- | --- | --- | --- |
| 173,726 | 29,343 | 144,383 | 16.8904 | 83.1096 |
- **SQL Logic:** Percentage of post-launch `delivered_orders` with `ist_hour IN (0, 1, 2, 3)`.
- **Implication:** Night Owl captures **16.89%** of post-launch order volume during a 4-hour window (16.7% of daily clock hours), operating from only 16 of 28 stores.

### Q4. Average Order Value (GMV): Night vs Day Since Launch
| period | orders | gross_gmv | aov_gross_gmv | net_gmv | aov_net_gmv | avg_discount | avg_gmv_after_discount | avg_delivery_fee |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 13,940,154.26 | 475.08 | 13,561,155.98 | 462.16 | 10.84 | 464.24 | 11.58 |
| day | 144,383 | 83,063,651.18 | 575.3 | 81,559,868.43 | 564.89 | 11.73 | 563.57 | 15 |
- **SQL Logic:** Computes mean gross GMV (`AVG(gmv)`), net GMV (`AVG(net_gmv)`), discount, and delivery fee by `period`.
- **Implication:** Night gross AOV (`₹475.08`) is **₹-100.22** vs day (`₹575.30`), while average discount is ₹10.84 vs ₹11.73.

### Q5. On-Time Delivery %: Night vs Day Since Launch
| period | orders | on_time_orders | late_orders | on_time_pct | avg_promised_min | avg_delivered_min | avg_delay_min |
| --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 23,566 | 5,777 | 80.3122 | 15 | 12.51 | -2.49 |
| day | 144,383 | 96,136 | 48,247 | 66.584 | 10 | 9.12 | -0.88 |
- **SQL Logic:** Percentage of post-launch delivered orders where `delivered_minutes <= promised_minutes`.
- **Implication:** Night promises average 15.00 min vs 10.00 min day, yet on-time rate is **80.31%** (night) vs **66.58%** (day) — a **+13.73 pp** gap.

### Q6. Contribution Margin per Order: Night vs Day Since Launch
| period | orders | gross_gmv | net_gmv | total_discount | total_delivery_fee | net_revenue_pre_refund | net_rev_per_order_pre_refund | net_revenue_refund_adj | net_rev_per_order_refund_adj | rider_cost_per_order | packaging_cost_per_order | fixed_store_cost_total | allocated_store_cost_check | store_cost_per_order | cm_per_order_pre_refund_excl_store | total_cm_pre_refund | cm_per_order_pre_refund | cm_per_order_refund_adj_excl_store | total_cm_refund_adj | cm_per_order_refund_adj | refund_margin_impact_per_order | sensitivity_cm_100pct_refund_loss_per_order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 13,940,154.26 | 13,561,155.98 | 318,078.94 | 339,725 | 3,336,581.57 | 113.7096 | 3,253,201.95 | 110.8681 | 58 | 7 | 2,060,800 | 2,060,800 | 70.2314 | 48.7096 | -631,513.43 | -21.5218 | 45.8681 | -714,893.05 | -24.3633 | -2.8416 | -34.4379 |
| day | 144,383 | 83,063,651.18 | 81,559,868.43 | 1,693,106.82 | 2,165,745 | 20,067,264.76 | 138.9863 | 19,736,432.55 | 136.695 | 34.8121 | 7 | 0 | 0 | 0 | 97.1743 | 14,030,313.76 | 97.1743 | 94.8829 | 13,699,481.55 | 94.8829 | -2.2914 | 86.759 |
- **SQL Logic:** Applies `cost_sheet.json` and `cost_rider_by_hour.csv` definitions plus full `₹20,60,800.00` fixed night-store cost (896 store-nights).
- **Implication:** Night Owl **loses money** on both bases — **₹-24.36/order** refund-adjusted (**₹-714,893.05** total over 8 weeks) and **₹-21.52/order** pre-refund — driven by the `₹70.23/order` fixed night-store burden plus higher rider cost (`₹58.00` vs `₹34.81`). Even excluding fixed store costs, night variable CM is `₹45.87/order` (vs day `₹94.88/order`).

### Q7. City With Most Negative Contribution Margin per Night Order
| worst_cm_rank_refund_adj | city | night_orders | store_nights | aov_gross_gmv | avg_delivery_fee | net_rev_per_order_pre_refund | net_rev_per_order_refund_adj | rider_cost_per_order | packaging_cost_per_order | fixed_store_cost_total | store_cost_per_order | cm_pre_refund_excl_store_per_order | total_cm_pre_refund | cm_pre_refund_per_order | total_cm_refund_adj | cm_refund_adj_per_order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Hyderabad | 5,061 | 224 | 478.21 | 11.89 | 114.65 | 112.12 | 58 | 7 | 515,200 | 101.8 | 49.65 | -263,896.17 | -52.14 | -276,700.42 | -54.67 |
| 2 | Gurugram | 5,239 | 224 | 471.39 | 11.38 | 112.68 | 109.85 | 58 | 7 | 515,200 | 98.34 | 47.68 | -265,379.95 | -50.65 | -280,221.9 | -53.49 |
| 3 | Mumbai | 8,973 | 224 | 472.94 | 11.33 | 113.01 | 110.08 | 58 | 7 | 515,200 | 57.42 | 48.01 | -84,421.58 | -9.41 | -110,717.87 | -12.34 |
| 4 | Bengaluru | 10,070 | 224 | 477.32 | 11.75 | 114.39 | 111.47 | 58 | 7 | 515,200 | 51.16 | 49.39 | -17,815.72 | -1.77 | -47,252.86 | -4.69 |
- **SQL Logic:** Aggregates post-launch night orders per city and pairs with each city's fixed store-night cost (`4 stores × 56 nights × ₹2,300 = ₹5,15,200/city`).
- **Implication:** **Hyderabad** has the worst unit economics at **₹-54.67/night order** (₹-276,700.42 total loss), vs **Bengaluru** at **₹-4.69/night order** — primarily because lower night order density inflates fixed store cost per order to `₹101.80` (vs `₹51.16` in Bengaluru).

### Q8. Night Repeat Rate Since Launch
| unique_night_customers | one_time_customers | repeat_customers_2plus | night_repeat_rate_pct | avg_night_orders_per_active_customer | max_night_orders_single_customer |
| --- | --- | --- | --- | --- | --- |
| 8,968 | 1,281 | 7,687 | 85.7159 | 3.272 | 11 |
- **SQL Logic:** Counts delivered post-launch night orders per `customer_id`; repeat rate = % with `>= 2` orders among customers with `>= 1` night order.
- **Implication:** **85.72%** of active night customers ordered 2+ times (averaging 3.27 night orders per active user over 8 weeks).

### Q9. Refund Rate (Refunded GMV as % of GMV): Night vs Day Since Launch
| period | delivered_orders | refunded_orders | refunded_order_rate_pct | gross_gmv | refunded_gmv_abs | refund_rate_gmv_pct |
| --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 1,357 | 4.6246 | 13,940,154.26 | 378,998.28 | 2.7188 |
| day | 144,383 | 4,320 | 2.992 | 83,063,651.18 | 1,503,782.75 | 1.8104 |
- **SQL Logic:** `-SUM(refund_gmv) / SUM(gmv) × 100`, where refunds are joined to their parent order's timestamp and period via `base_order_id`.
- **Implication:** Night refund rate (**2.72%** of GMV; **4.62%** of orders) is **+0.91 pp** vs day (**1.81%** of GMV).

### Q10. Duplicate Order Rows Removed
| duplicate_order_id_groups | duplicate_rows_removed | exact_duplicates_removed | format_or_spelling_duplicates_removed | business_conflict_duplicates_removed | non_test_duplicates_removed | test_duplicates_removed | delivered_duplicates_removed | refunded_duplicates_removed | cancelled_duplicates_removed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3702 | 3702 | 1133 | 2569 | 0 | 3685 | 17 | 3477 | 123 | 102 |
- **SQL Logic:** Reads `duplicate_audit_log` covering all 7,404 rows in duplicated `order_id` groups (retained = 1, removed = 0).
- **Implication:** Removed **3,702** duplicate rows total (`3,685` non-test + `17` test). Zero groups had conflicting business fields once city names and IST timestamps were normalized.

### Q11. Raw Rows Stamped in UTC
| total_raw_rows_reconciled | raw_rows_stamped_in_utc | raw_rows_stamped_in_ist | utc_share_pct |
| --- | --- | --- | --- |
| 340,249 | 102,224 | 238,025 | 30.0439 |
- **SQL Logic:** Sums `was_utc` / `refund_was_utc` across all 5 mutually exclusive raw partitions in SQLite (`delivered_orders`, `refunds`, `cancelled_orders`, `test_orders_removed`, discarded `duplicate_audit_log`).
- **Implication:** Failing to convert those **102,224** UTC (`legacy_pos`) rows to IST would misclassify evening vs midnight orders and distort both Q3 and Q6.

### Q12. Free-Delivery Experiment (ITT): Night Orders per Assigned User & % Lift
| experiment_group | assigned_users | active_night_users | night_conversion_pct | total_night_orders | night_orders_per_assigned_user | abs_diff_fd_minus_ctrl | pct_lift_fd_vs_ctrl | gmv_per_assigned_user | avg_delivery_fee_per_order | cm_pre_refund_per_assigned_user | cm_refund_adj_per_assigned_user |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| free_delivery | 21,098 | 4,542 | 21.5281 | 15,754 | 0.7467 | 0.0966 | 14.855 | 355.0855 | 0 | -24.5768 | -26.6898 |
| control | 20,902 | 4,426 | 21.175 | 13,589 | 0.6501 | 0.0966 | 14.855 | 308.5141 | 25 | -5.4058 | -7.262 |
- **SQL Logic:** Queries `vw_experiment_itt` across **all 42,000 assigned users** (including zero-order customers).
- **Implication:** Free delivery lifted night orders per assigned user from **0.6501** to **0.7467** (**+14.86%** lift), while average delivery fee fell from `₹25.00` to `₹0.00`. **Important caveat:** Formal statistical significance, confidence intervals, SRM check, and incremental profit/loss evaluation will be performed in Phase 4.

---

## Supplemental Breakdowns Exported to `reports/analysis/`

- `breakdown_city_period.csv` — City × Night/Day unit economics & KPIs post-launch
- `breakdown_hourly.csv` — Hour-by-hour (00–23 IST) post-launch performance
- `breakdown_weekly.csv` — Weekly trends (Weeks 1–16, flagging Week 9 night launch)
- `breakdown_order_frequency.csv` — Customer order-frequency buckets (night vs day)
- `unit_economics_summary.csv` — Reconciled P&L waterfall (post-launch night vs day vs total)
- `store_night_performance.csv` — Store-level post-launch night orders, density, and CM
- `promo_code_breakdown.csv` — Promo code usage & discount impact (night vs day)
- `refund_attribution_comparison.csv` — Demonstrates why parent-order attribution matters vs refund event timestamp
