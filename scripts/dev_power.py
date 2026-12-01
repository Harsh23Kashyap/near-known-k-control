"""Discriminating-power check on the development slice (before the seal).

python scripts/dev_power.py results/baseline/dev-run1   writes results/dev/discriminating-power.json (refuses an existing one).
"""
import json
import os
import sys

import numpy as np

from analyze import MARGIN, TIE_REL, ratio_ci
from runlib import PKG, collect

COHORT_SIZE = 30


def main():
    rows = collect(os.path.join(PKG, sys.argv[1]))
    near = np.array([r["nrmse"]["near_k2"] for r in rows])
    ctrl = np.array([r["nrmse"]["knls_k2"] for r in rows])
    means = {m: float(np.mean([r["nrmse"][m] for r in rows])) for m in rows[0]["nrmse"]}
    order_paper = means["near_k2"] < means["benchmark_full_noisy"] < means["emac"] and means["near_without_reg"] > 0.9
    ratio, lo, hi = ratio_ci(near, ctrl)
    # Precision at the cohort size: bootstrap the ratio of means by resampling the 8 development scenes
    # to the cohort size, which treats the development spread as the population spread.
    rng = np.random.Generator(np.random.PCG64(7))
    idx = rng.integers(0, len(rows), size=(10000, COHORT_SIZE))
    boots = near[idx].mean(axis=1) / ctrl[idx].mean(axis=1)
    half_width_log = float((np.log(np.quantile(boots, 0.975)) - np.log(np.quantile(boots, 0.025))) / 2)
    log_ratio = np.log(near / ctrl)
    sd = float(np.std(log_ratio, ddof=1))
    mde_log = 2.8 * sd / np.sqrt(COHORT_SIZE)
    out = {
        "dev_seeds": [r["seed"] for r in rows],
        "mean_nrmse": means,
        "paper_ordering_reproduced": bool(order_paper),
        "ratio_near_over_control": {"ratio": ratio, "ci95_dev": [lo, hi]},
        "per_scene_near_over_control": (near / ctrl).tolist(),
        "discordant_pairs_dev": int(sum(n < c * (1 - TIE_REL) or c < n * (1 - TIE_REL) for n, c in zip(near, ctrl))),
        "cohort_size": COHORT_SIZE,
        "predicted_ci95_half_width_log_ratio_at_cohort": half_width_log,
        "margin_log": float(np.log(MARGIN)),
        "sd_per_scene_log_ratio": sd,
        "mde_log_ratio_at_cohort_alpha05_power80": float(mde_log),
        "resolves": bool(half_width_log < np.log(MARGIN)),
    }
    os.makedirs(os.path.join(PKG, "results", "dev"), exist_ok=True)
    with open(os.path.join(PKG, "results", "dev", "discriminating-power.json"), "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
