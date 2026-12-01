"""Post hoc, outside PROTOCOL.md: the primary ratio and the method means with one scene left out.

Reads the per-scene NRMSE values from a run directory's scene-*.json files and writes one JSON file.
The interval repeats the protocol's paired percentile bootstrap (10,000 resamples, PCG64 seed 20261201).
The same code on all scenes must give analysis.json's ratio and interval; the output records that check.
"""
import argparse
import glob
import json
import os

import numpy as np

METHODS = ("near_k2", "knls_k2", "benchmark_full_noisy", "emac", "near_without_reg")


def ratio_ci(a, b, n_boot=10_000, seed=20261201):
    rng = np.random.Generator(np.random.PCG64(seed))
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    boots = a[idx].mean(axis=1) / b[idx].mean(axis=1)
    return [float(a.mean() / b.mean()), float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))]


def summary(scenes, seeds):
    vals = {m: np.array([scenes[s]["nrmse"][m] for s in seeds]) for m in METHODS}
    ratio = ratio_ci(vals["near_k2"], vals["knls_k2"])
    return {
        "n": len(seeds),
        "seeds": seeds,
        "ratio_mean_nrmse_near_over_control": ratio[0],
        "ci95": ratio[1:],
        "means": {m: float(v.mean()) for m, v in vals.items()},
        "near_below_benchmark_mean": bool(vals["near_k2"].mean() < vals["benchmark_full_noisy"].mean()),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run_dir")
    p.add_argument("--drop", type=int, required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    scenes = {}
    for path in sorted(glob.glob(os.path.join(a.run_dir, "scene-*.json"))):
        with open(path) as f:
            s = json.load(f)
        scenes[s["seed"]] = s
    if a.drop not in scenes:
        raise SystemExit(f"seed {a.drop} is not in {a.run_dir}")

    with open(os.path.join(a.run_dir, "analysis.json")) as f:
        primary = json.load(f)["primary"]
    full = summary(scenes, sorted(scenes))
    check = {
        "ratio_matches_analysis": abs(full["ratio_mean_nrmse_near_over_control"] - primary["ratio_mean_nrmse_near_over_control"]) < 1e-12,
        "ci95_matches_analysis": all(abs(x - y) < 1e-12 for x, y in zip(full["ci95"], primary["ci95"])),
    }
    out = {
        "label": "authored diagnostic",
        "post_hoc": True,
        "note": "Not in PROTOCOL.md. The protocol has no exclusions and its result is the 30-scene value in analysis.json.",
        "run_dir": a.run_dir,
        "dropped_seed": a.drop,
        "full_cohort_check": check,
        "full_cohort": full,
        "without_dropped": summary(scenes, sorted(s for s in scenes if s != a.drop)),
        "control_seconds_mean_all_scenes": float(np.mean([scenes[s]["seconds"]["knls_k2"] for s in scenes])),
        "control_seconds_max_all_scenes": float(np.max([scenes[s]["seconds"]["knls_k2"] for s in scenes])),
    }
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("full_cohort_check", "control_seconds_mean_all_scenes")}))
    w = out["without_dropped"]
    print(json.dumps({"n": w["n"], "R": w["ratio_mean_nrmse_near_over_control"], "ci95": w["ci95"], "means": w["means"]}))


if __name__ == "__main__":
    main()
