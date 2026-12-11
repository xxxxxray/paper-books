#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 AME-2 讲义所需的黑白灰高对比学术数值图（矢量 PDF）：
1. figures/plots/beta_nll_grad.pdf: beta-NLL 均值梯度权重随预测标准差 sigma 的变化
2. figures/plots/fusion_variance_compare.pdf: 标准贝叶斯融合 vs 概率胜者为王（PWTA）方差演变
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "serif",
    "mathtext.fontset": "cm",
    "font.size": 9,
    "axes.labelsize": 9.5,
    "axes.titlesize": 9.5,
    "legend.fontsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.edgecolor": "black",
    "axes.linewidth": 0.8,
})

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "figures", "plots")
os.makedirs(OUT_DIR, exist_ok=True)


def plot_beta_nll():
    sigma = np.linspace(0.25, 2.0, 400)
    w_nll = sigma ** (-2.0)       # beta = 0 (standard NLL)
    w_half = sigma ** (-1.0)      # beta = 0.5 (AME-2)
    w_mse = np.ones_like(sigma)   # beta = 1.0 (MSE mean gradient)

    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    ax.plot(sigma, w_nll, color="0.45", ls="--", lw=1.2,
            label=r"Standard NLL ($\beta=0$, weight $\sigma^{-2}$)")
    ax.plot(sigma, w_half, color="black", ls="-", lw=1.6,
            label=r"$\beta$-NLL in AME-2 ($\beta=0.5$, weight $\sigma^{-1}$)")
    ax.plot(sigma, w_mse, color="0.25", ls=":", lw=1.2,
            label=r"MSE-equivalent mean grad ($\beta=1$, weight $1$)")

    ax.axvline(1.0, color="0.65", ls="-.", lw=0.7)
    ax.set_xlim(0.25, 2.0)
    ax.set_ylim(0.0, 6.0)
    ax.set_xlabel(r"Predicted standard deviation $\hat{\sigma}$")
    ax.set_ylabel(r"Mean-gradient weight $\hat{\sigma}^{2\beta - 2}$")
    ax.grid(True, color="0.88", ls="-", lw=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white", edgecolor="0.7", loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "beta_nll_grad.pdf"))
    plt.close(fig)


def plot_fusion_variance():
    steps = np.arange(0, 36)
    sigma_init = 1.0
    sigma_occ = 0.50   # repeated occluded observation std
    sigma_vis = 0.06   # newly visible high-confidence observation std

    # Standard Bayesian Gaussian fusion: 1/var_new = 1/var_prior + 1/var_obs
    var_bayes = np.zeros(len(steps))
    var_bayes[0] = sigma_init ** 2
    for t in range(1, len(steps)):
        v_obs = (sigma_occ ** 2) if t < 25 else (sigma_vis ** 2)
        var_bayes[t] = 1.0 / (1.0 / var_bayes[t - 1] + 1.0 / v_obs)

    # PWTA Monte Carlo mean + 10-90% percentile band across 500 trials
    rng = np.random.default_rng(42)
    n_trials = 500
    var_pwta = np.zeros((n_trials, len(steps)))
    var_pwta[:, 0] = sigma_init ** 2
    for t in range(1, len(steps)):
        v_obs = (sigma_occ ** 2) if t < 25 else (sigma_vis ** 2)
        v_prior = var_pwta[:, t - 1]
        v_eff = np.maximum(v_obs, 0.5 * v_prior)
        valid = (v_eff < 1.5 * v_prior) | (v_eff < 0.2 ** 2)
        p_win = (1.0 / v_eff) / (1.0 / v_eff + 1.0 / v_prior)
        accept = valid & (rng.random(n_trials) < p_win)
        var_pwta[:, t] = np.where(accept, v_eff, v_prior)

    std_bayes = np.sqrt(var_bayes)
    std_pwta_med = np.median(np.sqrt(var_pwta), axis=0)
    std_pwta_lo = np.percentile(np.sqrt(var_pwta), 10, axis=0)
    std_pwta_hi = np.percentile(np.sqrt(var_pwta), 90, axis=0)

    fig, ax = plt.subplots(figsize=(5.6, 3.1))
    ax.axvspan(0, 24.5, color="0.93", zorder=0)
    ax.axvline(24.5, color="0.45", ls="--", lw=0.9)
    ax.text(12.0, 0.93, r"Occluded frames ($\sigma_t = 0.50\,\mathrm{m}$)",
            ha="center", va="top", fontsize=8, color="0.25")
    ax.text(30.0, 0.93, r"Visible ($\sigma_t = 0.06\,\mathrm{m}$)",
            ha="center", va="top", fontsize=8, color="0.25")

    ax.fill_between(steps, std_pwta_lo, std_pwta_hi, color="0.75", alpha=0.45,
                    label="PWTA (10%--90% band)")
    ax.plot(steps, std_pwta_med, color="black", ls="-", lw=1.6,
            label="PWTA (AME-2, median)")
    ax.plot(steps, std_bayes, color="0.35", ls="--", lw=1.3,
            label="Standard Bayesian fusion")

    ax.set_xlim(0, 35)
    ax.set_ylim(0.0, 1.05)
    ax.set_xlabel("Frame index $t$")
    ax.set_ylabel(r"Map cell uncertainty $\sigma_{\mathrm{cell}}\,(\mathrm{m})$")
    ax.grid(True, color="0.88", ls="-", lw=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white", edgecolor="0.7", loc="center left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "fusion_variance_compare.pdf"))
    plt.close(fig)


if __name__ == "__main__":
    plot_beta_nll()
    plot_fusion_variance()
    print("Plots generated successfully.")
