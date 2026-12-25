# 🦉 Zippto Night Owl Analytics

**India AI Open — Round 2 (Data Analyst — Build)**  
*Are Zippto's midnight-to-4:00 AM IST grocery delivery operations profitable — and should Zippto roll out unconditional free night delivery?*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://zippto-night-owl-dashboard-123456789.streamlit.app/)
[![Plotly](https://img.shields.io/badge/Charts-Plotly-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/Tests-33%2F33%20Passing-10B981)](#testing-and-validation)

---

## Live Dashboard & Repository

- **Live Streamlit Dashboard:** [https://zippto-night-owl-dashboard-123456789.streamlit.app/](https://zippto-night-owl-dashboard-123456789.streamlit.app/)
- **Public GitHub Repository:** [https://github.com/Rithwik4014/Zippto-Night-Owl-Analytics](https://github.com/Rithwik4014/Zippto-Night-Owl-Analytics)

> *Note:* The hosted cloud dashboard runs in **Aggregated Reports (Demo Mode)** using anonymized, pre-computed outputs in `reports/`. Full interactive cross-filtering (city, date, hour, week, and experiment arm) runs automatically when the local SQLite database is present.

---

## Executive Summary

**Bottom line:** Night-time demand is strong (**16.89%** of post-launch orders across 4 hours of the day), yet Zippto's current Night Owl operations are **unprofitable** on a fully loaded basis (**−₹24.36/order**, **−₹7,14,893.05** over 8 weeks). At the same time, **unconditional ₹0 free night delivery is not recommended**: although it increased night orders per assigned user by **+14.86%** overall, order-volume lift declined over the experiment period, **no statistically detectable lift remained by Week 16** (**−0.03% observed**, `p = 0.994`), and waiving the ₹25 fee reduced **variable contribution margin by ₹12.73 per assigned user** (`p = 7.31e-54`).

| Headline Metric (Post-Launch: 2026-09-28 to 2026-11-22 IST) | Verified Result | Takeaway |
|---|---|---|
| **Night Contribution Margin (Fully Loaded, Refund-Adj)** | **−₹24.36 / order** (−₹7,14,893.05 total) | Fixed ₹2,300/store-night overhead pushes positive variable margin negative |
| **Day Contribution Margin (Refund-Adj)** | **+₹94.88 / order** (+₹1,36,99,481.55 total) | Healthy core daytime unit economics |
| **Night Variable CM (Excl. Fixed Store Cost, Refund-Adj)** | **+₹45.87 / order** (+₹13,45,906.95 total) | Every city covers variable costs before fixed night-store overhead |
| **Free-Delivery Experiment — Orders / Assigned User (ITT)** | **+14.86%** (0.7467 vs 0.6501, `p = 1.66e-10`) | Statistically significant overall 8-week lift across all 42,000 users |
| **Free-Delivery Experiment — Conversion Rate (ITT)** | **+0.35 pp** (21.53% vs 21.18%, `p = 0.3773`) | **Not statistically significant**; lift came mainly from repeat frequency |
| **Free-Delivery Experiment — Variable CM / Assigned User (ITT)** | **−₹12.73 / user** (₹25.71 vs ₹38.44, `p = 7.31e-54`) | Fee subsidy destroys margin faster than order volume can recover |
| **Novelty Decay Trend (Weeks 9–16)** | **−4.26% / week** (`p = 0.0022`) | Week 16 had **no statistically detectable lift** (−0.03% observed, `p = 0.994`) |

---

## Business Problem

Zippto launched **Night Owl** (00:00–03:59 IST grocery delivery) in Week 9 (**2026-09-28 IST**) across 16 of its 28 dark stores in Bengaluru, Mumbai, Gurugram, and Hyderabad. Leadership needs an accurate, reproducible, CFO-grade answer to two core questions:

1. **Profitability:** Are midnight-to-4:00 AM IST deliveries actually making or losing money once real-world data issues, refunds, hourly rider payouts, packaging, and fixed night-store costs are properly accounted for?
2. **Pricing Experiment:** Should Zippto roll out **unconditional ₹0 free night delivery** based on its 8-week randomized A/B test (vs a ₹25 night delivery fee)?

---

## Objectives

- Audit and clean the raw multi-source dataset without modifying original files or silently discarding conflicting records.
- Build a normalized, foreign-key-enforced SQLite analytical database with full row-count conservation.
- Answer all **12 required business questions** (`questions.md`) with standalone, reproducible SQL queries cross-validated in Python.
- Evaluate the free-delivery A/B test rigorously under **Intention-to-Treat (ITT)** using SciPy and Statsmodels.
- Deliver a polished, PII-safe **Streamlit + Plotly** executive dashboard suitable for CFO review and public deployment.

---

## Dataset Overview

The original dataset (`zippto_night_owl_v1.1`, kept locally and **excluded from Git**) spans **16 full weeks** (`2026-08-03` to `2026-11-22 IST`, plus 36 spillover refund event timestamps on `2026-11-23 IST`):

| Source File | Raw Rows / Entries | Description |
|---|---:|---|
| `orders.csv` | 340,249 rows (15 cols) | Orders, cancellations, refunds (`-R`), test rows (`is_test`), mixed UTC/IST timestamps, city spelling variants |
| `customers.csv` | 42,000 rows (3 cols) | Customer dimension (`city`, `signup_date`) |
| `experiment_assignment.csv` | 42,000 rows (3 cols) | Randomized assignment (`free_delivery`: 21,098; `control`: 20,902; `assigned_at`: `2026-09-28`) |
| `stores.csv` | 28 rows (3 cols) | 7 stores per city (4 `night_enabled = True`, 3 day-only = 16 night stores total) |
| `riders.csv` | 240 rows (2 cols) | 60 riders per city |
| `cost_rider_by_hour.csv` | 24 rows (2 cols) | Hourly rider payouts: ₹58 (00–03), ₹42 (04–05, 22–23), ₹34 (06–21) |
| `cost_sheet.json` | 4 keys | `gross_margin_on_goods = 0.22`, `packaging_cost_per_order = ₹7.00`, `night_store_cost_per_store_per_night_inr = ₹2,300.00` |

*Time definitions:* **Night** = `00:00:00–03:59:59 IST`. **Day** = all other hours (note: **0 delivered orders** occur between `04:00` and `05:59 IST`). **Post-launch window** = `2026-09-28` to `2026-11-22 IST` (**56 nights × 16 night-enabled stores = 896 store-nights**).

---

## Technology Stack

| Layer | Tools |
|---|---|
| Data Processing & Analytics | Python 3.10+, Pandas, NumPy |
| Analytical Database | SQLite (normalized schema, FK constraints, covering indexes, CTE views) |
| Statistical Inference | SciPy (`1.15.3` tested), Statsmodels (`0.15.0` tested) |
| Dashboard & Visualization | Streamlit, Plotly |
| Testing & Version Control | Python `unittest`, Streamlit `AppTest`, Git & GitHub |

---

## Data Engineering and Cleaning

The pipeline (`src/cleaning/`) reads strictly from SHA-256-verified copies inside `data/raw/` and never alters original source files:

1. **City normalization (before deduplication):** Standardized **13 raw city spellings** (e.g., `'BLR'`, `'Bangalore'`, `'bengaluru '`, `'Bombay'`, `'Gurgaon'`, `'Hyd'`) into 4 canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) — **0 city mismatches** vs stores, riders, and customers.
2. **Timezone conversion (before deduplication):** Converted **102,224 UTC rows** (`30.04%` of raw rows, `legacy_pos` / trailing `'Z'`) to IST (`+05:30`) with 0 parse errors.
3. **Canonical deduplication by `order_id`:** Removed **3,702 duplicate rows** (`1,133` exact duplicates + `2,569` format/spelling-only; `0` business-field conflicts). Every row in duplicate groups (7,404 rows total) is logged in `duplicate_audit_log.csv`.
4. **Test/QA removal:** Excluded **900 unique test orders** (`917` raw rows incl. 17 duplicates; `C_TEST_QA`, synthetic `gmv = ₹1.00`), removing all 163 `discount > gmv` anomalies.
5. **1:1 Parent-order refund attribution:** Linked all **10,005 unique refund rows** (`-R`, totaling `−₹33,74,553.45` across all 16 weeks) to their `DELIVERED` parent orders via `base_order_id`, preserving refund event timestamps separately. *(Using raw refund event timestamps instead of parent order timestamps would have overstated post-launch night refunds by **₹1,38,114.24** — `₹5,17,112.52` vs `₹3,78,998.28`.)*
6. **100% row conservation:** `316,981 delivered + 10,005 refunds + 8,661 cancelled + 900 test + 3,702 duplicates = 340,249 raw rows`.
7. **Fixed store-night cost grid:** Modeled all **896 store-nights** (`16 × 56`, all 896 active with ≥1 delivered night order) × `₹2,300` = **`₹20,60,800.00`**, reconciled to the paisa.

---

## Business Analysis and Unit Economics

### Margin Definitions (No Double-Counting)

To keep financial reporting transparent and avoid mixing operational and causal metrics, this project clearly distinguishes **four concepts**:

1. **Variable Contribution Margin (excl. fixed store cost):**  
   `Net Revenue − Rider Cost − Packaging Cost`, where `Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee` (pre-refund) or `0.22 × (Net GMV − Discount) + Delivery Fee` (refund-adjusted, with `Net GMV = GMV + Refund GMV`, where `Refund GMV ≤ 0`).
2. **Fixed Store-Night Costs:**  
   `₹2,300` per night-enabled store per night since launch (`896 store-nights × ₹2,300 = ₹20,60,800.00` over Weeks 9–16).
3. **Fully Loaded Contribution Margin (incl. fixed store cost):**  
   `Variable CM − Allocated Fixed Store-Night Cost`. Used to judge whether **Night Owl as a business line** is profitable overall.
4. **Causal Experiment Comparison (excludes fixed store cost):**  
   When evaluating the **free-delivery fee waiver given stores are already open**, fixed store-night costs do not change with the fee. Allocating fixed overhead per order unfairly penalizes whichever arm places more orders (`free_delivery`). Therefore, **variable CM per assigned user** is the valid causal profit metric for the A/B test.

*(Sensitivity note: `cm_pre_refund − cm_refund_adj = 0.22 × |Refund GMV|`, avoiding double-counting. A conservative 100%-refund-GMV-loss stress test is also reported in `sql/q06_contribution_margin.sql`.)*

### Post-Launch Unit Economics Summary (2026-09-28 to 2026-11-22 IST)

| Metric | Night (`29,343` orders) | Day (`144,383` orders) | All Post-Launch (`173,726`) |
|---|---:|---:|---:|
| Gross GMV | ₹1,39,40,154.26 | ₹8,30,63,651.18 | ₹9,70,03,805.44 |
| Refunds (Parent-Attributed) | −₹3,78,998.28 (2.72%) | −₹15,03,782.75 (1.81%) | −₹18,82,781.03 (1.94%) |
| Net GMV | ₹1,35,61,155.98 | ₹8,15,59,868.43 | ₹9,51,21,024.41 |
| Gross AOV / Net AOV | ₹475.08 / ₹462.16 | ₹575.30 / ₹564.89 | — |
| On-Time Delivery % | 80.31% (15 min SLA) | 66.58% (10 min SLA) | — |
| Rider Cost / Order | ₹58.00 | ₹34.81 | ₹38.73 |
| Packaging Cost / Order | ₹7.00 | ₹7.00 | ₹7.00 |
| Fixed Night-Store Cost / Order | ₹70.23 (`₹20,60,800` total) | ₹0.00 | ₹11.86 |
| **Variable CM / Order (Refund-Adj)** | **+₹45.87** | **+₹94.88** | **+₹86.60** |
| **Fully Loaded CM / Order (Pre-Refund)** | **−₹21.52** | **+₹97.17** | **+₹77.13** |
| **Fully Loaded CM / Order (Refund-Adj)** | **−₹24.36** (−₹7,14,893.05) | **+₹94.88** (+₹1,36,99,481.55) | **+₹74.74** (+₹1,29,84,588.50) |

### City-Wise Night Economics (Ranked Worst to Best Loaded CM/Order)

| Rank | City | Night Orders | Fixed Store Cost / Order | Loaded CM / Order (Refund-Adj) | Total Loaded CM (Refund-Adj) |
|---:|---|---:|---:|---:|---:|
| 1 | **Hyderabad** | 5,061 | ₹101.80 | **−₹54.67** | −₹2,76,700.42 |
| 2 | **Gurugram** | 5,239 | ₹98.34 | **−₹53.49** | −₹2,80,221.90 |
| 3 | **Mumbai** | 8,973 | ₹57.42 | **−₹12.34** | −₹1,10,717.87 |
| 4 | **Bengaluru** | 10,070 | ₹51.16 | **−₹4.69** | −₹47,252.86 |

*Key insight:* Every city receives the same `₹5,15,200` fixed store cost (4 stores × 56 nights × ₹2,300). Night profitability is primarily a **store-density problem**, not a goods-margin problem.

---

## Free Delivery A/B Experiment

**Design:** Customer-level randomized experiment across **all 42,000 assigned users** (Intention-to-Treat, including zero-order customers) over Weeks 9–16 (`2026-09-28` to `2026-11-22 IST`):
- **Treatment (`free_delivery`):** `21,098` users · ₹0 delivery fee (100% compliance) · `15,754` total night orders · `4,542` unique ordering customers
- **Control (`control`):** `20,902` users · ₹25 delivery fee (100% compliance) · `13,589` total night orders · `4,426` unique ordering customers

*(Note: `15,754` and `13,589` are **total delivered night orders**, not unique customers.)*

### Validation & Statistical Results

- **Sample Ratio Mismatch (SRM):** **Pass** (`χ² = 0.9147`, `p = 0.3389`; split `50.23% / 49.77%`). City balance: `χ² = 2.4062`, `p = 0.4925`. All 8 pre-launch covariates balanced (`|SMD| < 0.05`).
- **Overall ITT Effects (α = 0.05, Holm-Bonferroni corrected):**
  - **Night orders / assigned user (Primary):** `0.6501` → `0.7467` (**`+0.0966`**, **`+14.86%`**, 95% CI `[+0.0670, +0.1262]`, Welch `p = 1.66e-10`, Holm `p = 1.16e-9`) — **Significant**.
  - **Night conversion rate (≥1 order):** `21.18%` → `21.53%` (**`+0.35 pp`**, 95% CI `[−0.43, +1.14] pp`, `z = 0.88`, `p = 0.3773`) — **Not statistically significant**.
  - **Variable CM / assigned user (Causal, excl. fixed store cost):** `₹38.44` → `₹25.71` (**`−₹12.73/user`**, **`−33.13%`**, 95% CI `[−₹14.35, −₹11.12]`, Welch `p = 7.31e-54`, Holm `p = 6.58e-53`) — **Significant loss**.
  - **Loaded CM / assigned user *(fixed-cost allocation artifact — for reconciliation only)*:** `−₹7.26` → `−₹26.69` (`−₹19.43/user`).
  - **Daytime spillover / cannibalization:** `+0.0326` day orders/user (`p = 0.2752`) — **Not statistically significant**.
- **Conditional / Order-Level Checks** *(descriptive, post-randomization selection caveat)*: Active-user order frequency rose `3.07` → `3.47` (`+12.97%`, `p = 2.17e-29`); cluster-robust checks showed **no significant change** in gross AOV (`+₹0.99`, `p = 0.7081`), discount (`−₹0.25`, `p = 0.3771`), on-time % (`+0.10 pp`, `p = 0.8227`), or refund rate (`+0.13 pp`, `p = 0.5964`).
- **City Heterogeneity:** `treat × city` interaction `F = 1.17`, `p = 0.3195` — effect is statistically consistent across all 4 cities.

### Novelty Effect (Weeks 9–16)

Order-volume lift **declined over the experiment period** (OLS slope: **`−4.26%/week`**, `p = 0.0022`; absolute slope `−0.003375` orders/user/week, `p = 0.0018`):
- **Weeks 9–10 (early) avg observed lift:** `+31.88%` (Wk 9: `+36.57%`, `p = 5.61e-17`; Wk 10: `+27.19%`, `p = 1.31e-10`)
- **Weeks 11–14 (mid) avg observed lift:** `+12.29%`
- **Weeks 15–16 (late) avg observed lift:** **`+3.72%` observed** (Wk 15: `+7.47%` observed, `p = 0.0620`)
- **Week 16:** **`−0.03%` observed lift** (`1,777` vs `1,761` orders, `p = 0.9940`) — **no statistically detectable lift remained**.

---

## Key Findings

1. **Night Owl delivers real demand with strong repeat loyalty:** `16.89%` of post-launch orders (`29,343 / 173,726`) and **`85.72%` night repeat rate** (`7,687 / 8,968` active night customers).
2. **All 12 business questions** are answered and reconciled in [reports/business_questions_answers.md](reports/business_questions_answers.md) (`316,981` clean orders across 16 weeks; Bengaluru #1 net GMV at `₹3,21,23,771.74` / `33.77%`).
3. **Current economics lose money on every night hour & city** — solely because fixed night-store overhead (`₹2,300/night`) and elevated night rider costs (`₹58` vs `₹34` day) outweigh variable margin at current order density (`32.75` vs `38.90` break-even orders/store-night at ₹25 fee).
4. **Unconditional free delivery destroys profit twice over:** it requires **`+73.25%` sustained order lift** to break even vs ₹25 fee (at ₹58 rider cost), while observed lift averaged `+14.86%` and showed no statistically detectable effect by Week 16.
5. **Focused network economics turn profitable:** Extrapolating **Top-2 Cities only** (Bengaluru + Mumbai, ₹25 fee, 8 stores = 448 store-nights) reaches **`39.67` orders/store-night** → **`+₹16,115.52` net profit** over 8 weeks.

---

## Business Recommendations

1. **Do NOT roll out unconditional ₹0 free night delivery.** Retain the **₹25 night delivery fee** (saves `~₹5.35 L` over 8 weeks across 42,000 users vs full ₹0 rollout).
2. **Test conditional pricing instead of flat fee waivers.** Pilot a higher Minimum Order Value (MOV) threshold (e.g., free delivery above ₹600–₹750) or an intermediate ₹15 fee (requires `+20.35%` sustained lift vs `+73.25%` at ₹0) in a fresh multi-city test.
3. **Rationalize low-density night stores.** Focus night hours on Bengaluru and Mumbai (448 store-nights, profitable at ₹25 fee) while reviewing store consolidation or operating-hour trims in Hyderabad (`−₹54.67/ord`) and Gurugram (`−₹53.49/ord`).
4. **Reduce night rider payouts.** Moving night rider cost from `₹58` toward `₹42` lowers the ₹25-fee break-even density from `38.90` to **`30.61` orders/store-night** — nearly eliminating the 16-store deficit (`−₹9,341.95` vs `−₹4,46,228.75` at Control volume).

---

## Dashboard Features

Built with **Streamlit** and **Plotly** using an enterprise dark-fintech design system:

- **Executive Overview** (`dashboard/app.py`) — CFO command centre with 3×2 KPI cards, core profitability narrative, Night vs Day comparison, and full-width Night & Day Contribution Margin Waterfalls (with INR `₹ / K / L / Cr` labels).
- **Night-Time Economics** (`dashboard/pages/1_Night_Time_Economics.py`) — Interactive city, date (IST), period, hour, week, and experiment-arm filters; hourly volume & CM trend (04:00–05:59 IST closed explicit); city profitability; refund attribution audit; cost waterfall; and store-night break-even chart.
- **Free Delivery Experiment** (`dashboard/pages/2_Free_Delivery_Experiment.py`) — Causal ITT vs conditional separation, **Statistically Significant vs Null** verdict matrix, weekly novelty decay chart with 95% CI band, city forest plot, Fee × Order-Lift sensitivity heatmap, MOV thresholds, and 8-week rollout scenarios.
- **Data Quality** (`dashboard/pages/3_Data_Quality.py`) — 6 audit status cards, `340,249 → 316,981` reconciliation waterfall, duplicate audit table, city normalization table, refund attribution proof, and cleaning step log.
- **Business Questions** (`dashboard/pages/4_Business_Questions.py`) — Searchable, topic-filterable explorer covering all 12 questions, verified tables, and exact SQL source files.

### Screenshots

*No dashboard screenshot image files are currently stored in this repository. Add captured PNGs here after publishing final screenshots.*

- `[Screenshot placeholder: Executive Overview]`
- `[Screenshot placeholder: Night-Time Economics & Break-Even]`
- `[Screenshot placeholder: Free Delivery Experiment & Novelty Decay]`
- `[Screenshot placeholder: Data Quality & Business Questions]`

---

## Project Architecture

```text
Zippto-Night-Owl-Analytics/
├── .gitignore
├── .streamlit/
│   └── config.toml                          # Dark-fintech theme & custom sidebar navigation
├── dashboard/
│   ├── __init__.py
│   ├── app.py                               # Executive Overview (main entry point)
│   ├── charts.py                            # Reusable Plotly dark-theme visualizations
│   ├── data_loader.py                       # Cached read-only SQLite + Demo Mode loaders
│   ├── styles.py                            # Design system, KPI/audit cards, INR formatters
│   └── pages/
│       ├── 1_Night_Time_Economics.py
│       ├── 2_Free_Delivery_Experiment.py
│       ├── 3_Data_Quality.py
│       └── 4_Business_Questions.py
├── data/
│   ├── raw/                                 # Local raw dataset copies (gitignored)
│   └── processed/
│       └── cleaning_audit_summary.json      # Tracked PII-free summary for Demo Mode
├── notebooks/                               # Reserved directory (.gitkeep)
├── reports/
│   ├── dataset_inventory.md
│   ├── cleaning_audit.md
│   ├── business_questions_answers.md
│   ├── experiment_results.md
│   ├── dashboard_validation.md
│   ├── analysis/                            # 20 aggregated, anonymized CSV exports
│   └── experiment/                          # 16 CSV exports + experiment_summary.json
├── sql/
│   ├── schema.sql                           # Normalized SQLite DDL & vw_experiment_itt view
│   ├── q01_delivered_orders.sql .. q12_experiment_lift.sql
│   ├── breakdown_*.sql                      # city_period, hourly, order_frequency, weekly
│   └── exp_*.sql                            # user_level_itt, weekly, city, order_level_night
├── src/
│   ├── cleaning/                            # config.py, copy_raw.py, clean_pipeline.py, build_db.py
│   ├── analysis/                            # db_utils.py, business_questions.py, deep_dive_breakdowns.py, run_phase3.py
│   └── experiments/                         # stats_helpers.py, scenarios.py, evaluate_experiment.py, report_writer.py, run_phase4.py
├── tests/
│   ├── test_cleaning_and_db.py              # 11 tests (Phase 2)
│   ├── test_analysis_phase3.py              # 9 tests (Phase 3)
│   ├── test_experiment_phase4.py            # 6 tests (Phase 4)
│   └── test_dashboard.py                    # 7 tests (Phase 5 Live + Demo Mode AppTest)
├── requirements.txt
└── README.md
```

---

## Installation and Local Setup

### Prerequisites
- **Python 3.10+** (verified on Python `3.10.11`)
- `pip`

### 1. Clone and install dependencies
```bash
git clone https://github.com/Rithwik4014/Zippto-Night-Owl-Analytics.git
cd Zippto-Night-Owl-Analytics
pip install -r requirements.txt
```

### 2. Optional: Rebuild the local SQLite database from the original dataset
The raw dataset and generated SQLite database are **not included in this public repository** for privacy and repository-size reasons. To run in **Live SQLite Mode** with full dynamic filtering:

1. Place the extracted original dataset folder directly in the repository root as:
   `1797833337810-zippto_night_owl_v1.1/`
2. Run the reproducible pipeline in order:
```bash
python -m src.cleaning.copy_raw
python -m src.cleaning.clean_pipeline
python -m src.cleaning.build_db
python -m src.analysis.run_phase3
python -m src.experiments.run_phase4
```

### 3. Run automated tests
```bash
python -m unittest discover -s tests -v
```
*(When the local SQLite database is absent, live-DB tests are skipped automatically while Demo Mode schema/rendering tests still execute.)*

### 4. Launch the dashboard
```bash
python -m streamlit run dashboard/app.py
```
- **With local SQLite DB:** runs in **Live SQLite (Read-Only)** mode with full interactive filtering across all metrics and charts.
- **Without local SQLite DB (e.g., Streamlit Community Cloud):** automatically falls back to **Aggregated Reports (Demo Mode)** using the committed, anonymized files under `reports/` and `data/processed/cleaning_audit_summary.json`.

---

## Testing and Validation

- **Automated test suite (`unittest` + Streamlit `AppTest`):** **`33 / 33` tests passing**:
  - `tests/test_cleaning_and_db.py` (`11` tests): raw SHA-256 verification, row conservation, PK uniqueness, duplicate audit log, city normalization, UTC count, QA exclusion, refund linkage, ₹20,60,800 fixed cost reconciliation, margin formulas, FK integrity, and `vw_experiment_itt`.
  - `tests/test_analysis_phase3.py` (`9` tests): SQL ↔ independent Pandas parity for all 12 questions, breakdown sums, and `store_night_performance.csv` join-fan-out regression check.
  - `tests/test_experiment_phase4.py` (`6` tests): `42,000` ITT denominator, SRM `χ²`, CI bounds & Holm monotonicity, bootstrap parity, weekly/city sums, and breakeven/MOV invariants.
  - `tests/test_dashboard.py` (`7` tests): Live SQLite parity, zero-order ITT retention across city filters, fixed-cost isolation, zero-PII enforcement, all 11 Plotly figures, **Live Mode + Demo Mode schema parity**, and `AppTest` rendering all 5 pages with **0 exceptions / 0 errors** in both modes.
- **Visual QA:** Verified on a live local Streamlit server across desktop (`1440×900`), tablet (`768×1024`), and mobile (`390×844`) viewports.

---

## Data Privacy and Security

- **Excluded via `.gitignore`:** original extracted dataset (`1797833337810-zippto_night_owl_v1.1/`), `data/raw/*`, `data/processed/*.db`, `data/processed/*.csv`, `.env*`, `.streamlit/secrets.toml`, temporary logs (`*.log`, `*.tmp`, `*.bak`, `logs/`), virtual environments, and `__pycache__/`.
- **Intentional exception:** `data/processed/cleaning_audit_summary.json` (`5.3 KB`) is tracked solely for Dashboard Page D Demo Mode and contains only aggregated counts and hashes (zero PII).
- **Zero PII in committed outputs:** Automated scans confirmed **0** customer IDs, rider IDs, emails, order IDs, secrets, API tokens, or local machine paths in committed code, reports, or CSV exports.

---

## Documentation and Reports

- [Dataset Inventory & Data Quality Audit](reports/dataset_inventory.md)
- [Phase 2 Cleaning Audit Log](reports/cleaning_audit.md)
- [Phase 3 Business Questions & Unit Economics](reports/business_questions_answers.md)
- [Phase 4 Free Delivery Experiment Evaluation](reports/experiment_results.md)
- [Phase 5 Dashboard Validation Report](reports/dashboard_validation.md)

---

## Limitations and Future Improvements

- **Pricing arm coverage:** The experiment tested only `₹0` vs `₹25` delivery fees; testing intermediate fees (e.g., `₹15`) or MOV-gated waivers requires a new randomized trial.
- **MOV simulation caveat:** Minimum Order Value scenarios assume static order volume and represent **upper-bound fee-recovery estimates**, not causal demand elasticities.
- **Conditional metrics:** Active-user frequency, repeat rate, and order-level AOV condition on post-randomization ordering behavior and carry potential selection bias compared with ITT metrics.
- **Experiment duration:** An 8-week horizon captured strong novelty decay through Week 16; longer follow-up is recommended for future pricing tests.
- **Cloud interactivity & future enhancements:** Hosting aggregated DuckDB/Parquet cubes (still PII-free) would unlock full city/week cross-filtering in Streamlit Cloud Demo Mode. On tablet widths (`768px`) with the sidebar pinned open, KPI badges sit tight until the sidebar is collapsed.
