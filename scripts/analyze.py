"""Primary and secondary analysis from PROTOCOL.md for one run directory.

python scripts/analyze.py results/<run_name>   writes results/<run_name>/analysis.json and refuses an existing one.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.stats import wilcoxon

MARGIN = 1.10
BOOT = 10000
BOOT_SEED = 20261201
TIE_REL = 0.01
DISCORDANT_FLOOR = 10
CONVERGENCE_CAP = 0.10


def ratio_ci(a, b, n_boot=BOOT, seed=BOOT_SEED):
    """Ratio of means a/b with a paired percentile bootstrap over scenes."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.Generator(np.random.PCG64(seed))
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    boots = a[idx].mean(axis=1) / b[idx].mean(axis=1)
    return float(a.mean() / b.mean()), float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))


def decide(lo, hi, discordant, margin=MARGIN, floor=DISCORDANT_FLOOR):
    if discordant < floor:
        return "inconclusive (fewer than the discordant-pair floor)"
    if hi < 1 / margin:
        return "NEAR better"
    if lo > margin:
        return "control better"
    if lo >= 1 / margin and hi <= margin:
        return "tie"
    return "inconclusive"


def analyze(rows):
    near = [r["nrmse"]["near_k2"] for r in rows]
    ctrl = [r["nrmse"]["knls_k2"] for r in rows]
    ratio, lo, hi = ratio_ci(near, ctrl)
    near_wins = sum(n < c * (1 - TIE_REL) for n, c in zip(near, ctrl))
    ctrl_wins = sum(c < n * (1 - TIE_REL) for n, c in zip(near, ctrl))
    failed_ctrl = sum(not math.isfinite(c) or c > 1.0 for c in ctrl)
    verdict = decide(lo, hi, near_wins + ctrl_wins)
    if failed_ctrl > CONVERGENCE_CAP * len(rows):
        verdict = "failure: control did not converge on more than 10% of scenes"
    out = {"n_scenes": len(rows), "seeds": [r["seed"] for r in rows],
           "primary": {"ratio_mean_nrmse_near_over_control": ratio, "ci95": [lo, hi], "margin": MARGIN,
                       "near_wins": near_wins, "control_wins": ctrl_wins, "control_failures": failed_ctrl,
                       "verdict": verdict},
           "secondary": {}}
    diffs = np.asarray(near) - np.asarray(ctrl)
    out["secondary"]["wilcoxon_p_two_sided"] = float(wilcoxon(diffs).pvalue) if np.any(diffs) else None
    methods = sorted({m for r in rows for m in r["nrmse"]})
    for m in methods:
        vals = [r["nrmse"][m] for r in rows if r["nrmse"].get(m) is not None]
        out["secondary"][f"mean_nrmse_{m}"] = {"mean": float(np.mean(vals)), "n": len(vals)}
    k4 = [r for r in rows if "near_k4" in r["nrmse"]]
    if k4:
        out["secondary"]["kmax4_subset"] = {
            "n": len(k4),
            "near_k4_over_near_k2": ratio_ci([r["nrmse"]["near_k4"] for r in k4], [r["nrmse"]["near_k2"] for r in k4]),
            "knls_k4_over_knls_k2": ratio_ci([r["nrmse"]["knls_k4"] for r in k4], [r["nrmse"]["knls_k2"] for r in k4]),
            "near_k4_over_knls_k4": ratio_ci([r["nrmse"]["near_k4"] for r in k4], [r["nrmse"]["knls_k4"] for r in k4]),
        }
    secs = [r["seconds"].get("near_k2") for r in rows if r["seconds"].get("near_k2")]
    out["secondary"]["near_k2_seconds_mean"] = float(np.mean(secs)) if secs else None
    return out


def main():
    run_dir = sys.argv[1]
    rows = []
    for name in sorted(os.listdir(run_dir)):
        if name.startswith("scene-") and name.endswith(".json"):
            with open(os.path.join(run_dir, name)) as f:
                rows.append(json.load(f))
    out = analyze(rows)
    with open(os.path.join(run_dir, "analysis.json"), "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out["primary"], indent=1))


if __name__ == "__main__":
    main()
