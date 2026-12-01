"""Development-slice baseline run (before the seal). Dev seeds are 1 to 8; evaluation seeds start at 10000.

python scripts/run_dev.py <out_dir_name>   writes results/baseline/<out_dir_name>/ and refuses an existing one.
"""
import json
import os
import sys

from runlib import PKG, collect, run_scenes

DEV_SEEDS = list(range(1, 9))


def main():
    out = os.path.join(PKG, "results", "baseline", sys.argv[1])
    jobs = [{"seed": s, "targets": 2, "snr": 20, "pattern": "8x8", "kmax_list": "2", "emac": 1} for s in DEV_SEEDS]
    codes = run_scenes(out, jobs, workers=4)
    rows = collect(out)
    methods = sorted({m for r in rows for m in r["nrmse"]})
    summary = {"seeds": [r["seed"] for r in rows], "returncodes": codes,
               "mean_nrmse": {m: sum(r["nrmse"][m] for r in rows) / len(rows) for m in methods},
               "per_scene": {r["seed"]: r["nrmse"] for r in rows}}
    with open(os.path.join(out, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary["mean_nrmse"], indent=1))


if __name__ == "__main__":
    main()
