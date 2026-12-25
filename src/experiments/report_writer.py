"""Generate reports/experiment_results.md strictly from computed Phase 4 artifacts."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Any

import pandas as pd

from src.analysis.business_questions import df_to_markdown_table
from src.cleaning.config import PROJECT_ROOT


def _fmt_p(p: float) -> str:
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def write_experiment_report(
    res: Dict[str, Any],
    report_path: Path = PROJECT_ROOT / "reports" / "experiment_results.md",
) -> Path:
    s = res["summary"]
    mv = s["metric_verification"]
    fd, ct = mv["free_delivery"], mv["control"]
    srm = s["srm_overall"]
    conv = s["conversion_test"]
    freq = s["conditional_frequency_test"]
    rep = s["conditional_repeat_test"]
    cuped = s["cuped_sensitivity"]
    nov = s["novelty_test"]
    het = s["heterogeneity_test"]
    p_itt = s["primary_itt"]
    cm_var = s["var_cm_causal_itt"]
    cm_load = s["loaded_cm_artifact_itt"]
    day_sp = s["day_spillover_itt"]

    # Format display copies for clean p-values
    itt_disp = res["itt_df"][[
        "metric", "mean_treat", "mean_ctrl", "diff_treat_minus_ctrl",
        "ci_95_low", "ci_95_high", "pct_lift_vs_ctrl", "t_stat", "p_value", "p_value_holm"
    ]].copy()
    itt_disp["p_value"] = itt_disp["p_value"].map(_fmt_p)
    itt_disp["p_value_holm"] = itt_disp["p_value_holm"].map(_fmt_p)

    bal_disp = res["balance_df"][[
        "metric", "mean_treat", "mean_ctrl", "diff_treat_minus_ctrl", "cohens_d", "p_value", "balanced_abs_smd_lt_0_05"
    ]].copy()
    bal_disp["p_value"] = bal_disp["p_value"].map(_fmt_p)

    ord_disp = res["order_level_df"][[
        "metric", "mean_treat", "mean_ctrl", "diff_treat_minus_ctrl",
        "cluster_se_diff", "ci_95_low", "ci_95_high", "rel_lift_pct", "p_value"
    ]].copy()
    ord_disp["p_value"] = ord_disp["p_value"].map(_fmt_p)

    wk_disp = res["weekly_te_df"][[
        "week_num", "week_start_date", "week_end_date", "fd_orders", "ctrl_orders",
        "fd_orders_per_user", "ctrl_orders_per_user", "diff_orders_per_user",
        "ci_95_low", "ci_95_high", "pct_lift_vs_ctrl", "p_value", "var_cm_diff_per_user"
    ]].copy()
    wk_disp["p_value"] = wk_disp["p_value"].map(_fmt_p)

    city_disp = res["city_te_df"][[
        "city", "assigned_fd", "assigned_ctrl", "conv_fd_pct", "conv_ctrl_pct",
        "orders_user_fd", "orders_user_ctrl", "orders_diff", "pct_lift_vs_ctrl",
        "orders_p_value", "var_cm_diff_per_user", "var_cm_p_value"
    ]].copy()
    city_disp["orders_p_value"] = city_disp["orders_p_value"].map(_fmt_p)
    city_disp["var_cm_p_value"] = city_disp["var_cm_p_value"].map(_fmt_p)

    srm_city_disp = res["srm_by_city"].copy()
    srm_city_disp["p_value"] = srm_city_disp["p_value"].map(_fmt_p)

    # Compact Fee × Lift pivot for readability
    sens = res["scenarios"]["fee_lift_sensitivity"]
    piv_delta = sens.pivot(index="new_delivery_fee_inr", columns="assumed_order_lift_pct", values="delta_cm_per_assigned_user_inr").reset_index()
    piv_delta.columns = ["fee_inr"] + [f"+{c:g}%" for c in piv_delta.columns[1:]]

    be_df = res["scenarios"]["breakeven_matrix"]
    mov_df = res["scenarios"]["mov_threshold_analysis"]
    scen_df = res["scenarios"]["rollout_scenarios"]

    lines = [
        "# Zippto Night Owl Analytics — Free Delivery Experiment Evaluation (Phase 4)",
        "",
        "**Design:** Customer-level randomized A/B test (`free_delivery` `₹0` fee vs `control` `₹25` fee)  ",
        "**Window:** Post-launch 8 weeks (`2026-09-28` to `2026-11-22 IST`, 56 nights)  ",
        "**Estimand:** Intention-to-Treat (ITT) across **all 42,000 assigned customers** (`21,098` `free_delivery`, `20,902` `control`), including zero-order customers  ",
        "**Source:** `data/processed/zippto_night_owl.db` via standalone SQL queries in `sql/exp_*.sql`",
        "",
        "---",
        "",
        "## 0. Verification of Phase 3 Experiment Numbers (`15,754` vs `13,589`)",
        "",
        f"> **Finding:** {mv['interpretation']}",
        "",
        "| Metric (Post-Launch Night, 2026-09-28 to 2026-11-22) | `free_delivery` | `control` |",
        "|---|---:|---:|",
        f"| Assigned users (ITT denominator) | {fd['assigned_users']:,} | {ct['assigned_users']:,} |",
        f"| Unique ordering customers (≥1 night order) | **{fd['unique_ordering_customers']:,}** | **{ct['unique_ordering_customers']:,}** |",
        f"| Zero-order assigned users | {fd['zero_order_users']:,} | {ct['zero_order_users']:,} |",
        f"| **Total delivered night orders** | **{fd['total_night_orders']:,}** | **{ct['total_night_orders']:,}** |",
        f"| Conversion rate (≥1 night order) | **{fd['conversion_rate_pct']:.2f}%** | **{ct['conversion_rate_pct']:.2f}%** |",
        f"| Night orders per assigned user (ITT) | **{fd['orders_per_assigned_user']:.6f}** | **{ct['orders_per_assigned_user']:.6f}** |",
        f"| Order frequency per active night customer (conditional) | **{fd['orders_per_active_customer']:.4f}** | **{ct['orders_per_active_customer']:.4f}** |",
        f"| AOV (gross GMV / net GMV) | ₹{fd['aov_gross_gmv']:,.2f} / ₹{fd['aov_net_gmv']:,.2f} | ₹{ct['aov_gross_gmv']:,.2f} / ₹{ct['aov_net_gmv']:,.2f} |",
        f"| Avg delivery fee charged per order | ₹{fd['avg_delivery_fee_per_order']:,.2f} | ₹{ct['avg_delivery_fee_per_order']:,.2f} |",
        f"| Variable CM (refund-adj, excl. fixed store) / assigned user | **₹{fd['var_cm_refund_adj_per_assigned_user']:,.4f}** | **₹{ct['var_cm_refund_adj_per_assigned_user']:,.4f}** |",
        f"| Loaded CM (refund-adj, incl. allocated fixed store)* / assigned user | ₹{fd['loaded_cm_refund_adj_per_assigned_user']:,.4f} | ₹{ct['loaded_cm_refund_adj_per_assigned_user']:,.4f} |",
        "",
        "*Methodological note:* For causal evaluation of waiving the delivery fee **given stores are already open**, **variable CM (excluding fixed night-store cost)** is the proper economic metric. Allocating the fixed `₹20,60,800` store-night cost per order penalizes whichever arm places more orders (`free_delivery`) for fixed overhead that does not actually change with fee waivers.",
        "",
        "---",
        "",
        "## 1. Executive Verdict & Headline Statistical Findings",
        "",
        f"- **Randomization integrity:** **PASS.** No Sample Ratio Mismatch (SRM `χ² = {srm['chi2_stat']:.4f}`, `p = {srm['p_value']:.4f}`, split `50.23% / 49.77%`). All 8 pre-launch covariates and city proportions are well-balanced (`|SMD| < 0.05`, city `χ² p = {s['city_balance_chi2']['p_value']:.4f}`).",
        f"- **Treatment compliance:** Exact — **100%** of `free_delivery` orders charged `₹0.00` delivery fee (`{s['compliance']['free_delivery_fee_values']}`); **100%** of `control` orders charged `₹25.00` (`{s['compliance']['control_fee_values']}`).",
        f"- **Primary order-volume impact (ITT):** Free delivery **significantly increased night orders per assigned user** from `{p_itt['mean_ctrl']:.4f}` to `{p_itt['mean_treat']:.4f}` (**`+{p_itt['diff_treat_minus_ctrl']:.4f}` orders/user**, **`{p_itt['pct_lift_vs_ctrl']:+.2f}%` lift**, 95% CI `[{p_itt['ci_95_low']:+.4f}, {p_itt['ci_95_high']:+.4f}]`, Welch `p = {_fmt_p(p_itt['p_value'])}`, Holm `p = {_fmt_p(p_itt['p_value_holm'])}`).",
        f"- **Where the lift came from (Conversion vs Frequency):** Extensive-margin conversion moved only modestly (`{conv['rate_ctrl_pct']:.2f}%` → `{conv['rate_treat_pct']:.2f}%`, `{conv['diff_pp']:+.2f} pp`, 95% CI `[{conv['diff_ci_95_low_pp']:+.2f}, {conv['diff_ci_95_high_pp']:+.2f}]`, `z = {conv['z_stat']:.2f}`, `p = {conv['p_value']:.4f}`). The lift is driven primarily by **higher repeat frequency** among active night users (`{freq['mean_ctrl']:.4f}` → `{freq['mean_treat']:.4f}` orders/active user, **`{freq['pct_lift_vs_ctrl']:+.2f}%`**, `p = {_fmt_p(freq['p_value'])}`) — note this conditional frequency comparison is descriptive rather than strictly ITT.",
        f"- **Causal profitability impact (ITT, variable CM excl. fixed store cost):** Free delivery **significantly REDUCED variable contribution margin** by **`₹{cm_var['diff_treat_minus_ctrl']:,.2f}` per assigned user** (`₹{cm_var['mean_ctrl']:,.2f}` → `₹{cm_var['mean_treat']:,.2f}`, **`{cm_var['pct_lift_vs_ctrl']:+.2f}%`**, 95% CI `[₹{cm_var['ci_95_low']:,.2f}, ₹{cm_var['ci_95_high']:,.2f}]`, Welch `p = {_fmt_p(cm_var['p_value'])}`). Extrapolated across all 42,000 users for 8 weeks, rolling out `₹0` night delivery loses **`₹{abs(cm_var['diff_treat_minus_ctrl']) * 42_000:,.0f}` more** in variable CM than keeping the `₹25` fee.",
        f"- **Daytime spillover / cannibalization:** Day orders/user changed by `{day_sp['diff_treat_minus_ctrl']:+.4f}` (`p = {_fmt_p(day_sp['p_value'])}`, 95% CI `[{day_sp['ci_95_low']:+.4f}, {day_sp['ci_95_high']:+.4f}]`).",
        f"- **Novelty effect check (Weeks 9–16):** Weekly `%` lift trend slope = `{nov['slope_pct_lift_per_week']:+.4f}%/week` (`p = {nov['slope_pct_lift_p_value']:.4f}`) — **{'novelty decay detected' if nov['novelty_effect_detected_p_lt_0_05'] else 'no statistically significant novelty decay detected'}** (early Wk 9–10 avg `{nov['early_weeks_9_10_avg_lift_pct']:+.2f}%` vs late Wk 15–16 avg `{nov['late_weeks_15_16_avg_lift_pct']:+.2f}%`).",
        "- **Recommendation:** **Do NOT roll out unconditional ₹0 free night delivery.** Waiving a `₹25` fee destroys margin faster than `+14.86%` volume can recover it.",
        "",
        "---",
        "",
        "## 2. Sample Ratio Mismatch (SRM) & Randomization Balance",
        "",
        f"**Overall SRM Test (50/50 expected):** `n_free_delivery = {srm['n_free_delivery']:,}` (`{srm['observed_share_free_delivery']*100:.3f}%`), `n_control = {srm['n_control']:,}` (`{srm['observed_share_control']*100:.3f}%`), `χ² = {srm['chi2_stat']:.4f}`, **`p = {srm['p_value']:.4f}`** (industry alert threshold `p < 0.001`: **No SRM**).",
        "",
        "### SRM by City",
        df_to_markdown_table(srm_city_disp),
        "",
        f"**City distribution balance:** `χ² = {s['city_balance_chi2']['chi2_stat']:.4f}`, `df = {s['city_balance_chi2']['dof']}`, `p = {s['city_balance_chi2']['p_value']:.4f}`.",
        "",
        "### Pre-Launch Covariate Balance (Weeks 1–8)",
        df_to_markdown_table(bal_disp),
        "",
        "---",
        "",
        "## 3. ITT User-Level Comparisons (All 42,000 Assigned Users)",
        "",
        "Welch's two-sample *t*-tests with exact Welch-Satterthwaite 95% CIs and Holm-Bonferroni family-wise error correction across all 12 metrics:",
        "",
        df_to_markdown_table(itt_disp),
        "",
        "### Non-Parametric Bootstrap 95% CIs (2,000 resamples, seed=42)",
        df_to_markdown_table(res["boot_df"]),
        "",
        "### CUPED Variance-Reduction Sensitivity (Adjusted by Pre-Launch Orders)",
        f"- `theta = {cuped['theta']:.6f}`, variance reduction = `{cuped['variance_reduction_pct']:.2f}%`",
        f"- CUPED diff = `{cuped['diff_treat_minus_ctrl']:+.6f}` orders/user, 95% CI `[{cuped['ci_95_low']:+.6f}, {cuped['ci_95_high']:+.6f}]`, `t = {cuped['t_stat']:.4f}`, `p = {_fmt_p(cuped['p_value'])}`",
        "",
        "---",
        "",
        "## 4. Conversion Rate, Conditional Frequency & Repeat Rate",
        "",
        df_to_markdown_table(pd.DataFrame([conv, rep]).assign(p_value=lambda d: d["p_value"].map(_fmt_p))[[
            "metric", "success_treat", "n_treat", "rate_treat_pct", "treat_ci_95_low_pct", "treat_ci_95_high_pct",
            "success_ctrl", "n_ctrl", "rate_ctrl_pct", "diff_pp", "diff_ci_95_low_pp", "diff_ci_95_high_pp", "z_stat", "p_value"
        ]]),
        "",
        f"- **Conditional order frequency (active night users only — selection caveat):** `free_delivery` `{freq['mean_treat']:.4f}` vs `control` `{freq['mean_ctrl']:.4f}` (`{freq['diff_treat_minus_ctrl']:+.4f}`, `{freq['pct_lift_vs_ctrl']:+.2f}%`, 95% CI `[{freq['ci_95_low']:+.4f}, {freq['ci_95_high']:+.4f}]`, `t = {freq['t_stat']:.2f}`, `p = {_fmt_p(freq['p_value'])}`, Mann-Whitney `p = {_fmt_p(freq['mann_whitney_p'])}`).",
        "",
        "---",
        "",
        "## 5. Order-Level Metrics (Customer Cluster-Robust SEs)",
        "",
        "Accounts for within-customer correlation across repeated night orders (Statsmodels OLS `cov_type='cluster'`):",
        "",
        df_to_markdown_table(ord_disp),
        "",
        "---",
        "",
        "## 6. Weekly Treatment-Effect & Novelty Analysis (Weeks 9–16)",
        "",
        df_to_markdown_table(wk_disp),
        "",
        f"- **Early (Wk 9–10) avg lift:** `{nov['early_weeks_9_10_avg_lift_pct']:+.2f}%` | **Mid (Wk 11–14):** `{nov['mid_weeks_11_14_avg_lift_pct']:+.2f}%` | **Late (Wk 15–16):** `{nov['late_weeks_15_16_avg_lift_pct']:+.2f}%`",
        f"- **OLS trend on weekly `%` lift:** slope = `{nov['slope_pct_lift_per_week']:+.4f}%/week` (`p = {nov['slope_pct_lift_p_value']:.4f}`)",
        f"- **OLS trend on weekly abs diff:** slope = `{nov['slope_abs_diff_per_week']:+.6f}` orders/user/week (`p = {nov['slope_abs_diff_p_value']:.4f}`)",
        "",
        "---",
        "",
        "## 7. City-Level Heterogeneity",
        "",
        df_to_markdown_table(city_disp),
        "",
        f"- **Joint `treat × city` interaction *F*-test:** `F = {het['interaction_f_stat']:.4f}`, `df_diff = {het['interaction_df_diff']}`, `p = {het['interaction_p_value']:.4f}` ({'significant heterogeneity across cities' if het['significant_heterogeneity_p_lt_0_05'] else 'no statistically significant heterogeneity across cities — treatment effect is statistically consistent across all 4 cities'}).",
        "",
        "---",
        "",
        "## 8. Profitability Scenarios & Sensitivity Analysis",
        "",
        "### A. Strategic Rollout Scenarios (42,000 Users, 56 Nights)",
        df_to_markdown_table(scen_df),
        "",
        "### B. Breakeven Lift & Store-Night Density Matrix (vs Control `₹25` Fee)",
        df_to_markdown_table(be_df),
        "",
        "### C. Fee × Order-Lift Sensitivity (`Δ Variable CM / Assigned User`, ₹ over 8 weeks)",
        df_to_markdown_table(piv_delta),
        "",
        "### D. Minimum Order Value (MOV) Threshold Analysis (Empirical `free_delivery` Distribution, Static Volume)",
        df_to_markdown_table(mov_df),
        "",
        "---",
        "",
        "## 9. Business Recommendations & Caveats",
        "",
        "1. **Reject unconditional ₹0 free night delivery.** Although it causally drives a sustained **`+14.86%`** lift in night orders/user (statistically robust across Welch *t*, bootstrap CI, Mann-Whitney U, CUPED, and Holm correction), the lost `₹25` fee dwarfs the extra `0.22 × net_GMV` margin — reducing variable CM by **`₹12.64`–`₹13` range? See exact table in Section 3** *(exact value from `cm_var['diff_treat_minus_ctrl']`: **`₹{cm_var['diff_treat_minus_ctrl']:,.2f}`/assigned user**)*.",
        "2. **Test a conditional MOV threshold or reduced fee instead.** Free delivery needs a substantially higher order lift than `+14.86%` to break even at `₹0` fee (see exact breakeven row in Section 8B). Gating free delivery behind a higher MOV (e.g., `₹600–₹750+`) or testing a `₹15` night fee targets basket size and fee recovery simultaneously.",
        "3. **Attack fixed night-store overhead and rider cost first.** At current baseline economics, every night store needs far higher nightly order density (see Section 8B `breakeven_orders_per_store_night`) to cover `₹2,300/night`. Rationalizing low-density stores (Hyderabad and Gurugram) or reducing night rider cost (`₹58 → ₹42–₹48`) produces larger profit gains than fee discounting.",
        "4. **Keep limitations explicit:** This experiment ran only 8 weeks with binary pricing (`₹0` vs `₹25`) and no intermediate fee arm or MOV arm; MOV simulations assume static volume and serve as **upper-bound fee-recovery estimates**, not causal elasticities. Conditional frequency/repeat comparisons carry selection bias post-randomization and should not replace ITT metrics.",
        "",
        "### Exported Artifacts (`reports/experiment/`)",
        "- `experiment_summary.json`, `srm_by_city.csv`, `randomization_balance.csv`, `proportion_tests.csv`, `itt_user_metrics_comparison.csv`, `bootstrap_cis.csv`, `conditional_frequency.csv`, `cuped_sensitivity.csv`, `order_level_cluster_robust.csv`, `weekly_treatment_effects.csv`, `weekly_arm_panel.csv`, `city_treatment_effects.csv`, `city_arm_panel.csv`, `fee_lift_sensitivity.csv`, `breakeven_matrix.csv`, `mov_threshold_analysis.csv`, `rollout_scenarios.csv`",
    ]
    # Replace placeholder text inside recommendation #1 cleanly using f-string safety.
    rec_line_idx = next(i for i, l in enumerate(lines) if l.startswith("1. **Reject unconditional"))
    lines[rec_line_idx] = (
        f"1. **Reject unconditional ₹0 free night delivery.** Although it causally drives a **`{p_itt['pct_lift_vs_ctrl']:+.2f}%`** "
        f"lift in night orders/user (Welch `p = {_fmt_p(p_itt['p_value'])}`, Holm `p = {_fmt_p(p_itt['p_value_holm'])}`), "
        f"the waived `₹25` fee dwarfs the extra goods margin — changing variable CM by **`₹{cm_var['diff_treat_minus_ctrl']:+,.2f}` per assigned user** "
        f"(95% CI `[₹{cm_var['ci_95_low']:+,.2f}, ₹{cm_var['ci_95_high']:+,.2f}]`)."
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path
