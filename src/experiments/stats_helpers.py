"""Statistical inference helpers using SciPy and Statsmodels."""
from __future__ import annotations

from typing import Dict, Any

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_confint, proportions_ztest


def welch_ttest_summary(
    treat: pd.Series,
    ctrl: pd.Series,
    metric_name: str,
    alpha: float = 0.05,
    include_mannwhitney: bool = True,
) -> Dict[str, Any]:
    """Two-sample Welch t-test with exact 95% CI, % lift (Fieller/delta), and Cohen's d."""
    t_vals = np.asarray(treat, dtype=float)
    c_vals = np.asarray(ctrl, dtype=float)
    n_t, n_c = len(t_vals), len(c_vals)
    mean_t, mean_c = float(t_vals.mean()), float(c_vals.mean())
    var_t, var_c = float(t_vals.var(ddof=1)), float(c_vals.var(ddof=1))

    diff = mean_t - mean_c
    se_diff = float(np.sqrt(var_t / n_t + var_c / n_c))
    # Welch-Satterthwaite degrees of freedom
    num = (var_t / n_t + var_c / n_c) ** 2
    den = (var_t / n_t) ** 2 / (n_t - 1) + (var_c / n_c) ** 2 / (n_c - 1)
    df = float(num / den) if den > 0 else float(n_t + n_c - 2)

    t_stat, p_val = stats.ttest_ind(t_vals, c_vals, equal_var=False)
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df))
    ci_low = diff - t_crit * se_diff
    ci_high = diff + t_crit * se_diff

    # Relative lift and delta-method 95% CI when control mean != 0
    if mean_c != 0:
        pct_lift = 100.0 * diff / abs(mean_c)
        rel_se = float(
            np.sqrt(
                (var_t / n_t) / (mean_c ** 2)
                + (mean_t ** 2 * var_c / n_c) / (mean_c ** 4)
            )
        )
        pct_lift_ci_low = 100.0 * ((diff / mean_c) - t_crit * rel_se) if mean_c > 0 else np.nan
        pct_lift_ci_high = 100.0 * ((diff / mean_c) + t_crit * rel_se) if mean_c > 0 else np.nan
    else:
        pct_lift = pct_lift_ci_low = pct_lift_ci_high = np.nan

    # Pooled SD for standardized mean difference (Cohen's d)
    pooled_sd = float(np.sqrt(((n_t - 1) * var_t + (n_c - 1) * var_c) / (n_t + n_c - 2)))
    cohens_d = diff / pooled_sd if pooled_sd > 0 else 0.0

    # Non-parametric sensitivity check (Mann-Whitney U)
    mw_p = np.nan
    if include_mannwhitney:
        _, mw_p = stats.mannwhitneyu(t_vals, c_vals, alternative="two-sided")

    return {
        "metric": metric_name,
        "n_treat": n_t,
        "n_ctrl": n_c,
        "mean_treat": round(mean_t, 6),
        "mean_ctrl": round(mean_c, 6),
        "sd_treat": round(float(np.sqrt(var_t)), 6),
        "sd_ctrl": round(float(np.sqrt(var_c)), 6),
        "diff_treat_minus_ctrl": round(diff, 6),
        "se_diff": round(se_diff, 6),
        "ci_95_low": round(ci_low, 6),
        "ci_95_high": round(ci_high, 6),
        "pct_lift_vs_ctrl": round(pct_lift, 4) if np.isfinite(pct_lift) else np.nan,
        "pct_lift_ci_95_low": round(pct_lift_ci_low, 4) if np.isfinite(pct_lift_ci_low) else np.nan,
        "pct_lift_ci_95_high": round(pct_lift_ci_high, 4) if np.isfinite(pct_lift_ci_high) else np.nan,
        "t_stat": round(float(t_stat), 4),
        "welch_df": round(df, 1),
        "p_value": float(p_val),
        "mann_whitney_p": float(mw_p) if np.isfinite(mw_p) else np.nan,
        "cohens_d": round(cohens_d, 6),
        "significant_alpha_0_05": bool(p_val < alpha),
    }


def proportion_test_summary(
    success_treat: int,
    n_treat: int,
    success_ctrl: int,
    n_ctrl: int,
    metric_name: str,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Two-proportion z-test with Wilson CIs per arm and Wald CI for difference."""
    p_t = success_treat / n_treat
    p_c = success_ctrl / n_ctrl
    diff = p_t - p_c

    ci_t_lo, ci_t_hi = proportion_confint(success_treat, n_treat, alpha=alpha, method="wilson")
    ci_c_lo, ci_c_hi = proportion_confint(success_ctrl, n_ctrl, alpha=alpha, method="wilson")

    se_unpooled = float(np.sqrt(p_t * (1.0 - p_t) / n_treat + p_c * (1.0 - p_c) / n_ctrl))
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    diff_ci_lo = diff - z_crit * se_unpooled
    diff_ci_hi = diff + z_crit * se_unpooled

    z_stat, p_val = proportions_ztest([success_treat, success_ctrl], [n_treat, n_ctrl])
    rel_lift = 100.0 * diff / p_c if p_c > 0 else np.nan

    return {
        "metric": metric_name,
        "success_treat": int(success_treat),
        "n_treat": int(n_treat),
        "rate_treat_pct": round(100.0 * p_t, 4),
        "treat_ci_95_low_pct": round(100.0 * ci_t_lo, 4),
        "treat_ci_95_high_pct": round(100.0 * ci_t_hi, 4),
        "success_ctrl": int(success_ctrl),
        "n_ctrl": int(n_ctrl),
        "rate_ctrl_pct": round(100.0 * p_c, 4),
        "ctrl_ci_95_low_pct": round(100.0 * ci_c_lo, 4),
        "ctrl_ci_95_high_pct": round(100.0 * ci_c_hi, 4),
        "diff_pp": round(100.0 * diff, 4),
        "diff_ci_95_low_pp": round(100.0 * diff_ci_lo, 4),
        "diff_ci_95_high_pp": round(100.0 * diff_ci_hi, 4),
        "rel_lift_pct": round(rel_lift, 4) if np.isfinite(rel_lift) else np.nan,
        "z_stat": round(float(z_stat), 4),
        "p_value": float(p_val),
        "significant_alpha_0_05": bool(p_val < alpha),
    }


def cluster_robust_diff_summary(
    df: pd.DataFrame,
    outcome_col: str,
    group_col: str,
    treat_label: str,
    cluster_col: str,
    metric_name: str,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """OLS with customer cluster-robust standard errors (for order-level metrics like AOV)."""
    import statsmodels.api as sm

    work = df[[outcome_col, group_col, cluster_col]].dropna().copy()
    work["treat"] = (work[group_col] == treat_label).astype(float)
    X = sm.add_constant(work[["treat"]])
    y = work[outcome_col].astype(float)
    model = sm.OLS(y, X).fit(
        cov_type="cluster",
        cov_kwds={"groups": work[cluster_col]},
    )
    diff = float(model.params["treat"])
    se = float(model.bse["treat"])
    t_stat = float(model.tvalues["treat"])
    p_val = float(model.pvalues["treat"])
    ci = model.conf_int(alpha=alpha).loc["treat"]
    mean_c = float(model.params["const"])
    mean_t = mean_c + diff

    return {
        "metric": metric_name,
        "n_orders_treat": int((work["treat"] == 1).sum()),
        "n_orders_ctrl": int((work["treat"] == 0).sum()),
        "n_clusters_total": int(work[cluster_col].nunique()),
        "mean_treat": round(mean_t, 4),
        "mean_ctrl": round(mean_c, 4),
        "diff_treat_minus_ctrl": round(diff, 4),
        "cluster_se_diff": round(se, 4),
        "ci_95_low": round(float(ci.iloc[0]), 4),
        "ci_95_high": round(float(ci.iloc[1]), 4),
        "rel_lift_pct": round(100.0 * diff / mean_c, 4) if mean_c != 0 else np.nan,
        "z_stat": round(t_stat, 4),
        "p_value": p_val,
        "significant_alpha_0_05": bool(p_val < alpha),
    }


def srm_chisquare_test(n_treat: int, n_ctrl: int, expected_treat_share: float = 0.5) -> Dict[str, Any]:
    """Sample Ratio Mismatch (SRM) chi-square goodness-of-fit test."""
    total = n_treat + n_ctrl
    exp_t = total * expected_treat_share
    exp_c = total * (1.0 - expected_treat_share)
    chi2, p_val = stats.chisquare(f_obs=[n_treat, n_ctrl], f_exp=[exp_t, exp_c])
    # Standard industry threshold for SRM alert is p < 0.001 (we also report p < 0.05).
    return {
        "n_free_delivery": int(n_treat),
        "n_control": int(n_ctrl),
        "total_assigned": int(total),
        "expected_share_free_delivery": expected_treat_share,
        "observed_share_free_delivery": round(n_treat / total, 6),
        "observed_share_control": round(n_ctrl / total, 6),
        "expected_free_delivery": round(exp_t, 2),
        "expected_control": round(exp_c, 2),
        "chi2_stat": round(float(chi2), 4),
        "p_value": float(p_val),
        "srm_detected_p_lt_0_001": bool(p_val < 0.001),
        "imbalance_p_lt_0_05": bool(p_val < 0.05),
    }


def bootstrap_diff_ci(
    treat: np.ndarray,
    ctrl: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """Non-parametric bootstrap percentile 95% CI for mean(treat) - mean(ctrl)."""
    rng = np.random.default_rng(seed)
    n_t, n_c = len(treat), len(ctrl)
    # Vectorized chunked bootstrap for speed & low memory
    chunk = 200
    diffs = np.empty(n_boot, dtype=float)
    pos = 0
    while pos < n_boot:
        k = min(chunk, n_boot - pos)
        idx_t = rng.integers(0, n_t, size=(k, n_t))
        idx_c = rng.integers(0, n_c, size=(k, n_c))
        diffs[pos : pos + k] = treat[idx_t].mean(axis=1) - ctrl[idx_c].mean(axis=1)
        pos += k
    lo = float(np.percentile(diffs, 100.0 * (alpha / 2.0)))
    hi = float(np.percentile(diffs, 100.0 * (1.0 - alpha / 2.0)))
    return float(diffs.mean()), lo, hi
