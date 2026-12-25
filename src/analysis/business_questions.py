"""Execute the 12 Zippto Night Owl business questions from standalone SQL files."""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd

from src.analysis.db_utils import (
    ANALYSIS_REPORTS_DIR,
    get_readonly_connection,
    run_sql_file,
)
from src.cleaning.config import DB_PATH, PROJECT_ROOT, SQL_DIR, load_cost_sheet, RAW_DIR

QUESTION_SQL_FILES: Dict[str, str] = {
    "q01_delivered_orders": "q01_delivered_orders.sql",
    "q02_net_gmv_by_city": "q02_net_gmv_by_city.sql",
    "q03_night_order_share": "q03_night_order_share.sql",
    "q04_aov_night_vs_day": "q04_aov_night_vs_day.sql",
    "q05_on_time_pct": "q05_on_time_pct.sql",
    "q06_contribution_margin": "q06_contribution_margin.sql",
    "q07_worst_city_night_cm": "q07_worst_city_night_cm.sql",
    "q08_night_repeat_rate": "q08_night_repeat_rate.sql",
    "q09_refund_rate": "q09_refund_rate.sql",
    "q10_duplicates_removed": "q10_duplicates_removed.sql",
    "q11_utc_raw_rows": "q11_utc_raw_rows.sql",
    "q12_experiment_lift": "q12_experiment_lift.sql",
}


def run_all_business_questions(
    db_path: Path = DB_PATH,
    sql_dir: Path = SQL_DIR,
    out_dir: Path = ANALYSIS_REPORTS_DIR,
) -> Dict[str, pd.DataFrame]:
    """Run Q01-Q12 SQL queries read-only against SQLite and export CSVs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, pd.DataFrame] = {}

    conn = get_readonly_connection(db_path)
    try:
        for key, sql_file in QUESTION_SQL_FILES.items():
            df = run_sql_file(conn, sql_file, sql_dir=sql_dir)
            df.to_csv(out_dir / f"{key}.csv", index=False)
            results[key] = df
    finally:
        conn.close()

    return results


def df_to_markdown_table(df: pd.DataFrame) -> str:
    """Render a DataFrame as a clean GitHub-flavored Markdown table without extra deps."""
    headers = list(df.columns)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for col in headers:
            val = row[col]
            if pd.isna(val):
                cells.append("")
            elif isinstance(val, float):
                cells.append(f"{val:,.4f}".rstrip("0").rstrip("."))
            elif isinstance(val, int):
                cells.append(f"{val:,}")
            else:
                cells.append(str(val))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_business_questions_report(
    results: Dict[str, pd.DataFrame],
    breakdowns: Dict[str, pd.DataFrame],
    report_path: Path = PROJECT_ROOT / "reports" / "business_questions_answers.md",
) -> Path:
    """Generate the complete, reproducible business_questions_answers.md report."""
    cost_sheet = load_cost_sheet(RAW_DIR)

    q01 = results["q01_delivered_orders"].iloc[0]
    q02 = results["q02_net_gmv_by_city"]
    q03 = results["q03_night_order_share"].iloc[0]
    q04 = results["q04_aov_night_vs_day"].set_index("period")
    q05 = results["q05_on_time_pct"].set_index("period")
    q06 = results["q06_contribution_margin"].set_index("period")
    q07 = results["q07_worst_city_night_cm"]
    q08 = results["q08_night_repeat_rate"].iloc[0]
    q09 = results["q09_refund_rate"].set_index("period")
    q10 = results["q10_duplicates_removed"].iloc[0]
    q11 = results["q11_utc_raw_rows"].iloc[0]
    q12 = results["q12_experiment_lift"].set_index("experiment_group")

    worst_city = q07.iloc[0]
    best_city = q07.iloc[-1]
    fd = q12.loc["free_delivery"]
    ctrl = q12.loc["control"]

    lines = [
        "# Zippto Night Owl Analytics — Business Questions Answers (Phase 3)",
        "",
        "**Source Database:** `data/processed/zippto_night_owl.db` (read-only SQLite URI mode)  ",
        "**All 12 standalone SQL queries:** [`sql/`](../sql/) | **Exported CSVs:** [`reports/analysis/`](analysis/)",
        "",
        "## Definitions, Formulas & Assumptions",
        "",
        "- **Night:** Orders placed between `00:00:00` and `03:59:59 IST` (`ist_hour IN (0, 1, 2, 3)`). Everything else is **day**.",
        "- **Since launch (post-launch window):** `2026-09-28 00:00:00 IST` through `2026-11-22 23:59:59 IST` (**56 nights** × **16 night-enabled stores** = **896 store-nights**; total fixed night-store cost = `896 × ₹2,300 = ₹20,60,800.00`).",
        "- **Cleaned data scope:** Deduplicated by `order_id` after city normalization and UTC→IST conversion; test/QA orders (`is_test = True`, `C_TEST_QA`) removed; `DELIVERED` orders only for order KPIs.",
        "- **Refund attribution:** Negative refund rows (`-R`) are linked 1:1 to parent `DELIVERED` orders via `base_order_id`, preserving `refund_event_at_ist` separately. Refunds are attributed to the **parent order's** placement timestamp and period (no double-counting).",
        f"- **Cost parameters (`cost_sheet.json`):** `gross_margin_on_goods = {cost_sheet['gross_margin_on_goods']}`, `packaging_cost_per_order = ₹{cost_sheet['packaging_cost_per_order']:.2f}`, `night_store_cost_per_store_per_night_inr = ₹{cost_sheet['night_store_cost_per_store_per_night_inr']:,.2f}`.",
        "- **Rider costs (`cost_rider_by_hour.csv`):** `₹58/order` (00–03 IST), `₹42/order` (04–05 & 22–23 IST), `₹34/order` (06–21 IST).",
        "- **Unit economics formulas:**",
        "  - `net_gmv = gmv + refund_gmv` *(where `refund_gmv <= 0`)*",
        "  - `net_revenue_pre_refund = 0.22 × (gmv − discount) + delivery_fee`",
        "  - `cm_pre_refund = net_revenue_pre_refund − rider_cost − packaging_cost − store_night_cost_allocated`",
        "  - `net_revenue_refund_adj = 0.22 × (net_gmv − discount) + delivery_fee`",
        "  - `cm_refund_adj = net_revenue_refund_adj − rider_cost − packaging_cost − store_night_cost_allocated`",
        "  - *Note:* `cm_pre_refund − cm_refund_adj == 0.22 × |refund_gmv|`. A conservative 100%-refund-GMV-loss sensitivity column is also reported in Q6 solely as a stress test.",
        "- **Experiment (Q12):** Intention-to-treat (ITT) denominator includes **all 42,000** assigned users in `experiment_assignment.csv`, including users with zero orders. *(Formal hypothesis tests, confidence intervals, SRM checks, and causal profitability belong to Phase 4.)*",
        "",
        "---",
        "",
        "## Executive Summary Table (All 12 Answers)",
        "",
        "| # | Question | Headline Answer | SQL File |",
        "|---:|---|---|---|",
        f"| 1 | Delivered orders after cleaning (all 16 weeks) | **{int(q01['delivered_orders_all_16w']):,}** ({int(q01['pre_launch_orders']):,} pre-launch; {int(q01['post_launch_orders']):,} post-launch) | `sql/q01_delivered_orders.sql` |",
        f"| 2 | Net GMV by city since launch (ranked) | 1. **{q02.iloc[0]['city']}** ₹{q02.iloc[0]['net_gmv']:,.2f} · 2. **{q02.iloc[1]['city']}** ₹{q02.iloc[1]['net_gmv']:,.2f} · 3. **{q02.iloc[2]['city']}** ₹{q02.iloc[2]['net_gmv']:,.2f} · 4. **{q02.iloc[3]['city']}** ₹{q02.iloc[3]['net_gmv']:,.2f} | `sql/q02_net_gmv_by_city.sql` |",
        f"| 3 | Night share of orders since launch | **{q03['night_share_pct']:.2f}%** ({int(q03['night_orders']):,} / {int(q03['total_orders_post_launch']):,}) | `sql/q03_night_order_share.sql` |",
        f"| 4 | AOV (gross GMV), night vs day since launch | Night: **₹{q04.loc['night', 'aov_gross_gmv']:,.2f}** · Day: **₹{q04.loc['day', 'aov_gross_gmv']:,.2f}** | `sql/q04_aov_night_vs_day.sql` |",
        f"| 5 | On-time %, night vs day since launch | Night: **{q05.loc['night', 'on_time_pct']:.2f}%** · Day: **{q05.loc['day', 'on_time_pct']:.2f}%** | `sql/q05_on_time_pct.sql` |",
        f"| 6 | Contribution margin / order, night vs day | Night: **₹{q06.loc['night', 'cm_per_order_refund_adj']:,.2f}** refund-adj (**₹{q06.loc['night', 'cm_per_order_pre_refund']:,.2f}** pre-refund) · Day: **₹{q06.loc['day', 'cm_per_order_refund_adj']:,.2f}** refund-adj (**₹{q06.loc['day', 'cm_per_order_pre_refund']:,.2f}** pre-refund) | `sql/q06_contribution_margin.sql` |",
        f"| 7 | Most negative CM / night order city | **{worst_city['city']}** (**₹{worst_city['cm_refund_adj_per_order']:,.2f}**/order refund-adj; **₹{worst_city['cm_pre_refund_per_order']:,.2f}** pre-refund) | `sql/q07_worst_city_night_cm.sql` |",
        f"| 8 | Night repeat rate (2+ orders since launch) | **{q08['night_repeat_rate_pct']:.2f}%** ({int(q08['repeat_customers_2plus']):,} / {int(q08['unique_night_customers']):,} active night customers) | `sql/q08_night_repeat_rate.sql` |",
        f"| 9 | Refund rate (refunded GMV % of GMV), night vs day | Night: **{q09.loc['night', 'refund_rate_gmv_pct']:.2f}%** · Day: **{q09.loc['day', 'refund_rate_gmv_pct']:.2f}%** | `sql/q09_refund_rate.sql` |",
        f"| 10 | Duplicate order rows removed | **{int(q10['duplicate_rows_removed']):,}** ({int(q10['exact_duplicates_removed']):,} exact + {int(q10['format_or_spelling_duplicates_removed']):,} format/spelling-only; 0 conflicts) | `sql/q10_duplicates_removed.sql` |",
        f"| 11 | Raw rows stamped in UTC | **{int(q11['raw_rows_stamped_in_utc']):,}** ({q11['utc_share_pct']:.2f}% of {int(q11['total_raw_rows_reconciled']):,} raw rows) | `sql/q11_utc_raw_rows.sql` |",
        f"| 12 | Experiment: night orders / assigned user & % lift | Free delivery: **{fd['night_orders_per_assigned_user']:.4f}** · Control: **{ctrl['night_orders_per_assigned_user']:.4f}** · Lift: **{fd['pct_lift_fd_vs_ctrl']:+.2f}%** | `sql/q12_experiment_lift.sql` |",
        "",
        "---",
        "",
        "## Detailed Results & Business Implications",
        "",
        "### Q1. Delivered Orders After Cleaning (All 16 Weeks)",
        df_to_markdown_table(results["q01_delivered_orders"]),
        "- **SQL Logic:** Counts rows in `delivered_orders` (deduplicated, non-test, `status = 'DELIVERED'`).",
        f"- **Implication:** Full 16-week span runs `{q01['min_date_ist']}` to `{q01['max_date_ist']}` IST, split evenly between pre-launch Weeks 1–8 (`{int(q01['pre_launch_orders']):,}`) and post-launch Weeks 9–16 (`{int(q01['post_launch_orders']):,}`).",
        "",
        "### Q2. Net GMV by City Since Launch (Ranked)",
        df_to_markdown_table(results["q02_net_gmv_by_city"]),
        "- **SQL Logic:** Aggregates `net_gmv = gmv + refund_gmv` for `is_post_launch = 1` grouped by normalized `city`, ranked descending with `RANK() OVER (...)`.",
        f"- **Implication:** {q02.iloc[0]['city']} and {q02.iloc[1]['city']} dominate scale, generating {q02.iloc[0]['net_gmv_share_pct'] + q02.iloc[1]['net_gmv_share_pct']:.2f}% of post-launch net GMV combined.",
        "",
        "### Q3. Share of Orders Since Launch That Are Night Orders (%)",
        df_to_markdown_table(results["q03_night_order_share"]),
        "- **SQL Logic:** Percentage of post-launch `delivered_orders` with `ist_hour IN (0, 1, 2, 3)`.",
        f"- **Implication:** Night Owl captures **{q03['night_share_pct']:.2f}%** of post-launch order volume during a 4-hour window (16.7% of daily clock hours), operating from only 16 of 28 stores.",
        "",
        "### Q4. Average Order Value (GMV): Night vs Day Since Launch",
        df_to_markdown_table(results["q04_aov_night_vs_day"]),
        "- **SQL Logic:** Computes mean gross GMV (`AVG(gmv)`), net GMV (`AVG(net_gmv)`), discount, and delivery fee by `period`.",
        f"- **Implication:** Night gross AOV (`₹{q04.loc['night', 'aov_gross_gmv']:,.2f}`) is **₹{q04.loc['night', 'aov_gross_gmv'] - q04.loc['day', 'aov_gross_gmv']:+,.2f}** vs day (`₹{q04.loc['day', 'aov_gross_gmv']:,.2f}`), while average discount is ₹{q04.loc['night', 'avg_discount']:,.2f} vs ₹{q04.loc['day', 'avg_discount']:,.2f}.",
        "",
        "### Q5. On-Time Delivery %: Night vs Day Since Launch",
        df_to_markdown_table(results["q05_on_time_pct"]),
        "- **SQL Logic:** Percentage of post-launch delivered orders where `delivered_minutes <= promised_minutes`.",
        f"- **Implication:** Night promises average {q05.loc['night', 'avg_promised_min']:.2f} min vs {q05.loc['day', 'avg_promised_min']:.2f} min day, yet on-time rate is **{q05.loc['night', 'on_time_pct']:.2f}%** (night) vs **{q05.loc['day', 'on_time_pct']:.2f}%** (day) — a **{q05.loc['night', 'on_time_pct'] - q05.loc['day', 'on_time_pct']:+.2f} pp** gap.",
        "",
        "### Q6. Contribution Margin per Order: Night vs Day Since Launch",
        df_to_markdown_table(results["q06_contribution_margin"]),
        "- **SQL Logic:** Applies `cost_sheet.json` and `cost_rider_by_hour.csv` definitions plus full `₹20,60,800.00` fixed night-store cost (896 store-nights).",
        f"- **Implication:** Night Owl **loses money** on both bases — **₹{q06.loc['night', 'cm_per_order_refund_adj']:,.2f}/order** refund-adjusted (**₹{q06.loc['night', 'total_cm_refund_adj']:,.2f}** total over 8 weeks) and **₹{q06.loc['night', 'cm_per_order_pre_refund']:,.2f}/order** pre-refund — driven by the `₹{q06.loc['night', 'store_cost_per_order']:,.2f}/order` fixed night-store burden plus higher rider cost (`₹{q06.loc['night', 'rider_cost_per_order']:,.2f}` vs `₹{q06.loc['day', 'rider_cost_per_order']:,.2f}`). Even excluding fixed store costs, night variable CM is `₹{q06.loc['night', 'cm_per_order_refund_adj_excl_store']:,.2f}/order` (vs day `₹{q06.loc['day', 'cm_per_order_refund_adj_excl_store']:,.2f}/order`).",
        "",
        "### Q7. City With Most Negative Contribution Margin per Night Order",
        df_to_markdown_table(results["q07_worst_city_night_cm"]),
        "- **SQL Logic:** Aggregates post-launch night orders per city and pairs with each city's fixed store-night cost (`4 stores × 56 nights × ₹2,300 = ₹5,15,200/city`).",
        f"- **Implication:** **{worst_city['city']}** has the worst unit economics at **₹{worst_city['cm_refund_adj_per_order']:,.2f}/night order** (₹{worst_city['total_cm_refund_adj']:,.2f} total loss), vs **{best_city['city']}** at **₹{best_city['cm_refund_adj_per_order']:,.2f}/night order** — primarily because lower night order density inflates fixed store cost per order to `₹{worst_city['store_cost_per_order']:,.2f}` (vs `₹{best_city['store_cost_per_order']:,.2f}` in {best_city['city']}).",
        "",
        "### Q8. Night Repeat Rate Since Launch",
        df_to_markdown_table(results["q08_night_repeat_rate"]),
        "- **SQL Logic:** Counts delivered post-launch night orders per `customer_id`; repeat rate = % with `>= 2` orders among customers with `>= 1` night order.",
        f"- **Implication:** **{q08['night_repeat_rate_pct']:.2f}%** of active night customers ordered 2+ times (averaging {q08['avg_night_orders_per_active_customer']:.2f} night orders per active user over 8 weeks).",
        "",
        "### Q9. Refund Rate (Refunded GMV as % of GMV): Night vs Day Since Launch",
        df_to_markdown_table(results["q09_refund_rate"]),
        "- **SQL Logic:** `-SUM(refund_gmv) / SUM(gmv) × 100`, where refunds are joined to their parent order's timestamp and period via `base_order_id`.",
        f"- **Implication:** Night refund rate (**{q09.loc['night', 'refund_rate_gmv_pct']:.2f}%** of GMV; **{q09.loc['night', 'refunded_order_rate_pct']:.2f}%** of orders) is **{q09.loc['night', 'refund_rate_gmv_pct'] - q09.loc['day', 'refund_rate_gmv_pct']:+.2f} pp** vs day (**{q09.loc['day', 'refund_rate_gmv_pct']:.2f}%** of GMV).",
        "",
        "### Q10. Duplicate Order Rows Removed",
        df_to_markdown_table(results["q10_duplicates_removed"]),
        "- **SQL Logic:** Reads `duplicate_audit_log` covering all 7,404 rows in duplicated `order_id` groups (retained = 1, removed = 0).",
        f"- **Implication:** Removed **{int(q10['duplicate_rows_removed']):,}** duplicate rows total (`{int(q10['non_test_duplicates_removed']):,}` non-test + `{int(q10['test_duplicates_removed']):,}` test). Zero groups had conflicting business fields once city names and IST timestamps were normalized.",
        "",
        "### Q11. Raw Rows Stamped in UTC",
        df_to_markdown_table(results["q11_utc_raw_rows"]),
        "- **SQL Logic:** Sums `was_utc` / `refund_was_utc` across all 5 mutually exclusive raw partitions in SQLite (`delivered_orders`, `refunds`, `cancelled_orders`, `test_orders_removed`, discarded `duplicate_audit_log`).",
        f"- **Implication:** Failing to convert those **{int(q11['raw_rows_stamped_in_utc']):,}** UTC (`legacy_pos`) rows to IST would misclassify evening vs midnight orders and distort both Q3 and Q6.",
        "",
        "### Q12. Free-Delivery Experiment (ITT): Night Orders per Assigned User & % Lift",
        df_to_markdown_table(results["q12_experiment_lift"]),
        "- **SQL Logic:** Queries `vw_experiment_itt` across **all 42,000 assigned users** (including zero-order customers).",
        f"- **Implication:** Free delivery lifted night orders per assigned user from **{ctrl['night_orders_per_assigned_user']:.4f}** to **{fd['night_orders_per_assigned_user']:.4f}** (**{fd['pct_lift_fd_vs_ctrl']:+.2f}%** lift), while average delivery fee fell from `₹{ctrl['avg_delivery_fee_per_order']:,.2f}` to `₹{fd['avg_delivery_fee_per_order']:,.2f}`. **Important caveat:** Formal statistical significance, confidence intervals, SRM check, and incremental profit/loss evaluation will be performed in Phase 4.",
        "",
        "---",
        "",
        "## Supplemental Breakdowns Exported to `reports/analysis/`",
        "",
        "- `breakdown_city_period.csv` — City × Night/Day unit economics & KPIs post-launch",
        "- `breakdown_hourly.csv` — Hour-by-hour (00–23 IST) post-launch performance",
        "- `breakdown_weekly.csv` — Weekly trends (Weeks 1–16, flagging Week 9 night launch)",
        "- `breakdown_order_frequency.csv` — Customer order-frequency buckets (night vs day)",
        "- `unit_economics_summary.csv` — Reconciled P&L waterfall (post-launch night vs day vs total)",
        "- `store_night_performance.csv` — Store-level post-launch night orders, density, and CM",
        "- `promo_code_breakdown.csv` — Promo code usage & discount impact (night vs day)",
        "- `refund_attribution_comparison.csv` — Demonstrates why parent-order attribution matters vs refund event timestamp",
    ]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path
