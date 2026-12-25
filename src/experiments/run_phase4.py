"""Entrypoint for Phase 4 formal free-delivery experiment evaluation."""
from __future__ import annotations

import json
import sys

from src.experiments.evaluate_experiment import evaluate_experiment
from src.experiments.report_writer import write_experiment_report


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = evaluate_experiment()
    report_path = write_experiment_report(res)
    s = res["summary"]
    print(f"Wrote report: {report_path}\n")
    print("METRIC VERIFICATION:")
    print(json.dumps(s["metric_verification"], indent=2))
    print("\nSRM OVERALL:")
    print(json.dumps(s["srm_overall"], indent=2))
    print("\nCITY BALANCE CHI2:")
    print(json.dumps(s["city_balance_chi2"], indent=2))
    print("\nCONVERSION TEST:")
    print(json.dumps(s["conversion_test"], indent=2))
    print("\nCONDITIONAL FREQUENCY & REPEAT:")
    print(json.dumps(s["conditional_frequency_test"], indent=2))
    print(json.dumps(s["conditional_repeat_test"], indent=2))
    print("\nCUPED SENSITIVITY:")
    print(json.dumps(s["cuped_sensitivity"], indent=2))
    print("\nNOVELTY TEST:")
    print(json.dumps(s["novelty_test"], indent=2))
    print("\nHETEROGENEITY TEST:")
    print(json.dumps(s["heterogeneity_test"], indent=2))
    print("\nITT TABLE:")
    print(res["itt_df"][["metric", "mean_treat", "mean_ctrl", "diff_treat_minus_ctrl", "ci_95_low", "ci_95_high", "pct_lift_vs_ctrl", "p_value", "p_value_holm"]].to_string(index=False))
    print("\nORDER-LEVEL CLUSTER-ROBUST TABLE:")
    print(res["order_level_df"][["metric", "mean_treat", "mean_ctrl", "diff_treat_minus_ctrl", "ci_95_low", "ci_95_high", "rel_lift_pct", "p_value"]].to_string(index=False))
    print("\nWEEKLY TREATMENT EFFECTS:")
    print(res["weekly_te_df"][["week_num", "fd_orders", "ctrl_orders", "diff_orders_per_user", "pct_lift_vs_ctrl", "p_value", "var_cm_diff_per_user"]].to_string(index=False))
    print("\nCITY TREATMENT EFFECTS:")
    print(res["city_te_df"][["city", "conv_fd_pct", "conv_ctrl_pct", "orders_user_fd", "orders_user_ctrl", "pct_lift_vs_ctrl", "orders_p_value", "var_cm_diff_per_user"]].to_string(index=False))
    print("\nROLLOUT SCENARIOS:")
    print(res["scenarios"]["rollout_scenarios"].to_string(index=False))
    print("\nBREAKEVEN MATRIX:")
    print(res["scenarios"]["breakeven_matrix"].to_string(index=False))


if __name__ == "__main__":
    main()
