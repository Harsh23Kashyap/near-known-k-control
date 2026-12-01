#!/usr/bin/env python3
"""Compare a clean rerun directory with the evaluation run, using PROTOCOL.md Rerun tolerance.

  python validate/compare_rerun.py --original results/extension --rerun results/rerun-1 --out results/rerun.json
"""
import argparse
import json
import os
import sys

import numpy as np

from validate_extension import COHORT, PKG, load_run, recompute, sha256

# PROTOCOL.md Rerun tolerance. The benchmark and the two reference arrays involve no fitting, so they are held to 1e-12.
TOL = {
    "knls_k2": ("abs", 1e-9), "knls_k4": ("abs", 1e-9),
    "near_k2": ("rel", 0.01), "near_k4": ("rel", 0.01), "near_without_reg": ("rel", 0.01),
    "emac": ("abs", 1e-3),
    "benchmark_full_noisy": ("abs", 1e-12),
}
R_TOL = 0.02


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", default="results/extension")
    ap.add_argument("--rerun", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--environment", required=True)
    ap.add_argument("--commands", nargs="+", required=True)
    a = ap.parse_args(argv)
    orig, new = load_run(os.path.join(PKG, a.original)), load_run(os.path.join(PKG, a.rerun))

    differences, compared, per_method = [], [], {}
    seeds_o, seeds_n = sorted(orig["scenes"]), sorted(new["scenes"])
    if seeds_o != seeds_n or seeds_n != COHORT:
        differences.append({"field": "scene membership", "original": seeds_o, "rerun": seeds_n})
    for s in sorted(set(seeds_o) & set(seeds_n)):
        jo, jn = orig["scenes"][s]["json"], new["scenes"][s]["json"]
        for field in ("seed", "targets", "snr_db", "pattern", "angles_deg", "abs_amplitudes", "emac_status"):
            compared.append(f"scene-{s}.json:{field}")
            if jo.get(field) != jn.get(field):
                differences.append({"field": f"scene-{s}.json:{field}", "original": jo.get(field), "rerun": jn.get(field), "rule": "exact"})
        for arr in ("clean", "noisy"):
            compared.append(f"scene-{s}.npz:{arr}")
            d = float(np.abs(orig["scenes"][s]["arrays"][arr] - new["scenes"][s]["arrays"][arr]).max())
            if d > 1e-12:
                differences.append({"field": f"scene-{s}.npz:{arr}", "max_abs_difference": d, "rule": "abs 1e-12"})
        methods = sorted(set(jo["nrmse"]) | set(jn["nrmse"]))
        for m in methods:
            compared.append(f"scene-{s}.json:nrmse.{m}")
            vo, vn = jo["nrmse"].get(m), jn["nrmse"].get(m)
            kind, tol = TOL[m]
            if vo is None or vn is None:
                differences.append({"field": f"scene-{s}.json:nrmse.{m}", "original": vo, "rerun": vn, "rule": "present in both"})
                continue
            diff = abs(vn - vo) if kind == "abs" else abs(vn - vo) / abs(vo)
            st = per_method.setdefault(m, {"rule": f"{kind} {tol:g}", "n": 0, "identical": 0, "max_difference": 0.0})
            st["n"] += 1
            st["identical"] += int(vn == vo)
            st["max_difference"] = max(st["max_difference"], diff)
            if diff > tol:
                differences.append({"field": f"scene-{s}.json:nrmse.{m}", "original": vo, "rerun": vn, "difference": diff, "rule": f"{kind} {tol:g}"})
            ao, an = orig["scenes"][s]["arrays"].get(m), new["scenes"][s]["arrays"].get(m)
            if ao is not None and an is not None:
                st["identical_arrays"] = st.get("identical_arrays", 0) + int(np.array_equal(ao, an))

    ro, rn = recompute(orig), recompute(new)
    compared += ["primary_endpoint", "ci95", "decision", "near_wins", "control_wins", "control_failures"]
    if abs(rn["primary_endpoint"] - ro["primary_endpoint"]) > R_TOL:
        differences.append({"field": "primary_endpoint", "original": ro["primary_endpoint"], "rerun": rn["primary_endpoint"], "rule": f"abs {R_TOL}"})
    if rn["decision"] != ro["decision"]:
        differences.append({"field": "decision", "original": ro["decision"], "rerun": rn["decision"], "rule": "must not change"})
    for k in ("near_wins", "control_wins", "control_failures"):
        if rn[k] != ro[k]:
            differences.append({"field": k, "original": ro[k], "rerun": rn[k], "rule": "exact"})

    pick = lambda r: {k: r[k] for k in ("n_scenes", "primary_endpoint", "ci95", "decision", "near_wins", "control_wins", "control_failures", "target_met")}
    out = {
        "label": "clean rerun",
        "environment": a.environment,
        "commands": a.commands,
        "original": a.original, "rerun": a.rerun,
        "compared": compared,
        "excluded_fields": ["scene-*.json:seconds", "receipts/scene-*.json.gz:seconds", "progress.jsonl:seconds", "progress.jsonl:at"],
        "note": "Estimate arrays are also compared for bitwise identity (per_method.identical_arrays); the pass rule uses the per-scene "
                "NRMSE values, as PROTOCOL.md Rerun tolerance states.",
        "tolerances": {**{m: f"{k} {t:g}" for m, (k, t) in TOL.items()}, "primary_endpoint": f"abs {R_TOL}", "decision": "must not change"},
        "per_method": per_method,
        "original_primary": pick(ro), "rerun_primary": pick(rn),
        "rerun_inputs": {os.path.relpath(os.path.join(dp, n), PKG): sha256(os.path.join(dp, n))
                         for dp, _, ns in os.walk(os.path.join(PKG, a.rerun)) for n in sorted(ns) if n != ".DS_Store"},
        "matched": not differences,
        "differences": differences,
    }
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("matched" if out["matched"] else "NOT matched", "|", len(compared), "fields compared |", len(differences), "differences")
    for m, st in per_method.items():
        print(f"  {m}: {st}")
    print("  original", pick(ro))
    print("  rerun   ", pick(rn))
    return 0 if out["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
