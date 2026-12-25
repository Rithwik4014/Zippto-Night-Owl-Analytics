# Zippto Night Owl Analytics — Free Delivery Experiment Evaluation (Phase 4)

**Design:** Customer-level randomized A/B test (`free_delivery` `₹0` fee vs `control` `₹25` fee)  
**Window:** Post-launch 8 weeks (`2026-09-28` to `2026-11-22 IST`, 56 nights)  
**Estimand:** Intention-to-Treat (ITT) across **all 42,000 assigned customers** (`21,098` `free_delivery`, `20,902` `control`), including zero-order customers  
**Source:** `data/processed/zippto_night_owl.db` via standalone SQL queries in `sql/exp_*.sql`

---

## 0. Verification of Phase 3 Experiment Numbers (`15,754` vs `13,589`)

> **Finding:** 15,754 (free_delivery) and 13,589 (control) are TOTAL delivered post-launch night orders, NOT unique ordering customers. Unique ordering customers are 4,542 (21.53% conversion) and 4,426 (21.18% conversion), respectively.

| Metric (Post-Launch Night, 2026-09-28 to 2026-11-22) | `free_delivery` | `control` |
|---|---:|---:|
| Assigned users (ITT denominator) | 21,098 | 20,902 |
| Unique ordering customers (≥1 night order) | **4,542** | **4,426** |
| Zero-order assigned users | 16,556 | 16,476 |
| **Total delivered night orders** | **15,754** | **13,589** |
| Conversion rate (≥1 night order) | **21.53%** | **21.18%** |
| Night orders per assigned user (ITT) | **0.746706** | **0.650129** |
| Order frequency per active night customer (conditional) | **3.4685** | **3.0703** |
| AOV (gross GMV / net GMV) | ₹475.54 / ₹462.67 | ₹474.54 / ₹461.56 |
| Avg delivery fee charged per order | ₹0.00 | ₹25.00 |
| Variable CM (refund-adj, excl. fixed store) / assigned user | **₹25.7081** | **₹38.4422** |
| Loaded CM (refund-adj, incl. allocated fixed store)* / assigned user | ₹-26.6898 | ₹-7.2620 |

*Methodological note:* For causal evaluation of waiving the delivery fee **given stores are already open**, **variable CM (excluding fixed night-store cost)** is the proper economic metric. Allocating the fixed `₹20,60,800` store-night cost per order penalizes whichever arm places more orders (`free_delivery`) for fixed overhead that does not actually change with fee waivers.

---

## 1. Executive Verdict & Headline Statistical Findings

- **Randomization integrity:** **PASS.** No Sample Ratio Mismatch (SRM `χ² = 0.9147`, `p = 0.3389`, split `50.23% / 49.77%`). All 8 pre-launch covariates and city proportions are well-balanced (`|SMD| < 0.05`, city `χ² p = 0.4925`).
- **Treatment compliance:** Exact — **100%** of `free_delivery` orders charged `₹0.00` delivery fee (`{'0.0': 15754}`); **100%** of `control` orders charged `₹25.00` (`{'25.0': 13589}`).
- **Primary order-volume impact (ITT):** Free delivery **significantly increased night orders per assigned user** from `0.6501` to `0.7467` (**`+0.0966` orders/user**, **`+14.86%` lift**, 95% CI `[+0.0670, +0.1262]`, Welch `p = 1.66e-10`, Holm `p = 1.16e-09`).
- **Where the lift came from (Conversion vs Frequency):** Extensive-margin conversion moved only modestly (`21.18%` → `21.53%`, `+0.35 pp`, 95% CI `[-0.43, +1.14]`, `z = 0.88`, `p = 0.3773`). The lift is driven primarily by **higher repeat frequency** among active night users (`3.0703` → `3.4685` orders/active user, **`+12.97%`**, `p = 2.17e-29`) — note this conditional frequency comparison is descriptive rather than strictly ITT.
- **Causal profitability impact (ITT, variable CM excl. fixed store cost):** Free delivery **significantly REDUCED variable contribution margin** by **`₹-12.73` per assigned user** (`₹38.44` → `₹25.71`, **`-33.13%`**, 95% CI `[₹-14.35, ₹-11.12]`, Welch `p = 7.31e-54`). Extrapolated across all 42,000 users for 8 weeks, rolling out `₹0` night delivery loses **`₹534,833` more** in variable CM than keeping the `₹25` fee.
- **Daytime spillover / cannibalization:** Day orders/user changed by `+0.0326` (`p = 0.2752`, 95% CI `[-0.0260, +0.0912]`).
- **Novelty effect check (Weeks 9–16):** Weekly `%` lift trend slope = `-4.2580%/week` (`p = 0.0022`) — **novelty decay detected** (early Wk 9–10 avg `+31.88%` vs late Wk 15–16 avg `+3.72%`).
- **Recommendation:** **Do NOT roll out unconditional ₹0 free night delivery.** Waiving a `₹25` fee destroys margin faster than `+14.86%` volume can recover it.

---

## 2. Sample Ratio Mismatch (SRM) & Randomization Balance

**Overall SRM Test (50/50 expected):** `n_free_delivery = 21,098` (`50.233%`), `n_control = 20,902` (`49.767%`), `χ² = 0.9147`, **`p = 0.3389`** (industry alert threshold `p < 0.001`: **No SRM**).

### SRM by City
| city | n_free_delivery | n_control | total_assigned | observed_share_free_delivery | chi2_stat | p_value | srm_detected_p_lt_0_001 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 7,255 | 7,119 | 14,374 | 0.5047 | 1.2868 | 0.2566 | 0 |
| Gurugram | 3,729 | 3,798 | 7,527 | 0.4954 | 0.6325 | 0.4264 | 0 |
| Hyderabad | 3,727 | 3,731 | 7,458 | 0.4997 | 0.0021 | 0.9631 | 0 |
| Mumbai | 6,387 | 6,254 | 12,641 | 0.5053 | 1.3993 | 0.2368 | 0 |

**City distribution balance:** `χ² = 2.4062`, `df = 3`, `p = 0.4925`.

### Pre-Launch Covariate Balance (Weeks 1–8)
| metric | mean_treat | mean_ctrl | diff_treat_minus_ctrl | cohens_d | p_value | balanced_abs_smd_lt_0_05 |
| --- | --- | --- | --- | --- | --- | --- |
| Tenure at launch (days) | 253.6172 | 256.5688 | -2.9516 | -0.0255 | 0.0088 | 1 |
| Pre-launch orders (Wk 1-8) | 3.4076 | 3.4141 | -0.0065 | -0.0022 | 0.8257 | 1 |
| Pre-launch gross GMV (₹) | 1,961.7794 | 1,972.9106 | -11.1312 | -0.0061 | 0.5337 | 1 |
| Pre-launch discount (₹) | 40.2372 | 40.5344 | -0.2972 | -0.005 | 0.6093 | 1 |
| Pre-launch delivery fee (₹) | 51.1136 | 51.2118 | -0.0982 | -0.0022 | 0.8257 | 1 |
| Pre-launch on-time orders | 2.2591 | 2.2783 | -0.0192 | -0.0087 | 0.3731 | 1 |
| Pre-launch refunded orders | 0.1039 | 0.1021 | 0.0018 | 0.0055 | 0.5763 | 1 |
| Pre-launch CM refund-adj (₹) | 323.3703 | 325.9711 | -2.6008 | -0.0083 | 0.3934 | 1 |

---

## 3. ITT User-Level Comparisons (All 42,000 Assigned Users)

Welch's two-sample *t*-tests with exact Welch-Satterthwaite 95% CIs and Holm-Bonferroni family-wise error correction across all 12 metrics:

| metric | mean_treat | mean_ctrl | diff_treat_minus_ctrl | ci_95_low | ci_95_high | pct_lift_vs_ctrl | t_stat | p_value | p_value_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night orders / assigned user (PRIMARY) | 0.7467 | 0.6501 | 0.0966 | 0.067 | 0.1262 | 14.855 | 6.3914 | 1.66e-10 | 1.16e-09 |
| Night gross GMV / assigned user (₹) | 355.0855 | 308.5141 | 46.5714 | 32.0306 | 61.1122 | 15.0954 | 6.2776 | 3.47e-10 | 2.08e-09 |
| Night net GMV / assigned user (₹) | 345.481 | 300.0765 | 45.4045 | 31.2223 | 59.5866 | 15.131 | 6.275 | 3.53e-10 | 2.08e-09 |
| Night delivery fee / assigned user (₹) | 0 | 16.2532 | -16.2532 | -16.7474 | -15.7591 | -100 | -64.4727 | 0.00e+00 | 0.00e+00 |
| Night var CM pre-refund / user excl. store (₹) | 27.8211 | 40.2984 | -12.4774 | -14.1554 | -10.7993 | -30.9625 | -14.574 | 5.50e-48 | 4.40e-47 |
| Night var CM refund-adj / user excl. store (₹) [CAUSAL] | 25.7081 | 38.4422 | -12.7341 | -14.3469 | -11.1213 | -33.1254 | -15.4759 | 7.31e-54 | 6.58e-53 |
| Night loaded CM pre-refund / user incl. store (₹) [ARTIFACT*] | -24.5768 | -5.4058 | -19.1711 | -20.5 | -17.8421 | -354.6404 | -28.2755 | 4.88e-174 | 5.37e-173 |
| Night loaded CM refund-adj / user incl. store (₹) [ARTIFACT*] | -26.6898 | -7.262 | -19.4278 | -20.8073 | -18.0483 | -267.5251 | -27.6034 | 5.10e-166 | 5.10e-165 |
| Post-launch DAY orders / user [SPILLOVER] | 3.4539 | 3.4213 | 0.0326 | -0.026 | 0.0912 | 0.9537 | 1.0912 | 0.2752 | 0.2752 |
| Post-launch DAY GMV / user (₹) [SPILLOVER] | 1,991.3397 | 1,963.9444 | 27.3953 | -7.6892 | 62.4798 | 1.3949 | 1.5305 | 0.1259 | 0.2518 |
| Post-launch TOTAL (day+night) orders / user | 4.2006 | 4.0714 | 0.1292 | 0.0635 | 0.1949 | 3.1735 | 3.8559 | 0.0001 | 0.0005 |
| Post-launch TOTAL var CM / user excl. store (₹) | 354.3653 | 362.118 | -7.7527 | -13.9342 | -1.5712 | -2.1409 | -2.4582 | 0.0140 | 0.0419 |

### Non-Parametric Bootstrap 95% CIs (2,000 resamples, seed=42)
| metric | boot_reps | boot_mean_diff | boot_ci_95_low | boot_ci_95_high |
| --- | --- | --- | --- | --- |
| Night orders / assigned user | 2,000 | 0.0968 | 0.0679 | 0.1252 |
| Night gross GMV / assigned user (₹) | 2,000 | 46.697 | 32.2534 | 60.5339 |
| Night var CM refund-adj / user excl. store (₹) | 2,000 | -12.7259 | -14.2777 | -11.1985 |
| Night loaded CM refund-adj / user incl. store (₹) | 2,000 | -19.4356 | -20.7792 | -18.1212 |

### CUPED Variance-Reduction Sensitivity (Adjusted by Pre-Launch Orders)
- `theta = 0.004179`, variance reduction = `0.01%`
- CUPED diff = `+0.096604` orders/user, 95% CI `[+0.066988, +0.126220]`, `t = 6.3934`, `p = 1.64e-10`

---

## 4. Conversion Rate, Conditional Frequency & Repeat Rate

| metric | success_treat | n_treat | rate_treat_pct | treat_ci_95_low_pct | treat_ci_95_high_pct | success_ctrl | n_ctrl | rate_ctrl_pct | diff_pp | diff_ci_95_low_pp | diff_ci_95_high_pp | z_stat | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Post-launch night conversion rate (≥1 order) | 4,542 | 21,098 | 21.5281 | 20.9787 | 22.0879 | 4,426 | 20,902 | 21.175 | 0.3531 | -0.4307 | 1.1369 | 0.8829 | 0.3773 |
| Night repeat rate >=2 orders (CONDITIONAL — not ITT) | 4,002 | 4,542 | 88.111 | 87.1373 | 89.0202 | 3,685 | 4,426 | 83.258 | 4.8529 | 3.4053 | 6.3006 | 6.5664 | 5.15e-11 |

- **Conditional order frequency (active night users only — selection caveat):** `free_delivery` `3.4685` vs `control` `3.0703` (`+0.3982`, `+12.97%`, 95% CI `[+0.3291, +0.4674]`, `t = 11.30`, `p = 2.17e-29`, Mann-Whitney `p = 9.45e-30`).

---

## 5. Order-Level Metrics (Customer Cluster-Robust SEs)

Accounts for within-customer correlation across repeated night orders (Statsmodels OLS `cov_type='cluster'`):

| metric | mean_treat | mean_ctrl | diff_treat_minus_ctrl | cluster_se_diff | ci_95_low | ci_95_high | rel_lift_pct | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AOV gross GMV (₹, cluster-robust) | 475.5359 | 474.5427 | 0.9932 | 2.6531 | -4.2067 | 6.1932 | 0.2093 | 0.7081 |
| AOV net GMV (₹, cluster-robust) | 462.6734 | 461.5644 | 1.109 | 2.6997 | -4.1824 | 6.4004 | 0.2403 | 0.6812 |
| Discount per order (₹, cluster-robust) | 10.7251 | 10.9733 | -0.2482 | 0.281 | -0.7989 | 0.3026 | -2.2615 | 0.3771 |
| Delivery fee per order (₹, compliance) | -0 | 25 | -25 | 0 | -25 | -25 | -100 | 0.00e+00 |
| On-time indicator (0/1, cluster-robust) | 0.8036 | 0.8026 | 0.001 | 0.0047 | -0.0081 | 0.0102 | 0.1302 | 0.8227 |
| Refunded order indicator (0/1, cluster-robust) | 0.0468 | 0.0456 | 0.0013 | 0.0024 | -0.0035 | 0.0061 | 2.8401 | 0.5964 |
| Delivered minutes (cluster-robust) | 12.5136 | 12.5153 | -0.0018 | 0.0406 | -0.0813 | 0.0777 | -0.0141 | 0.9654 |
| Var CM refund-adj per order excl. store (₹) | 34.4286 | 59.1301 | -24.7014 | 0.5923 | -25.8623 | -23.5406 | -41.7747 | 0.00e+00 |

---

## 6. Weekly Treatment-Effect & Novelty Analysis (Weeks 9–16)

| week_num | week_start_date | week_end_date | fd_orders | ctrl_orders | fd_orders_per_user | ctrl_orders_per_user | diff_orders_per_user | ci_95_low | ci_95_high | pct_lift_vs_ctrl | p_value | var_cm_diff_per_user |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | 2026-09-28 | 2026-10-04 | 2,287 | 1,659 | 0.1084 | 0.0794 | 0.029 | 0.0222 | 0.0358 | 36.5735 | 5.61e-17 | -0.838 |
| 10 | 2026-10-05 | 2026-10-11 | 2,117 | 1,649 | 0.1003 | 0.0789 | 0.0214 | 0.0149 | 0.028 | 27.1882 | 1.31e-10 | -1.2628 |
| 11 | 2026-10-12 | 2026-10-18 | 2,012 | 1,779 | 0.0954 | 0.0851 | 0.0103 | 0.0037 | 0.0169 | 12.0466 | 0.0023 | -1.7814 |
| 12 | 2026-10-19 | 2026-10-25 | 1,908 | 1,652 | 0.0904 | 0.079 | 0.0114 | 0.0051 | 0.0177 | 14.4234 | 0.0004 | -1.5859 |
| 13 | 2026-10-26 | 2026-11-01 | 1,863 | 1,675 | 0.0883 | 0.0801 | 0.0082 | 0.0019 | 0.0145 | 10.1906 | 0.0112 | -1.707 |
| 14 | 2026-11-02 | 2026-11-08 | 1,934 | 1,703 | 0.0917 | 0.0815 | 0.0102 | 0.0038 | 0.0166 | 12.5093 | 0.0017 | -1.6316 |
| 15 | 2026-11-09 | 2026-11-15 | 1,856 | 1,711 | 0.088 | 0.0819 | 0.0061 | -0.0003 | 0.0125 | 7.4668 | 0.0620 | -1.7784 |
| 16 | 2026-11-16 | 2026-11-22 | 1,777 | 1,761 | 0.0842 | 0.0843 | -0 | -0.0063 | 0.0063 | -0.0289 | 0.9940 | -2.1489 |

- **Early (Wk 9–10) avg lift:** `+31.88%` | **Mid (Wk 11–14):** `+12.29%` | **Late (Wk 15–16):** `+3.72%`
- **OLS trend on weekly `%` lift:** slope = `-4.2580%/week` (`p = 0.0022`)
- **OLS trend on weekly abs diff:** slope = `-0.003375` orders/user/week (`p = 0.0018`)

---

## 7. City-Level Heterogeneity

| city | assigned_fd | assigned_ctrl | conv_fd_pct | conv_ctrl_pct | orders_user_fd | orders_user_ctrl | orders_diff | pct_lift_vs_ctrl | orders_p_value | var_cm_diff_per_user | var_cm_p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gurugram | 3,729 | 3,798 | 21.5339 | 20.5371 | 0.7654 | 0.628 | 0.1374 | 21.8788 | 0.0001 | -10.5759 | 4.61e-08 |
| Mumbai | 6,387 | 6,254 | 22.2013 | 21.0745 | 0.7681 | 0.6503 | 0.1178 | 18.1175 | 2.05e-05 | -12.5548 | 4.55e-17 |
| Bengaluru | 7,255 | 7,119 | 21.337 | 21.6463 | 0.7359 | 0.6646 | 0.0713 | 10.7359 | 0.0057 | -12.9419 | 3.82e-20 |
| Hyderabad | 3,727 | 3,731 | 20.7405 | 21.0935 | 0.7124 | 0.6449 | 0.0675 | 10.4676 | 0.0558 | -14.8519 | 7.77e-14 |

- **Joint `treat × city` interaction *F*-test:** `F = 1.1700`, `df_diff = 3`, `p = 0.3195` (no statistically significant heterogeneity across cities — treatment effect is statistically consistent across all 4 cities).

---

## 8. Profitability Scenarios & Sensitivity Analysis

### A. Strategic Rollout Scenarios (42,000 Users, 56 Nights)
| scenario | orders_8w | avg_orders_per_store_night | var_cm_per_order_inr | total_var_cm_8w_inr | fixed_store_cost_8w_inr | net_cm_after_store_8w_inr |
| --- | --- | --- | --- | --- | --- | --- |
| 1. Status Quo: Charge ₹25 night fee (Control extrapolated to 42k users) | 27,305 | 30.47 | 59.13 | 1,614,571.25 | 2,060,800 | -446,228.75 |
| 2. Full Rollout: ₹0 night fee (Free Delivery extrapolated to 42k users) | 31,362 | 35 | 34.43 | 1,079,738.54 | 2,060,800 | -981,061.46 |
| 3. Actual Mixed 50/50 Experiment (Realized 29,343 night orders) | 29,343 | 32.75 | 45.87 | 1,345,906.95 | 2,060,800 | -714,893.05 |
| 4. Top-2 Cities Only (Bengaluru+Mumbai, ₹25 fee, 8 stores = 448 store-nights) | 17,773 | 39.67 | 58.88 | 1,046,515.52 | 1,030,400 | 16,115.52 |
| 5. Rider Cost ₹42 + ₹25 fee (All 16 stores, Control volume) | 27,305 | 30.47 | 75.13 | 2,051,458.05 | 2,060,800 | -9,341.95 |

### B. Breakeven Lift & Store-Night Density Matrix (vs Control `₹25` Fee)
| rider_cost_per_order_inr | delivery_fee_inr | var_cm_per_order_inr | breakeven_lift_vs_25_fee_pct | breakeven_orders_per_store_night |
| --- | --- | --- | --- | --- |
| 58 | 0 | 34.13 | 73.25 | 67.39 |
| 58 | 10 | 44.13 | 33.99 | 52.12 |
| 58 | 15 | 49.13 | 20.35 | 46.81 |
| 58 | 20 | 54.13 | 9.24 | 42.49 |
| 58 | 25 | 59.13 | 0 | 38.9 |
| 48 | 0 | 44.13 | 56.65 | 52.12 |
| 48 | 10 | 54.13 | 27.71 | 42.49 |
| 48 | 15 | 59.13 | 16.91 | 38.9 |
| 48 | 20 | 64.13 | 7.8 | 35.86 |
| 48 | 25 | 69.13 | 0 | 33.27 |
| 42 | 0 | 50.13 | 49.87 | 45.88 |
| 42 | 10 | 60.13 | 24.95 | 38.25 |
| 42 | 15 | 65.13 | 15.35 | 35.31 |
| 42 | 20 | 70.13 | 7.13 | 32.8 |
| 42 | 25 | 75.13 | 0 | 30.61 |

### C. Fee × Order-Lift Sensitivity (`Δ Variable CM / Assigned User`, ₹ over 8 weeks)
| fee_inr | +0% | +5% | +10% | +14.85% | +20% | +30% | +50% | +75% | +100% | +125% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | -16.25 | -15.14 | -14.03 | -12.96 | -11.82 | -9.6 | -5.16 | 0.39 | 5.94 | 11.48 |
| 5 | -13 | -11.73 | -10.46 | -9.22 | -7.91 | -5.37 | -0.28 | 6.08 | 12.44 | 18.8 |
| 10 | -9.75 | -8.32 | -6.88 | -5.49 | -4.01 | -1.14 | 4.59 | 11.77 | 18.94 | 26.11 |
| 15 | -6.5 | -4.9 | -3.31 | -1.76 | -0.11 | 3.08 | 9.47 | 17.45 | 25.44 | 33.42 |
| 20 | -3.25 | -1.49 | 0.27 | 1.98 | 3.79 | 7.31 | 14.35 | 23.14 | 31.94 | 40.74 |
| 25 | 0 | 1.92 | 3.84 | 5.71 | 7.69 | 11.53 | 19.22 | 28.83 | 38.44 | 48.05 |
| 30 | 3.25 | 5.34 | 7.42 | 9.44 | 11.59 | 15.76 | 24.1 | 34.52 | 44.94 | 55.37 |
| 35 | 6.5 | 8.75 | 11 | 13.18 | 15.49 | 19.98 | 28.97 | 40.21 | 51.44 | 62.68 |

### D. Minimum Order Value (MOV) Threshold Analysis (Empirical `free_delivery` Distribution, Static Volume)
| mov_threshold_inr | qualifying_orders | qualifying_share_pct | avg_gmv_qualifying_inr | avg_var_cm_qualifying_at_0_fee_inr | fee_recovered_if_static_inr | avg_blended_fee_if_static_inr | var_cm_per_order_if_static_inr | total_var_cm_if_static_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 15,754 | 100 | 475.54 | 34.43 | 0 | 0 | 34.43 | 542,388.66 |
| 300 | 12,383 | 78.6 | 540.37 | 48.07 | 84,275 | 5.35 | 39.78 | 626,663.66 |
| 400 | 8,853 | 56.2 | 616.33 | 64.12 | 172,525 | 10.95 | 45.38 | 714,913.66 |
| 500 | 5,794 | 36.78 | 705.33 | 83.16 | 249,000 | 15.81 | 50.23 | 791,388.66 |
| 600 | 3,621 | 22.98 | 801.07 | 103.83 | 303,325 | 19.25 | 53.68 | 845,713.66 |
| 750 | 1,740 | 11.04 | 947.21 | 135.99 | 350,350 | 22.24 | 56.67 | 892,738.66 |
| 900 | 786 | 4.99 | 1,105.69 | 169.98 | 374,200 | 23.75 | 58.18 | 916,588.66 |
| 1,000 | 475 | 3.02 | 1,209.78 | 191.56 | 381,975 | 24.25 | 58.67 | 924,363.66 |

---

## 9. Business Recommendations & Caveats

1. **Reject unconditional ₹0 free night delivery.** Although it causally drives a **`+14.86%`** lift in night orders/user (Welch `p = 1.66e-10`, Holm `p = 1.16e-09`), the waived `₹25` fee dwarfs the extra goods margin — changing variable CM by **`₹-12.73` per assigned user** (95% CI `[₹-14.35, ₹-11.12]`).
2. **Test a conditional MOV threshold or reduced fee instead.** Free delivery needs a substantially higher order lift than `+14.86%` to break even at `₹0` fee (see exact breakeven row in Section 8B). Gating free delivery behind a higher MOV (e.g., `₹600–₹750+`) or testing a `₹15` night fee targets basket size and fee recovery simultaneously.
3. **Attack fixed night-store overhead and rider cost first.** At current baseline economics, every night store needs far higher nightly order density (see Section 8B `breakeven_orders_per_store_night`) to cover `₹2,300/night`. Rationalizing low-density stores (Hyderabad and Gurugram) or reducing night rider cost (`₹58 → ₹42–₹48`) produces larger profit gains than fee discounting.
4. **Keep limitations explicit:** This experiment ran only 8 weeks with binary pricing (`₹0` vs `₹25`) and no intermediate fee arm or MOV arm; MOV simulations assume static volume and serve as **upper-bound fee-recovery estimates**, not causal elasticities. Conditional frequency/repeat comparisons carry selection bias post-randomization and should not replace ITT metrics.

### Exported Artifacts (`reports/experiment/`)
- `experiment_summary.json`, `srm_by_city.csv`, `randomization_balance.csv`, `proportion_tests.csv`, `itt_user_metrics_comparison.csv`, `bootstrap_cis.csv`, `conditional_frequency.csv`, `cuped_sensitivity.csv`, `order_level_cluster_robust.csv`, `weekly_treatment_effects.csv`, `weekly_arm_panel.csv`, `city_treatment_effects.csv`, `city_arm_panel.csv`, `fee_lift_sensitivity.csv`, `breakeven_matrix.csv`, `mov_threshold_analysis.csv`, `rollout_scenarios.csv`
