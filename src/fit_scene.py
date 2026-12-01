"""Fit every method on one simulated scene and write its NRMSEs and raw predictions.

python fit_scene.py --seed S --targets K --snr DB --pattern 8x8 --kmax-list K[,K2] --emac 0|1 --out DIR
Writes DIR/scene-<seed>.json and DIR/scene-<seed>.npz; refuses to overwrite either.
"""
import argparse
import json
import os
import time

import numpy as np
import torch

from emac import fit_emac
from knls import fit_knls
from near_model import fit_near
from near_sim import PATTERNS, nrmse, observed, scene


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--targets", type=int, required=True)
    ap.add_argument("--snr", type=float, required=True)
    ap.add_argument("--pattern", default="8x8")
    ap.add_argument("--kmax-list", default="")
    ap.add_argument("--emac", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(1)
    kmax_list = [int(k) for k in a.kmax_list.split(",")] if a.kmax_list else [a.targets]
    base = os.path.join(a.out, f"scene-{a.seed}")
    for ext in (".json", ".npz"):
        if os.path.exists(base + ext):
            raise SystemExit(f"refusing to overwrite {base + ext}")

    clean, noisy, angles, amp = scene(a.seed, a.targets, a.snr)
    S = PATTERNS[a.pattern]
    sigma_n = 10.0 ** (-a.snr / 20.0)
    rec = {"seed": a.seed, "targets": a.targets, "snr_db": a.snr, "pattern": a.pattern,
           "angles_deg": angles.tolist(), "abs_amplitudes": np.abs(amp).tolist(), "nrmse": {}, "seconds": {}}
    preds = {"clean": clean, "noisy": noisy}
    rec["nrmse"]["benchmark_full_noisy"] = nrmse(noisy, clean)

    for k in kmax_list:
        t = time.time()
        pred, warm = fit_near(noisy, S, k, seed=a.seed)
        rec["seconds"][f"near_k{k}"] = round(time.time() - t, 3)
        rec["nrmse"][f"near_k{k}"] = nrmse(pred, clean)
        preds[f"near_k{k}"] = pred
        if k == a.targets:
            rec["nrmse"]["near_without_reg"] = nrmse(warm, clean)
            preds["near_without_reg"] = warm
        t = time.time()
        full, *_ = fit_knls(observed(noisy, a.pattern), S, k)
        rec["seconds"][f"knls_k{k}"] = round(time.time() - t, 4)
        rec["nrmse"][f"knls_k{k}"] = nrmse(full, clean)
        preds[f"knls_k{k}"] = full

    if a.emac:
        t = time.time()
        z, status = fit_emac(noisy, S, sigma_n)
        rec["seconds"]["emac"] = round(time.time() - t, 3)
        rec["emac_status"] = status
        rec["nrmse"]["emac"] = nrmse(z, clean) if z is not None else None
        preds["emac"] = z

    os.makedirs(a.out, exist_ok=True)
    with open(base + ".npz", "xb") as f:
        np.savez_compressed(f, **preds)
    with open(base + ".json", "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec["nrmse"]))


if __name__ == "__main__":
    main()
