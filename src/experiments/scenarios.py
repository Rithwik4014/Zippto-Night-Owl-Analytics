"""Profitability scenarios and sensitivity analysis for Zippto Night Owl free delivery."""
from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd


def compute_profitability_scenarios(
    user_itt: pd.DataFrame,
    night_orders_df: pd.DataFrame,
    margin_rate: float = 0.22,
    packaging_cost: float = 7.0,
    rider_cost_night: float = 58.0,
    fixed_store_cost_total: float = 2_060_800.0,
    total_store_nights: int = 896,
) -> Dict[str, pd.DataFrame]:
    """Build reproducible unit-economics, fee-elasticity, MOV, and breakeven scenarios."""
    fd_u = user_itt.loc[user_itt["experiment_group"] == "free_delivery"]
    ct_u = user_itt.loc[user_itt["experiment_group"] == "control"]
    fd_o = night_orders_df.loc[night_orders_df["experiment_group"] == "free_delivery"]
    ct_o = night_orders_df.loc[night_orders_df["experiment_group"] == "control"]

    # Empirical baselines (all derived directly from data — zero hardcoding).
    base_orders_per_user = float(ct_u["night_orders"].mean())
    base_aov_net = float(ct_o["net_gmv"].mean())
    base_discount = float(ct_o["discount"].mean())
    base_fee_ctrl = float(ct_o["delivery_fee"].mean())
    base_goods_margin = margin_rate * (base_aov_net - base_discount)
    base_var_cost = rider_cost_night + packaging_cost
    base_var_cm_excl_fee = base_goods_margin - base_var_cost  # CM/order before delivery fee
    base_var_cm_ctrl = base_var_cm_excl_fee + base_fee_ctrl

    obs_fd_orders_per_user = float(fd_u["night_orders"].mean())
    obs_lift_pct = 100.0 * (obs_fd_orders_per_user - base_orders_per_user) / base_orders_per_user
    obs_fd_var_cm_per_order = float(fd_o["cm_refund_adj_excl_store"].mean())
    obs_ct_var_cm_per_order = float(ct_o["cm_refund_adj_excl_store"].mean())

    # 1. Exact Fee × Lift Sensitivity Matrix (variable CM delta per assigned user over 56 nights, 42k users)
    # Delta_CM/user = o_ctrl * [(1 + L) * (m_excl_fee + F_new) - (m_excl_fee + F_ctrl)]
    fees = [0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0]
    lifts_pct = [0.0, 5.0, 10.0, round(obs_lift_pct, 2), 20.0, 30.0, 50.0, 75.0, 100.0, 125.0]
    sens_rows = []
    for fee in fees:
        cm_per_ord_new = base_var_cm_excl_fee + fee
        if cm_per_ord_new > 0:
            breakeven_lift_pct = 100.0 * ((base_var_cm_ctrl / cm_per_ord_new) - 1.0)
        else:
            breakeven_lift_pct = np.nan
        for lift in lifts_pct:
            mult = 1.0 + lift / 100.0
            cm_user_new = base_orders_per_user * mult * cm_per_ord_new
            cm_user_ctrl = base_orders_per_user * base_var_cm_ctrl
            delta_user = cm_user_new - cm_user_ctrl
            sens_rows.append(
                {
                    "new_delivery_fee_inr": fee,
                    "assumed_order_lift_pct": lift,
                    "cm_per_order_var_inr": round(cm_per_ord_new, 2),
                    "cm_per_assigned_user_new_inr": round(cm_user_new, 2),
                    "cm_per_assigned_user_ctrl_inr": round(cm_user_ctrl, 2),
                    "delta_cm_per_assigned_user_inr": round(delta_user, 2),
                    "delta_total_42k_users_8w_inr": round(delta_user * len(user_itt), 0),
                    "breakeven_lift_pct_needed": round(breakeven_lift_pct, 2) if np.isfinite(breakeven_lift_pct) else np.nan,
                }
            )
    fee_lift_df = pd.DataFrame(sens_rows)

    # 2. Breakeven Lift Summary by Delivery Fee & Rider Cost
    be_rows = []
    for rc in [rider_cost_night, 48.0, 42.0]:
        vc = rc + packaging_cost
        for fee in [0.0, 10.0, 15.0, 20.0, 25.0]:
            cm_ord_new = base_goods_margin + fee - vc
            cm_ord_ctrl_rc = base_goods_margin + base_fee_ctrl - vc
            be_lift = 100.0 * ((cm_ord_ctrl_rc / cm_ord_new) - 1.0) if cm_ord_new > 0 else np.nan
            # Fixed store-night breakeven orders per store-night
            be_orders_per_sn = (fixed_store_cost_total / total_store_nights) / cm_ord_new if cm_ord_new > 0 else np.nan
            be_rows.append(
                {
                    "rider_cost_per_order_inr": rc,
                    "delivery_fee_inr": fee,
                    "var_cm_per_order_inr": round(cm_ord_new, 2),
                    "breakeven_lift_vs_25_fee_pct": round(be_lift, 2) if np.isfinite(be_lift) else np.nan,
                    "breakeven_orders_per_store_night": round(be_orders_per_sn, 2) if np.isfinite(be_orders_per_sn) else np.nan,
                }
            )
    breakeven_df = pd.DataFrame(be_rows)

    # 3. Minimum Order Value (MOV) Threshold Analysis on empirical free_delivery order distribution
    # Evaluates what share of orders qualify for waived fee at different MOV cutoffs (no assumed elasticity).
    mov_thresholds = [0, 300, 400, 500, 600, 750, 900, 1000]
    mov_rows = []
    total_fd_orders = len(fd_o)
    for mov in mov_thresholds:
        qual = fd_o["gmv"] >= mov
        n_qual = int(qual.sum())
        share_qual = 100.0 * n_qual / total_fd_orders
        # Simulated blended fee if non-qualifying orders paid ₹25 fee (holding order volume fixed — upper-bound revenue check)
        sim_fee_rev = float((~qual).sum() * base_fee_ctrl)
        sim_var_cm_total = float(fd_o["cm_refund_adj_excl_store"].sum() + sim_fee_rev)
        mov_rows.append(
            {
                "mov_threshold_inr": mov,
                "qualifying_orders": n_qual,
                "qualifying_share_pct": round(share_qual, 2),
                "avg_gmv_qualifying_inr": round(float(fd_o.loc[qual, "gmv"].mean()), 2) if n_qual > 0 else np.nan,
                "avg_var_cm_qualifying_at_0_fee_inr": round(float(fd_o.loc[qual, "cm_refund_adj_excl_store"].mean()), 2) if n_qual > 0 else np.nan,
                "fee_recovered_if_static_inr": round(sim_fee_rev, 2),
                "avg_blended_fee_if_static_inr": round(sim_fee_rev / total_fd_orders, 2),
                "var_cm_per_order_if_static_inr": round(sim_var_cm_total / total_fd_orders, 2),
                "total_var_cm_if_static_inr": round(sim_var_cm_total, 2),
            }
        )
    mov_df = pd.DataFrame(mov_rows)

    # 4. Strategic Rollout Scenarios (all 42,000 users, 56 nights, fixed store cost = ₹20,60,800)
    # Note: Fixed cost held constant at ₹20,60,800 unless stores rationalized.
    all_orders_ctrl_equiv = base_orders_per_user * len(user_itt)
    all_orders_fd_equiv = obs_fd_orders_per_user * len(user_itt)
    scenarios = [
        {
            "scenario": "1. Status Quo: Charge ₹25 night fee (Control extrapolated to 42k users)",
            "orders_8w": round(all_orders_ctrl_equiv, 0),
            "avg_orders_per_store_night": round(all_orders_ctrl_equiv / total_store_nights, 2),
            "var_cm_per_order_inr": round(obs_ct_var_cm_per_order, 2),
            "total_var_cm_8w_inr": round(all_orders_ctrl_equiv * obs_ct_var_cm_per_order, 2),
            "fixed_store_cost_8w_inr": fixed_store_cost_total,
            "net_cm_after_store_8w_inr": round(all_orders_ctrl_equiv * obs_ct_var_cm_per_order - fixed_store_cost_total, 2),
        },
        {
            "scenario": "2. Full Rollout: ₹0 night fee (Free Delivery extrapolated to 42k users)",
            "orders_8w": round(all_orders_fd_equiv, 0),
            "avg_orders_per_store_night": round(all_orders_fd_equiv / total_store_nights, 2),
            "var_cm_per_order_inr": round(obs_fd_var_cm_per_order, 2),
            "total_var_cm_8w_inr": round(all_orders_fd_equiv * obs_fd_var_cm_per_order, 2),
            "fixed_store_cost_8w_inr": fixed_store_cost_total,
            "net_cm_after_store_8w_inr": round(all_orders_fd_equiv * obs_fd_var_cm_per_order - fixed_store_cost_total, 2),
        },
        {
            "scenario": "3. Actual Mixed 50/50 Experiment (Realized 29,343 night orders)",
            "orders_8w": len(night_orders_df),
            "avg_orders_per_store_night": round(len(night_orders_df) / total_store_nights, 2),
            "var_cm_per_order_inr": round(float(night_orders_df["cm_refund_adj_excl_store"].mean()), 2),
            "total_var_cm_8w_inr": round(float(night_orders_df["cm_refund_adj_excl_store"].sum()), 2),
            "fixed_store_cost_8w_inr": fixed_store_cost_total,
            "net_cm_after_store_8w_inr": round(float(night_orders_df["cm_refund_adj"].sum()), 2),
        },
        {
            "scenario": "4. Top-2 Cities Only (Bengaluru+Mumbai, ₹25 fee, 8 stores = 448 store-nights)",
            "orders_8w": round(float(ct_u.loc[ct_u["city"].isin(["Bengaluru", "Mumbai"]), "night_orders"].mean()) * int(user_itt["city"].isin(["Bengaluru", "Mumbai"]).sum()), 0),
            "avg_orders_per_store_night": round(
                (float(ct_u.loc[ct_u["city"].isin(["Bengaluru", "Mumbai"]), "night_orders"].mean()) * int(user_itt["city"].isin(["Bengaluru", "Mumbai"]).sum())) / 448.0, 2
            ),
            "var_cm_per_order_inr": round(float(ct_o.loc[ct_o["city"].isin(["Bengaluru", "Mumbai"]), "cm_refund_adj_excl_store"].mean()), 2),
            "total_var_cm_8w_inr": round(
                float(ct_u.loc[ct_u["city"].isin(["Bengaluru", "Mumbai"]), "night_orders"].mean())
                * int(user_itt["city"].isin(["Bengaluru", "Mumbai"]).sum())
                * float(ct_o.loc[ct_o["city"].isin(["Bengaluru", "Mumbai"]), "cm_refund_adj_excl_store"].mean()), 2
            ),
            "fixed_store_cost_8w_inr": 448 * 2300.0,
            "net_cm_after_store_8w_inr": round(
                float(ct_u.loc[ct_u["city"].isin(["Bengaluru", "Mumbai"]), "night_orders"].mean())
                * int(user_itt["city"].isin(["Bengaluru", "Mumbai"]).sum())
                * float(ct_o.loc[ct_o["city"].isin(["Bengaluru", "Mumbai"]), "cm_refund_adj_excl_store"].mean())
                - 448 * 2300.0, 2
            ),
        },
        {
            "scenario": "5. Rider Cost ₹42 + ₹25 fee (All 16 stores, Control volume)",
            "orders_8w": round(all_orders_ctrl_equiv, 0),
            "avg_orders_per_store_night": round(all_orders_ctrl_equiv / total_store_nights, 2),
            "var_cm_per_order_inr": round(obs_ct_var_cm_per_order + (rider_cost_night - 42.0), 2),
            "total_var_cm_8w_inr": round(all_orders_ctrl_equiv * (obs_ct_var_cm_per_order + (rider_cost_night - 42.0)), 2),
            "fixed_store_cost_8w_inr": fixed_store_cost_total,
            "net_cm_after_store_8w_inr": round(all_orders_ctrl_equiv * (obs_ct_var_cm_per_order + (rider_cost_night - 42.0)) - fixed_store_cost_total, 2),
        },
    ]
    scenarios_df = pd.DataFrame(scenarios)

    return {
        "fee_lift_sensitivity": fee_lift_df,
        "breakeven_matrix": breakeven_df,
        "mov_threshold_analysis": mov_df,
        "rollout_scenarios": scenarios_df,
    }
