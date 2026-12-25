# Zippto Night Owl Analytics — Dashboard Validation Report (Phase 5)

**Status:** Verified & Ready for Review (not pushed to GitHub or deployed yet)  
**App Entry Point:** `dashboard/app.py` (Streamlit `1.65.0` + Plotly `7.3.0`)

---

## 1. Dashboard Pages Built

| Page | File | Purpose |
|---|---|---|
| **A. Executive Overview** | `dashboard/app.py` | KPI strip (delivered orders, GMV/net GMV, AOV, night share, CM/order), Night vs Day comparison, Night & Day CM waterfalls, executive recommendation banner |
| **B. Night-Time Economics** | `dashboard/pages/1_Night_Time_Economics.py` | Interactive filters (city, date range, period, hour, week, arm), hourly volume & CM trend (hours 4–5 closed explicit), city-wise variable vs loaded CM, refund attribution audit, filtered waterfall, store-night break-even analysis |
| **C. Free Delivery Experiment** | `dashboard/pages/2_Free_Delivery_Experiment.py` | Causal ITT comparison (all 42,000 assigned users, variable CM only — no fixed-store cost artifact), SRM badge, weekly treatment effect & novelty trend (Wk 9–16), city heterogeneity forest plot, fee×lift heatmap, MOV & rollout scenarios, conditional active-user metrics clearly separated |
| **D. Data Quality** | `dashboard/pages/3_Data_Quality.py` | Raw → cleaned reconciliation waterfall (`340,249 → 316,981`), duplicate audit table, UTC conversion count, city normalization table, refund attribution proof, step-by-step cleaning log |
| **E. Business Questions** | `dashboard/pages/4_Business_Questions.py` | Searchable interactive cards for all 12 `questions.md` items with headline answers, supporting data tables, and exact standalone SQL query source (`sql/q01_*.sql`–`sql/q12_*.sql`) |

---

## 2. Genuine Bug Caught & Fixed During Validation

- **Bug detected by `tests.test_dashboard.test_03_filters_preserve_denominators_and_sums`:**  
  `store_nights LEFT JOIN delivered_orders` (1:many) caused join fan-out, inflating `SUM(store_nights)` from **`896`** to **`29,343`** (and inflating `SUM(fixed_store_cost)` and `SUM(night_orders)`) in **both** `dashboard/data_loader.py:query_filtered_store_nights` and Phase 3's `src/analysis/deep_dive_breakdowns.py:store_night_performance`.
- **Fix applied:** Rewrote both queries to aggregate `delivered_orders` in a `night_agg` CTE grouped by `(store_id, ist_date)` before left-joining `store_nights`. Regenerated `reports/analysis/store_night_performance.csv` and added regression assertions in `tests/test_analysis_phase3.py`.
- **Verified post-fix totals:** `16` stores, **`896`** store-nights, **`29,343`** night orders, **`₹2,060,800.00`** fixed night-store cost.

---

## 3. Automated Test Suite Results

Executed: `python -m unittest discover -s tests -v` — **`31 / 31` tests passed (`OK`)** in `31.31s`.

| Test Module | Tests | Status | Key Guarantees Verified |
|---|---:|---|---|
| `tests/test_cleaning_and_db.py` | 11 | **PASS** | SHA-256 raw manifest, row conservation (`340,249`), zero dup PKs, duplicate audit log, city normalization, UTC count (`102,224`), test exclusion, refund 1:1 attribution, `₹20,60,800` fixed store cost, margin formulas, FK integrity & `vw_experiment_itt` |
| `tests/test_analysis_phase3.py` | 9 | **PASS** | SQL ↔ Pandas parity for Q01–Q12, city/hourly/weekly/frequency sum reconciliation, `store_night_performance.csv` fan-out regression check |
| `tests/test_experiment_phase4.py` | 6 | **PASS** | ITT `42,000` denominator, Q12 parity, SRM `χ²` exactness, 95% CI bounds & Holm monotonicity, bootstrap parity, weekly/city sums, breakeven & MOV invariants |
| `tests/test_dashboard.py` | 5 | **PASS** | Live SQLite ↔ Phase 3 parity, ITT zero-order retention across city filters, fixed-cost isolation from experiment arms, filter denominator integrity, all 11 Plotly figure builders, Streamlit `AppTest` rendering all 5 pages with **0 exceptions / 0 errors** |

---

## 4. Launch, Privacy & Deployment Checks

- **Live headless server check:** `streamlit run dashboard/app.py --server.headless true --server.port 8599`
  - `/_stcore/health`: **HTTP 200 (`ok`)**
  - `/`: **HTTP 200 (`6,463 bytes`)**
  - Temporary server cleanly terminated after verification.
- **PII audit (`reports/analysis/*.csv`, `reports/experiment/*.csv`):** **0 hits** for `customer_id`, `email`, `phone`, `address`, `name`, or `rider_id`.
- **Dashboard query PII guard:** `dashboard/data_loader.py` returns strictly aggregated views (verified by `_assert_no_pii` in `tests/test_dashboard.py`).
- **Hardcoded Windows paths scan (`src/`, `sql/`, `tests/`, `dashboard/`):** **0 hits**.
- **`.gitignore` check:** Excludes original raw dataset folder (`1797833337810-zippto_night_owl_v1.1/`), `data/raw/*`, `data/processed/*.db`, `data/processed/*.csv`, and `.env` / secrets.
- **Streamlit Community Cloud readiness:** App automatically detects when `data/processed/zippto_night_owl.db` is absent and falls back cleanly to aggregated, anonymized CSV/JSON exports in `reports/` (`Demo Mode`).
- **No push or deployment performed**, pending user review.
