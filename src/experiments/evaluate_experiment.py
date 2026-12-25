"""Phase 4: Formal evaluation of the Zippto Night Owl free-delivery experiment."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

from src.analysis.db_utils import get_readonly_connection, run_sql_file
from src.cleaning.config import DB_PATH, PROJECT_ROOT, RAW_DIR, SQL_DIR, load_cost_sheet
from src.experiments.scenarios import compute_profitability_scenarios
from src.experiments.stats_helpers import (
    bootstrap_diff_ci,
    cluster_robust_diff_summary,
    proportion_test_summary,
    srm_chisquare_test,
    welch_ttest_summary,
)

EXPERIMENT_REPORTS_DIR = PROJECT_ROOT / "reports" / "experiment"


def evaluate_experiment(
    db_path: Path = DB_PATH,
    sql_dir: Path = SQL_DIR,
    out_dir: Path = EXPERIMENT_REPORTS_DIR,
) -> Dict[str, Any]:
    """Run all 10 required Phase 4 statistical analyses on SQLite ITT data."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cost_sheet = load_cost_sheet(RAW_DIR)

    conn = get_readonly_connection(db_path)
    try:
        user_itt = run_sql_file(conn, "exp_user_level_itt.sql", sql_dir=sql_dir)
        weekly_sql = run_sql_file(conn, "exp_weekly_effects.sql", sql_dir=sql_dir)
        city_sql = run_sql_file(conn, "exp_city_effects.sql", sql_dir=sql_dir)
        night_orders = run_sql_file(conn, "exp_order_level_night.sql", sql_dir=sql_dir)
    finally:
        conn.close()

    # Sanity check: ITT must include all 42,000 assigned users (zero-order users included).
    assert len(user_itt) == 42_000, f"Expected 42,000 assigned users, got {len(user_itt)}"
    assert user_itt["customer_id"].nunique() == 42_000

    fd = user_itt.loc[user_itt["experiment_group"] == "free_delivery"]
    ct = user_itt.loc[user_itt["experiment_group"] == "control"]
    fd_orders = night_orders.loc[night_orders["experiment_group"] == "free_delivery"]
    ct_orders = night_orders.loc[night_orders["experiment_group"] == "control"]

    # 0. Phase 3 metric verification (15,754 / 13,589 = TOTAL orders, NOT unique customers!)
    metric_verification = {
        "free_delivery": {
            "assigned_users": int(len(fd)),
            "unique_ordering_customers": int(fd["night_converted"].sum()),
            "zero_order_users": int((fd["night_orders"] == 0).sum()),
            "total_night_orders": int(fd["night_orders"].sum()),
            "conversion_rate_pct": round(100.0 * float(fd["night_converted"].mean()), 4),
            "orders_per_assigned_user": round(float(fd["night_orders"].mean()), 6),
            "orders_per_active_customer": round(float(fd["night_orders"].sum() / fd["night_converted"].sum()), 4),
            "aov_gross_gmv": round(float(fd_orders["gmv"].mean()), 2),
            "aov_net_gmv": round(float(fd_orders["net_gmv"].mean()), 2),
            "avg_delivery_fee_per_order": round(float(fd_orders["delivery_fee"].mean()), 2),
            "var_cm_refund_adj_per_assigned_user": round(float(fd["night_cm_refund_adj_excl_store"].mean()), 4),
            "loaded_cm_refund_adj_per_assigned_user": round(float(fd["night_cm_refund_adj"].mean()), 4),
        },
        "control": {
            "assigned_users": int(len(ct)),
            "unique_ordering_customers": int(ct["night_converted"].sum()),
            "zero_order_users": int((ct["night_orders"] == 0).sum()),
            "total_night_orders": int(ct["night_orders"].sum()),
            "conversion_rate_pct": round(100.0 * float(ct["night_converted"].mean()), 4),
            "orders_per_assigned_user": round(float(ct["night_orders"].mean()), 6),
            "orders_per_active_customer": round(float(ct["night_orders"].sum() / ct["night_converted"].sum()), 4),
            "aov_gross_gmv": round(float(ct_orders["gmv"].mean()), 2),
            "aov_net_gmv": round(float(ct_orders["net_gmv"].mean()), 2),
            "avg_delivery_fee_per_order": round(float(ct_orders["delivery_fee"].mean()), 2),
            "var_cm_refund_adj_per_assigned_user": round(float(ct["night_cm_refund_adj_excl_store"].mean()), 4),
            "loaded_cm_refund_adj_per_assigned_user": round(float(ct["night_cm_refund_adj"].mean()), 4),
        },
        "interpretation": (
            "15,754 (free_delivery) and 13,589 (control) are TOTAL delivered post-launch night orders, "
            "NOT unique ordering customers. Unique ordering customers are 4,542 (21.53% conversion) "
            "and 4,426 (21.18% conversion), respectively."
        ),
    }

    # 1. Sample Ratio Mismatch (SRM) overall & per city
    srm_overall = srm_chisquare_test(len(fd), len(ct), expected_treat_share=0.5)
    srm_city_rows = []
    for city, grp in user_itt.groupby("city"):
        nt = int((grp["experiment_group"] == "free_delivery").sum())
        nc = int((grp["experiment_group"] == "control").sum())
        row = srm_chisquare_test(nt, nc, 0.5)
        row["city"] = city
        srm_city_rows.append(row)
    srm_by_city = pd.DataFrame(srm_city_rows)[
        ["city", "n_free_delivery", "n_control", "total_assigned",
         "observed_share_free_delivery", "chi2_stat", "p_value", "srm_detected_p_lt_0_001"]
    ]
    srm_by_city.to_csv(out_dir / "srm_by_city.csv", index=False)

    # 2. Randomization Balance Checks (city chi-square + pre-launch covariates + SMDs)
    ct_city = pd.crosstab(user_itt["experiment_group"], user_itt["city"])
    chi2_city, p_city, dof_city, _ = stats.chi2_contingency(ct_city)
    balance_rows = []
    for col, label in [
        ("tenure_days_at_launch", "Tenure at launch (days)"),
        ("pre_orders", "Pre-launch orders (Wk 1-8)"),
        ("pre_gmv", "Pre-launch gross GMV (₹)"),
        ("pre_discount", "Pre-launch discount (₹)"),
        ("pre_delivery_fee", "Pre-launch delivery fee (₹)"),
        ("pre_on_time_orders", "Pre-launch on-time orders"),
        ("pre_refunded_orders", "Pre-launch refunded orders"),
        ("pre_cm_refund_adj", "Pre-launch CM refund-adj (₹)"),
    ]:
        res = welch_ttest_summary(fd[col], ct[col], label, include_mannwhitney=False)
        res["balanced_abs_smd_lt_0_05"] = bool(abs(res["cohens_d"]) < 0.05)
        balance_rows.append(res)
    balance_df = pd.DataFrame(balance_rows)
    balance_df.to_csv(out_dir / "randomization_balance.csv", index=False)

    # 3. Conversion Rate Comparison (two-proportion z-test + Wilson CIs)
    conv_res = proportion_test_summary(
        int(fd["night_converted"].sum()),
        len(fd),
        int(ct["night_converted"].sum()),
        len(ct),
        "Post-launch night conversion rate (≥1 order)",
    )

    # 4. Primary & Secondary ITT User-Level Metrics (all 42,000 assigned users)
    itt_metrics = [
        welch_ttest_summary(fd["night_orders"], ct["night_orders"], "Night orders / assigned user (PRIMARY)"),
        welch_ttest_summary(fd["night_gmv"], ct["night_gmv"], "Night gross GMV / assigned user (₹)"),
        welch_ttest_summary(fd["night_net_gmv"], ct["night_net_gmv"], "Night net GMV / assigned user (₹)"),
        welch_ttest_summary(fd["night_delivery_fee"], ct["night_delivery_fee"], "Night delivery fee / assigned user (₹)"),
        welch_ttest_summary(fd["night_cm_pre_refund_excl_store"], ct["night_cm_pre_refund_excl_store"], "Night var CM pre-refund / user excl. store (₹)"),
        welch_ttest_summary(fd["night_cm_refund_adj_excl_store"], ct["night_cm_refund_adj_excl_store"], "Night var CM refund-adj / user excl. store (₹) [CAUSAL]"),
        welch_ttest_summary(fd["night_cm_pre_refund"], ct["night_cm_pre_refund"], "Night loaded CM pre-refund / user incl. store (₹) [ARTIFACT*]"),
        welch_ttest_summary(fd["night_cm_refund_adj"], ct["night_cm_refund_adj"], "Night loaded CM refund-adj / user incl. store (₹) [ARTIFACT*]"),
        welch_ttest_summary(fd["post_day_orders"], ct["post_day_orders"], "Post-launch DAY orders / user [SPILLOVER]"),
        welch_ttest_summary(fd["post_day_gmv"], ct["post_day_gmv"], "Post-launch DAY GMV / user (₹) [SPILLOVER]"),
        welch_ttest_summary(fd["post_total_orders"], ct["post_total_orders"], "Post-launch TOTAL (day+night) orders / user"),
        welch_ttest_summary(fd["post_total_cm_excl_store"], ct["post_total_cm_excl_store"], "Post-launch TOTAL var CM / user excl. store (₹)"),
    ]
    # Add Holm-Bonferroni adjusted p-values across the ITT metric family.
    pvals = [r["p_value"] for r in itt_metrics]
    _, p_holm, _, _ = multipletests(pvals, method="holm")
    for r, ph in zip(itt_metrics, p_holm):
        r["p_value_holm"] = float(ph)
        r["significant_holm_0_05"] = bool(ph < 0.05)
    itt_df = pd.DataFrame(itt_metrics)
    itt_df.to_csv(out_dir / "itt_user_metrics_comparison.csv", index=False)

    # Non-parametric bootstrap 95% CIs for key skewed metrics
    boot_rows = []
    for col, label in [
        ("night_orders", "Night orders / assigned user"),
        ("night_gmv", "Night gross GMV / assigned user (₹)"),
        ("night_cm_refund_adj_excl_store", "Night var CM refund-adj / user excl. store (₹)"),
        ("night_cm_refund_adj", "Night loaded CM refund-adj / user incl. store (₹)"),
    ]:
        b_mean, b_lo, b_hi = bootstrap_diff_ci(
            fd[col].to_numpy(dtype=float),
            ct[col].to_numpy(dtype=float),
            n_boot=2000,
            seed=42,
        )
        boot_rows.append(
            {
                "metric": label,
                "boot_reps": 2000,
                "boot_mean_diff": round(b_mean, 6),
                "boot_ci_95_low": round(b_lo, 6),
                "boot_ci_95_high": round(b_hi, 6),
            }
        )
    boot_df = pd.DataFrame(boot_rows)
    boot_df.to_csv(out_dir / "bootstrap_cis.csv", index=False)

    # 5. Conditional Active-User Frequency & Repeat Rate (selection caveat: NOT ITT!)
    fd_act = fd.loc[fd["night_converted"] == 1]
    ct_act = ct.loc[ct["night_converted"] == 1]
    freq_res = welch_ttest_summary(
        fd_act["night_orders"], ct_act["night_orders"],
        "Orders per active night user (CONDITIONAL — not ITT)",
    )
    repeat_res = proportion_test_summary(
        int((fd_act["night_orders"] >= 2).sum()),
        len(fd_act),
        int((ct_act["night_orders"] >= 2).sum()),
        len(ct_act),
        "Night repeat rate >=2 orders (CONDITIONAL — not ITT)",
    )
    pd.DataFrame([freq_res]).to_csv(out_dir / "conditional_frequency.csv", index=False)

    # 5b. Order-level Comparisons with Customer Cluster-Robust Standard Errors
    order_level_rows = [
        cluster_robust_diff_summary(night_orders, "gmv", "experiment_group", "free_delivery", "customer_id", "AOV gross GMV (₹, cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "net_gmv", "experiment_group", "free_delivery", "customer_id", "AOV net GMV (₹, cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "discount", "experiment_group", "free_delivery", "customer_id", "Discount per order (₹, cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "delivery_fee", "experiment_group", "free_delivery", "customer_id", "Delivery fee per order (₹, compliance)"),
        cluster_robust_diff_summary(night_orders, "is_on_time", "experiment_group", "free_delivery", "customer_id", "On-time indicator (0/1, cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "has_refund", "experiment_group", "free_delivery", "customer_id", "Refunded order indicator (0/1, cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "delivered_minutes", "experiment_group", "free_delivery", "customer_id", "Delivered minutes (cluster-robust)"),
        cluster_robust_diff_summary(night_orders, "cm_refund_adj_excl_store", "experiment_group", "free_delivery", "customer_id", "Var CM refund-adj per order excl. store (₹)"),
    ]
    order_level_df = pd.DataFrame(order_level_rows)
    order_level_df.to_csv(out_dir / "order_level_cluster_robust.csv", index=False)

    # 6. Proportion comparisons table (ITT conversion + conditional repeat + compliance check)
    compliance = {
        "free_delivery_fee_values": {str(k): int(v) for k, v in fd_orders["delivery_fee"].value_counts().sort_index().to_dict().items()},
        "control_fee_values": {str(k): int(v) for k, v in ct_orders["delivery_fee"].value_counts().sort_index().to_dict().items()},
        "free_delivery_promo_usage": {str(k): int(v) for k, v in fd_orders["promo_code"].value_counts().to_dict().items()},
        "control_promo_usage": {str(k): int(v) for k, v in ct_orders["promo_code"].value_counts().to_dict().items()},
    }
    pd.DataFrame([conv_res, repeat_res]).to_csv(out_dir / "proportion_tests.csv", index=False)

    # 7. CUPED-adjusted sensitivity check on night_orders using pre_orders covariate
    # (Variance reduction check using orthogonal pre-experiment covariate.)
    theta = float(
        np.cov(user_itt["night_orders"], user_itt["pre_orders"], ddof=1)[0, 1]
        / np.var(user_itt["pre_orders"], ddof=1)
    )
    pre_mean = float(user_itt["pre_orders"].mean())
    user_itt["night_orders_cuped"] = user_itt["night_orders"] - theta * (user_itt["pre_orders"] - pre_mean)
    cuped_res = welch_ttest_summary(
        user_itt.loc[user_itt["experiment_group"] == "free_delivery", "night_orders_cuped"],
        user_itt.loc[user_itt["experiment_group"] == "control", "night_orders_cuped"],
        "Night orders / user (CUPED-adjusted by pre_orders)",
        include_mannwhitney=False,
    )
    raw_var = float(user_itt["night_orders"].var(ddof=1))
    cuped_var = float(user_itt["night_orders_cuped"].var(ddof=1))
    cuped_res["theta"] = round(theta, 6)
    cuped_res["variance_reduction_pct"] = round(100.0 * (1.0 - cuped_var / raw_var), 2)
    pd.DataFrame([cuped_res]).to_csv(out_dir / "cuped_sensitivity.csv", index=False)

    # 8. Weekly Treatment-Effect Analysis (Weeks 9-16) & Novelty Effect Test
    # Build weekly user-level order matrix via SQLite order table so SEs & p-values are exact per week.
    wk_rows = []
    for wk in sorted(night_orders["week_num"].unique()):
        wk_ord = night_orders.loc[night_orders["week_num"] == wk]
        wk_cnts = wk_ord.groupby("customer_id")["order_id"].count()
        wk_cm = wk_ord.groupby("customer_id")["cm_refund_adj_excl_store"].sum()
        wk_fd_o = user_itt.loc[user_itt["experiment_group"] == "free_delivery", "customer_id"].map(wk_cnts).fillna(0)
        wk_ct_o = user_itt.loc[user_itt["experiment_group"] == "control", "customer_id"].map(wk_cnts).fillna(0)
        wk_fd_cm = user_itt.loc[user_itt["experiment_group"] == "free_delivery", "customer_id"].map(wk_cm).fillna(0.0)
        wk_ct_cm = user_itt.loc[user_itt["experiment_group"] == "control", "customer_id"].map(wk_cm).fillna(0.0)

        r_o = welch_ttest_summary(wk_fd_o, wk_ct_o, f"Week {wk}", include_mannwhitney=False)
        r_conv = proportion_test_summary(
            int((wk_fd_o > 0).sum()), len(wk_fd_o),
            int((wk_ct_o > 0).sum()), len(wk_ct_o),
            f"Week {wk} conv",
        )
        r_cm = welch_ttest_summary(wk_fd_cm, wk_ct_cm, f"Week {wk} var CM", include_mannwhitney=False)
        wk_meta = weekly_sql.loc[weekly_sql["week_num"] == wk].iloc[0]
        wk_rows.append(
            {
                "week_num": int(wk),
                "week_index_post_launch": int(wk - 8),
                "week_start_date": str(wk_meta["week_start_date"]),
                "week_end_date": str(wk_meta["week_end_date"]),
                "fd_orders": int(wk_fd_o.sum()),
                "ctrl_orders": int(wk_ct_o.sum()),
                "fd_orders_per_user": r_o["mean_treat"],
                "ctrl_orders_per_user": r_o["mean_ctrl"],
                "diff_orders_per_user": r_o["diff_treat_minus_ctrl"],
                "ci_95_low": r_o["ci_95_low"],
                "ci_95_high": r_o["ci_95_high"],
                "pct_lift_vs_ctrl": r_o["pct_lift_vs_ctrl"],
                "p_value": r_o["p_value"],
                "conv_diff_pp": r_conv["diff_pp"],
                "conv_p_value": r_conv["p_value"],
                "var_cm_diff_per_user": r_cm["diff_treat_minus_ctrl"],
            }
        )
    weekly_te_df = pd.DataFrame(wk_rows)
    weekly_te_df.to_csv(out_dir / "weekly_treatment_effects.csv", index=False)
    weekly_sql.to_csv(out_dir / "weekly_arm_panel.csv", index=False)

    # Novelty effect linear trend test on weekly abs diff & % lift (Weeks 1..8 post-launch)
    X_wk = sm.add_constant(weekly_te_df["week_index_post_launch"])
    ols_abs = sm.OLS(weekly_te_df["diff_orders_per_user"], X_wk).fit()
    ols_pct = sm.OLS(weekly_te_df["pct_lift_vs_ctrl"], X_wk).fit()
    novelty_test = {
        "early_weeks_9_10_avg_lift_pct": round(float(weekly_te_df.loc[weekly_te_df["week_num"].isin([9, 10]), "pct_lift_vs_ctrl"].mean()), 2),
        "mid_weeks_11_14_avg_lift_pct": round(float(weekly_te_df.loc[weekly_te_df["week_num"].isin([11, 12, 13, 14]), "pct_lift_vs_ctrl"].mean()), 2),
        "late_weeks_15_16_avg_lift_pct": round(float(weekly_te_df.loc[weekly_te_df["week_num"].isin([15, 16]), "pct_lift_vs_ctrl"].mean()), 2),
        "slope_abs_diff_per_week": round(float(ols_abs.params["week_index_post_launch"]), 6),
        "slope_abs_diff_p_value": float(ols_abs.pvalues["week_index_post_launch"]),
        "slope_pct_lift_per_week": round(float(ols_pct.params["week_index_post_launch"]), 4),
        "slope_pct_lift_p_value": float(ols_pct.pvalues["week_index_post_launch"]),
        "novelty_effect_detected_p_lt_0_05": bool(ols_pct.pvalues["week_index_post_launch"] < 0.05 and ols_pct.params["week_index_post_launch"] < 0),
    }

    # 9. City Heterogeneity & Treatment × City Interaction Test
    city_te_rows = []
    for city, grp in user_itt.groupby("city"):
        cfd = grp.loc[grp["experiment_group"] == "free_delivery"]
        cct = grp.loc[grp["experiment_group"] == "control"]
        ro = welch_ttest_summary(cfd["night_orders"], cct["night_orders"], city, include_mannwhitney=False)
        rcm = welch_ttest_summary(cfd["night_cm_refund_adj_excl_store"], cct["night_cm_refund_adj_excl_store"], f"{city} var CM", include_mannwhitney=False)
        rc = proportion_test_summary(int(cfd["night_converted"].sum()), len(cfd), int(cct["night_converted"].sum()), len(cct), f"{city} conv")
        city_te_rows.append(
            {
                "city": city,
                "assigned_fd": len(cfd),
                "assigned_ctrl": len(cct),
                "conv_fd_pct": rc["rate_treat_pct"],
                "conv_ctrl_pct": rc["rate_ctrl_pct"],
                "conv_diff_pp": rc["diff_pp"],
                "conv_p_value": rc["p_value"],
                "orders_user_fd": ro["mean_treat"],
                "orders_user_ctrl": ro["mean_ctrl"],
                "orders_diff": ro["diff_treat_minus_ctrl"],
                "orders_ci_95_low": ro["ci_95_low"],
                "orders_ci_95_high": ro["ci_95_high"],
                "pct_lift_vs_ctrl": ro["pct_lift_vs_ctrl"],
                "orders_p_value": ro["p_value"],
                "var_cm_diff_per_user": rcm["diff_treat_minus_ctrl"],
                "var_cm_p_value": rcm["p_value"],
            }
        )
    city_te_df = pd.DataFrame(city_te_rows).sort_values("pct_lift_vs_ctrl", ascending=False)
    city_te_df.to_csv(out_dir / "city_treatment_effects.csv", index=False)
    city_sql.to_csv(out_dir / "city_arm_panel.csv", index=False)

    # Joint F-test of treatment × city interaction (heterogeneity check)
    user_itt["treat"] = (user_itt["experiment_group"] == "free_delivery").astype(int)
    model_red = smf.ols("night_orders ~ treat + C(city)", data=user_itt).fit()
    model_full = smf.ols("night_orders ~ treat * C(city)", data=user_itt).fit()
    f_stat, f_pval, f_df_diff = model_full.compare_f_test(model_red)
    heterogeneity_test = {
        "interaction_f_stat": round(float(f_stat), 4),
        "interaction_df_diff": int(f_df_diff),
        "interaction_p_value": float(f_pval),
        "significant_heterogeneity_p_lt_0_05": bool(f_pval < 0.05),
    }

    # 10. Profitability Scenarios & Sensitivity Analysis
    scenarios = compute_profitability_scenarios(
        user_itt=user_itt,
        night_orders_df=night_orders,
        margin_rate=float(cost_sheet["gross_margin_on_goods"]),
        packaging_cost=float(cost_sheet["packaging_cost_per_order"]),
        rider_cost_night=58.0,
        fixed_store_cost_total=2_060_800.0,
        total_store_nights=896,
    )
    for name, df in scenarios.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)

    summary: Dict[str, Any] = {
        "metric_verification": metric_verification,
        "srm_overall": srm_overall,
        "city_balance_chi2": {
            "chi2_stat": round(float(chi2_city), 4),
            "dof": int(dof_city),
            "p_value": float(p_city),
            "balanced_p_ge_0_05": bool(p_city >= 0.05),
        },
        "compliance": compliance,
        "conversion_test": conv_res,
        "conditional_frequency_test": freq_res,
        "conditional_repeat_test": repeat_res,
        "cuped_sensitivity": cuped_res,
        "novelty_test": novelty_test,
        "heterogeneity_test": heterogeneity_test,
        "primary_itt": itt_df.iloc[0].to_dict(),
        "var_cm_causal_itt": itt_df.iloc[5].to_dict(),
        "loaded_cm_artifact_itt": itt_df.iloc[7].to_dict(),
        "day_spillover_itt": itt_df.iloc[8].to_dict(),
        "total_orders_itt": itt_df.iloc[10].to_dict(),
    }
    (out_dir / "experiment_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return {
        "summary": summary,
        "srm_by_city": srm_by_city,
        "balance_df": balance_df,
        "itt_df": itt_df,
        "boot_df": boot_df,
        "order_level_df": order_level_df,
        "weekly_te_df": weekly_te_df,
        "city_te_df": city_te_df,
        "scenarios": scenarios,
    }
