"""Page C: Free Delivery Experiment (ITT vs Conditional, CIs, Novelty & Sensitivity)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import (  # noqa: E402
    chart_city_treatment_effects,
    chart_experiment_arm_comparison,
    chart_fee_lift_heatmap,
    chart_weekly_novelty_trend,
)
from dashboard.data_loader import (  # noqa: E402
    cached_experiment_itt,
    cached_experiment_summary,
    cached_static_csv,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import format_inr, format_pct, inject_custom_css, kpi_card  # noqa: E402


def main() -> None:
    st.set_page_config(page_title="Free Delivery Experiment · Zippto", page_icon="🧪", layout="wide")
    inject_custom_css()

    st.sidebar.markdown("## 🦉 Zippto Night Owl")
    is_live = render_data_source_badge()
    filters = render_sidebar_filters(
        show_period=False,
        show_hour=False,
        show_experiment=True,
        show_date_range=False,
        show_week=True,
        default_post_launch=True,
    )

    st.title("🧪 Free Delivery Experiment Evaluation (A/B Test)")
    st.caption(
        "Intention-to-Treat (ITT) evaluation across ALL 42,000 assigned users (including zero-order customers), "
        "post-launch Weeks 9–16 (2026-09-28 to 2026-11-22 IST)."
    )

    try:
        with st.spinner("Loading statistical evaluation artifacts..."):
            summary = cached_experiment_summary()
            itt_full_tbl = cached_static_csv("experiment", "itt_user_metrics_comparison.csv")
            order_lvl_tbl = cached_static_csv("experiment", "order_level_cluster_robust.csv")
            weekly_te = cached_static_csv("experiment", "weekly_treatment_effects.csv")
            city_te = cached_static_csv("experiment", "city_treatment_effects.csv")
            sens_df = cached_static_csv("experiment", "fee_lift_sensitivity.csv")
            mov_df = cached_static_csv("experiment", "mov_threshold_analysis.csv")
            scen_df = cached_static_csv("experiment", "rollout_scenarios.csv")
            bal_df = cached_static_csv("experiment", "randomization_balance.csv")
            boot_df = cached_static_csv("experiment", "bootstrap_cis.csv")
            if is_live:
                itt_live = cached_experiment_itt(
                    filters["cities"], filters["weeks"], filters["experiment_groups"]
                )
            else:
                itt_live = cached_static_csv("analysis", "q12_experiment_lift.csv").rename(
                    columns={
                        "active_night_users": "unique_ordering_customers",
                        "night_conversion_pct": "conversion_rate_pct",
                        "night_orders_per_assigned_user": "orders_per_assigned_user",
                    }
                )
                itt_live["var_cm_adj_per_assigned_user"] = [
                    summary["var_cm_causal_itt"]["mean_treat"],
                    summary["var_cm_causal_itt"]["mean_ctrl"],
                ]
                itt_live["orders_per_active_customer"] = itt_live["total_night_orders"] / itt_live["unique_ordering_customers"]
                itt_live["aov_gross_gmv_conditional"] = [
                    summary["metric_verification"]["free_delivery"]["aov_gross_gmv"],
                    summary["metric_verification"]["control"]["aov_gross_gmv"],
                ]
                st.info("Running in Demo Mode from aggregated experiment outputs.")
    except Exception as exc:
        st.error(f"Error loading experiment data: {exc}")
        return

    srm = summary["srm_overall"]
    conv = summary["conversion_test"]
    p_itt = summary["primary_itt"]
    cm_var = summary["var_cm_causal_itt"]
    nov = summary["novelty_test"]
    het = summary["heterogeneity_test"]

    # Methodological clarity banner
    st.markdown(
        """
        <div class="warn-banner">
            <strong>Fixed-Cost Isolation (Causal Metric Integrity):</strong>
            Experiment arm comparisons strictly use <strong>variable contribution margin (excluding fixed night-store cost)</strong>.
            Allocating fixed store overhead (`₹20,60,800`) per order unfairly penalizes the higher-volume treatment arm.
            Zero-order assigned customers are always retained in every ITT denominator.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top Headline KPI Cards (Full-Experiment Statistical Summary)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(
        kpi_card(
            "SRM Integrity",
            "PASS" if not srm["srm_detected_p_lt_0_001"] else "ALERT",
            f"χ²={srm['chi2_stat']:.2f}, p={srm['p_value']:.3f}",
            tone="pos" if not srm["srm_detected_p_lt_0_001"] else "neg",
        ),
        unsafe_allow_html=True,
    )
    c2.markdown(
        kpi_card(
            "Conversion Lift (ITT)",
            f"{conv['diff_pp']:+.2f} pp",
            f"95% CI [{conv['diff_ci_95_low_pp']:+.2f}, {conv['diff_ci_95_high_pp']:+.2f}] · p={conv['p_value']:.3f}",
        ),
        unsafe_allow_html=True,
    )
    c3.markdown(
        kpi_card(
            "Orders / User Lift (ITT)",
            f"{p_itt['pct_lift_vs_ctrl']:+.2f}%",
            f"+{p_itt['diff_treat_minus_ctrl']:.4f} · p={p_itt['p_value']:.2e}",
            tone="pos",
        ),
        unsafe_allow_html=True,
    )
    c4.markdown(
        kpi_card(
            "Var CM / User (Causal)",
            format_inr(cm_var["diff_treat_minus_ctrl"], signed=True),
            f"95% CI [{format_inr(cm_var['ci_95_low'], signed=True)}, {format_inr(cm_var['ci_95_high'], signed=True)}]",
            tone="neg",
        ),
        unsafe_allow_html=True,
    )
    c5.markdown(
        kpi_card(
            "Novelty Decay",
            f"{nov['slope_pct_lift_per_week']:+.2f}%/wk",
            f"Wk 9–10: {nov['early_weeks_9_10_avg_lift_pct']:+.1f}% → Wk 15–16: {nov['late_weeks_15_16_avg_lift_pct']:+.1f}%",
            tone="neg" if nov["novelty_effect_detected_p_lt_0_05"] else "neutral",
        ),
        unsafe_allow_html=True,
    )

    st.markdown("")
    st.markdown("### Filtered Causal ITT View (Retains All Assigned Users in Selected Cities)")
    if not itt_live.empty:
        st.plotly_chart(chart_experiment_arm_comparison(itt_live), width="stretch")
        itt_cols = [
            "experiment_group", "assigned_users", "unique_ordering_customers", "total_night_orders",
            "conversion_rate_pct", "orders_per_assigned_user", "var_cm_adj_per_assigned_user",
        ]
        st.dataframe(itt_live[[c for c in itt_cols if c in itt_live.columns]], width="stretch", hide_index=True)

    st.markdown("### Weekly Treatment Effects & Novelty Analysis (Weeks 9–16)")
    st.plotly_chart(chart_weekly_novelty_trend(weekly_te, slope_pct=nov["slope_pct_lift_per_week"]), width="stretch")
    st.caption(
        f"Linear OLS trend test on weekly % lift: slope = `{nov['slope_pct_lift_per_week']:+.4f}%/week`, "
        f"`p = {nov['slope_pct_lift_p_value']:.4f}`. By Week 16, lift collapsed to **`{weekly_te.iloc[-1]['pct_lift_vs_ctrl']:+.2f}%`** (`p = {weekly_te.iloc[-1]['p_value']:.4f}`)."
    )

    col_l, col_r = st.columns(2)
    with col_l:
        st.plotly_chart(chart_city_treatment_effects(city_te), width="stretch")
        st.caption(f"Joint `treat × city` interaction F-test: `F = {het['interaction_f_stat']:.2f}`, `p = {het['interaction_p_value']:.4f}` (consistent across cities).")
    with col_r:
        st.plotly_chart(chart_fee_lift_heatmap(sens_df), width="stretch")

    st.markdown("### Strategic Rollout Scenarios (42,000 Users, 56 Nights)")
    st.dataframe(scen_df, width="stretch", hide_index=True)

    with st.expander("Conditional Metrics (Ordering Customers ONLY — Selection Caveat, NOT ITT)"):
        st.caption(
            "These metrics condition on post-randomization ordering behavior and must NOT be interpreted "
            "as causal ITT treatment effects."
        )
        st.dataframe(order_lvl_tbl, width="stretch", hide_index=True)

    with st.expander("Full ITT Statistical Table (Welch t, 95% CI, Holm-Bonferroni & Bootstrap CIs)"):
        st.dataframe(itt_full_tbl, width="stretch", hide_index=True)
        st.dataframe(boot_df, width="stretch", hide_index=True)

    with st.expander("Randomization Balance Check (Pre-Launch Weeks 1–8 Covariates)"):
        st.dataframe(bal_df, width="stretch", hide_index=True)

    with st.expander("Minimum Order Value (MOV) Threshold Analysis (Static Volume Upper Bound)"):
        st.dataframe(mov_df, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
