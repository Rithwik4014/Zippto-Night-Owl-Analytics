"""Run the complete Phase 3 analysis pipeline from the read-only SQLite database."""
from __future__ import annotations

import json

from src.analysis.business_questions import (
    run_all_business_questions,
    write_business_questions_report,
)
from src.analysis.deep_dive_breakdowns import run_breakdowns


def main() -> None:
    q_results = run_all_business_questions()
    b_results = run_breakdowns()
    report_path = write_business_questions_report(q_results, b_results)

    print(f"Generated {len(q_results)} Q-CSVs and {len(b_results)} breakdown CSVs.")
    print(f"Wrote report: {report_path}")
    print("\n--- KEY HEADLINE OUTPUTS ---")
    for name in [
        "q01_delivered_orders",
        "q02_net_gmv_by_city",
        "q03_night_order_share",
        "q04_aov_night_vs_day",
        "q05_on_time_pct",
        "q06_contribution_margin",
        "q07_worst_city_night_cm",
        "q08_night_repeat_rate",
        "q09_refund_rate",
        "q10_duplicates_removed",
        "q11_utc_raw_rows",
        "q12_experiment_lift",
    ]:
        print(f"\n[{name}]")
        print(q_results[name].to_string(index=False))

    print("\n[refund_attribution_comparison]")
    print(b_results["refund_attribution_comparison"].to_string(index=False))

    print("\n[unit_economics_summary]")
    print(b_results["unit_economics_summary"][[
        "period", "orders", "gross_gmv", "refund_gmv_negative", "net_gmv",
        "net_revenue_pre_refund", "net_revenue_refund_adj", "rider_cost",
        "packaging_cost", "fixed_night_store_cost", "cm_pre_refund", "cm_refund_adj",
        "cm_pre_refund_per_order", "cm_refund_adj_per_order",
    ]].to_string(index=False))


if __name__ == "__main__":
    main()
