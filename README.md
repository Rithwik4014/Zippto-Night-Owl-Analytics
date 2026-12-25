# 🦉 Zippto Night Owl Analytics

**India AI Open — Round 2 (Data Analyst — Build)**  
*Are Zippto's midnight-to-4:00 AM IST grocery delivery operations profitable — and should Zippto roll out unconditional free night delivery?*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Charts-Plotly-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

> **Live Dashboard Link:** `[Add Streamlit Community Cloud URL after deployment]`

---

## Executive Summary

| Key Finding | Verified Result | Business Impact |
|---|---|---|
| **Night Owl Profitability (Wk 9–16)** | **−₹24.36 / order** refund-adj (**−₹7,14,893** total) | Unprofitable at current network density (`32.75` vs `38.90` break-even orders/store-night at ₹25 fee) |
| **Daytime Profitability (Wk 9–16)** | **+₹94.88 / order** refund-adj (**+₹1.37 Cr** total) | Strong core daytime economics |
| **Worst vs Best Night City** | **Hyderabad −₹54.67/ord** vs **Bengaluru −₹4.69/ord** | Lower nightly density inflates fixed store cost (`₹101.80` vs `₹51.16`/order) |
| **Top-2 Cities Scenario (₹25 fee)** | **39.67 orders/store-night → +₹16,116 profit** | Bengaluru + Mumbai turn Night Owl profitable without changing fees |
| **Free-Delivery Experiment (ITT)** | **+14.86% orders/user** (`p = 1.66e-10`), **−₹12.73 var CM/user** (`p = 7.31e-54`) | Waiving the ₹25 fee destroys variable margin faster than volume can recover |
| **Novelty Effect (Wk 9 → Wk 16)** | **+36.57% → −0.03%** (`slope −4.26%/wk`, `p = 0.0022`) | Order lift decayed completely to zero by Week 16 while fee losses persisted |

**Bottom-Line Recommendation:** **Do NOT roll out unconditional ₹0 free night delivery.** Retain the ₹25 fee (or test a conditional MOV / ₹15 fee), rationalize low-density night stores (Hyderabad & Gurugram), and reduce night rider costs toward ₹42–₹48/order.

---

## Methodology

1. **Read-Only Raw Preservation & Audit (`src/cleaning/copy_raw.py`):** Source files verified via SHA-256 and copied unchanged into `data/raw/` (excluded from Git).
2. **Deterministic Cleaning Pipeline (`src/cleaning/clean_pipeline.py`):**
   - Normalized 13 raw city spellings into 4 canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).
   - Converted `102,224` UTC (`legacy_pos`) timestamps to IST before deduplication.
   - Deduplicated `3,702` duplicate `order_id` rows (`1,133` exact + `2,569` format/spelling-only; `0` business conflicts) with a full audit log.
   - Removed `900` unique test/QA orders (`C_TEST_QA`, `gmv = ₹1.00`).
   - Attributed `10,005` unique refund rows 1:1 to parent `DELIVERED` orders via `base_order_id` while preserving refund event timestamps separately (preventing `₹1.38 L` misattribution).
   - Modeled all `896` post-launch store-nights (`16 night-enabled stores × 56 nights × ₹2,300 = ₹20,60,800.00`).
   - Computed both **pre-refund** and **refund-adjusted** contribution margins strictly from `cost_sheet.json` and `cost_rider_by_hour.csv` (zero double-counting).
3. **Normalized SQLite Database (`src/cleaning/build_db.py`, `sql/schema.sql`):** Primary/foreign keys enforced (`PRAGMA foreign_key_check = 0`), covering indexes, and CTE-based `vw_experiment_itt` view.
4. **12 Business Questions (`sql/q01_*.sql`–`sql/q12_*.sql`, `src/analysis/`):** Pure SQLite queries cross-validated against independent Python Pandas calculations.
5. **Formal Experiment Evaluation (`src/experiments/`):** Customer-level **Intention-to-Treat (ITT)** analysis across **all 42,000 assigned users** (including zero-order customers) using SciPy and Statsmodels: SRM χ², covariate balance, two-proportion z-tests, Welch *t*-tests, Holm-Bonferroni correction, bootstrap 95% CIs, CUPED sensitivity, customer cluster-robust OLS for order-level metrics, weekly novelty OLS trend, city interaction *F*-test, and fee×lift / MOV / breakeven scenarios.
6. **Interactive Dashboard (`dashboard/`):** Multi-page CFO-ready Streamlit + Plotly app reading SQLite in read-only mode locally (with graceful fallback to anonymized aggregated report CSVs on Streamlit Community Cloud). **Zero customer-level PII exposed.**

---

## Project Structure

```text
Zippto-Night-Owl-Analytics/
├── data/
│   ├── raw/                     # Local raw dataset copies (gitignored)
│   └── processed/               # Local cleaned CSVs & SQLite DB (gitignored)
├── sql/
│   ├── schema.sql               # Normalized SQLite DDL & vw_experiment_itt view
│   ├── q01_*.sql .. q12_*.sql   # Standalone queries for all 12 business questions
│   ├── breakdown_*.sql          # City, hourly, weekly, and frequency breakdowns
│   └── exp_*.sql                # Experiment ITT, weekly, city, and order-level SQL
├── src/
│   ├── cleaning/                # Raw copy/hash, cleaning pipeline, SQLite builder
│   ├── analysis/                # SQL runner, KPI reports, P&L breakdowns
│   └── experiments/             # SRM, balance, tests, CIs, novelty, scenarios
├── dashboard/
│   ├── app.py                   # Page A: Executive Overview
│   ├── data_loader.py           # Cached read-only SQLite + Cloud demo fallback
│   ├── charts.py                # Reusable Plotly visualizations
│   ├── styles.py                # CFO styling & INR formatting helpers
│   └── pages/
│       ├── 1_Night_Time_Economics.py
│       ├── 2_Free_Delivery_Experiment.py
│       ├── 3_Data_Quality.py
│       └── 4_Business_Questions.py
├── reports/
│   ├── dataset_inventory.md
│   ├── cleaning_audit.md
│   ├── business_questions_answers.md
│   ├── experiment_results.md
│   ├── dashboard_validation.md
│   ├── analysis/                # Aggregated, anonymized CSV outputs
│   └── experiment/              # Aggregated experiment CSV & JSON outputs
├── tests/                       # Automated validation suites (Phases 2–5)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Setup & Running Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional, if rebuilding from original dataset placed in repo root)
python -m src.cleaning.copy_raw
python -m src.cleaning.clean_pipeline
python -m src.cleaning.build_db
python -m src.analysis.run_phase3
python -m src.experiments.run_phase4

# 3. Run automated validation tests
python -m unittest discover -s tests -v

# 4. Launch the interactive Streamlit dashboard
python -m streamlit run dashboard/app.py
```

---

## Dashboard Screenshots

- `[Add screenshot: Executive Overview]`
- `[Add screenshot: Night-Time Economics & Break-Even]`
- `[Add screenshot: Free Delivery Experiment & Novelty Decay]`
- `[Add screenshot: Data Quality & Business Questions]`

---

## Deployment Notes (Streamlit Community Cloud)

- Raw datasets, `data/raw/*`, local `data/processed/*.db`, `data/processed/*.csv`, and `.env` files are strictly excluded via `.gitignore`.
- Set the Streamlit Community Cloud entry point to `dashboard/app.py`.
- When the local SQLite database is absent, the app automatically falls back to the committed, **fully aggregated and anonymized** outputs under `reports/analysis/` and `reports/experiment/`.
- **Note:** Interactive cross-filtering (city/date/hour/week/arm) requires the local SQLite DB; Demo Mode displays the complete pre-computed Phase 2–4 results cleanly with zero PII.

---

## Documentation Index

- [Dataset Inventory & Data Quality Audit](reports/dataset_inventory.md)
- [Phase 2 Cleaning Audit Log](reports/cleaning_audit.md)
- [Phase 3 Business Questions & Unit Economics](reports/business_questions_answers.md)
- [Phase 4 Free Delivery Experiment Evaluation](reports/experiment_results.md)
- [Phase 5 Dashboard Validation Report](reports/dashboard_validation.md)
