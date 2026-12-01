#!/usr/bin/env python3
"""Separate validator for one study-005 evaluation run directory.

Sources: PROTOCOL.md (Data, Evaluation cohort, Primary endpoint, Analysis plan, Validation scope) and the
NRMSE definition in the paper's Appendix C.1.2, mean over scenes of ||Y_hat - Y||_F / ||Y||_F. Nothing is
imported from src/ or scripts/; the scene generator is rebuilt from the formula and seed rule in PROTOCOL.md.

  python validate/validate_extension.py --run results/extension --record results/extension-run.json \
      --out results/extension-validation.json
"""
import argparse
import copy
import gzip
import hashlib
import json
import math
import os
import re
import sys
from datetime import datetime, timedelta

import numpy as np
from scipy.stats import wilcoxon

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

K = 2
SNR_DB = 20.0
GRID = 20
PATTERN = "8x8"
COHORT = list(range(10000, 10030))
KMAX4_SUBSET = list(range(10000, 10015))
DEV_SEEDS = set(range(0, 9)) | set(range(900, 906))  # PROTOCOL.md Evaluation cohort; results/exposure-ledger.md
BOOT_RESAMPLES = 10_000
BOOT_SEED = 20261201
MARGIN = 1.10
DISCORDANT_REL = 0.01
DISCORDANT_FLOOR = 10
CONTROL_FAIL_SHARE = 0.10
BASELINE_BAND = (0.0248, 0.0990)
ALL_SCENES = ("benchmark_full_noisy", "near_k2", "near_without_reg", "knls_k2", "emac")
SUBSET_ONLY = ("near_k4", "knls_k4")
NRMSE_REL_TOL = 1e-9
ARRAY_TOL = 1e-9


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def regenerate(seed, k=K, snr_db=SNR_DB):
    """PROTOCOL.md Data. The protocol fixes the two PCG64 streams; the draw order inside each stream
    (theta for all targets, then phi, then Re x, then Im x; then Re and Im of the unit noise, row-major)
    was found by matching scene 10000's stored angles and is then required to hold for every scene."""
    def stream(i):
        return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, k, i])))
    g = stream(0)
    theta = g.uniform(-60, 60, k)
    phi = g.uniform(-60, 60, k)
    x = (g.standard_normal(k) + 1j * g.standard_normal(k)) / np.sqrt(2)
    r, c = np.meshgrid(np.arange(GRID), np.arange(GRID), indexing="ij")
    th, ph = np.deg2rad(theta), np.deg2rad(phi)
    clean = np.zeros((GRID, GRID), complex)
    for i in range(k):
        clean += x[i] * np.exp(1j * np.pi * (c * np.sin(ph[i]) * np.cos(th[i]) + r * np.sin(ph[i]) * np.sin(th[i])))
    g = stream(1)
    unit = (g.standard_normal((GRID, GRID)) + 1j * g.standard_normal((GRID, GRID))) / np.sqrt(2)
    return {"theta": theta, "phi": phi, "x": x, "clean": clean, "noise": 10 ** (-snr_db / 20) * unit}


def nrmse(estimate, truth):
    return float(np.linalg.norm(estimate - truth) / np.linalg.norm(truth))


def slowest_frequency(seed):
    """Largest of a target's two spatial frequencies (pi sin(phi) cos(theta), pi sin(phi) sin(theta)), minimised over targets."""
    g = regenerate(seed)
    th, ph = np.deg2rad(g["theta"]), np.deg2rad(g["phi"])
    w = np.maximum(np.abs(np.pi * np.sin(ph) * np.cos(th)), np.abs(np.pi * np.sin(ph) * np.sin(th)))
    return {"target": int(np.argmin(w)), "theta_deg": float(g["theta"][np.argmin(w)]), "phi_deg": float(g["phi"][np.argmin(w)]),
            "max_abs_frequency": float(w.min())}


def receipt_nrmse(receipt):
    lines = [ln for ln in (receipt or {}).get("stdout", "").splitlines() if ln.strip().startswith("{")]
    return json.loads(lines[-1]) if lines else None


def load_run(run_dir):
    scenes, orphans = {}, []
    names = sorted(os.listdir(run_dir))
    for name in names:
        m = re.fullmatch(r"scene-(\d+)\.(json|npz)", name)
        if not m:
            continue
        seed = int(m.group(1))
        if m.group(2) == "npz":
            if f"scene-{seed}.json" not in names:
                orphans.append(name)
            continue
        with open(os.path.join(run_dir, name)) as f:
            js = json.load(f)
        npz = os.path.join(run_dir, f"scene-{seed}.npz")
        arrays = {}
        if os.path.exists(npz):
            with np.load(npz, allow_pickle=False) as z:
                arrays = {key: z[key] for key in z.files}
        rpath = os.path.join(run_dir, "receipts", f"scene-{seed}.json.gz")
        receipt = None
        if os.path.exists(rpath):
            with gzip.open(rpath) as f:
                receipt = json.loads(f.read())
        scenes[seed] = {"json": js, "arrays": arrays, "receipt": receipt}
    progress = []
    ppath = os.path.join(run_dir, "progress.jsonl")
    if os.path.exists(ppath):
        with open(ppath) as f:
            progress = [json.loads(ln) for ln in f if ln.strip()]
    return {"run_dir": os.path.abspath(run_dir), "scenes": scenes, "orphans": orphans, "progress": progress}


def boot_ratio(a, b, resamples=BOOT_RESAMPLES, seed=BOOT_SEED):
    """Paired percentile bootstrap of mean(a) / mean(b), PCG64 seeded as PROTOCOL.md Analysis plan states."""
    rng = np.random.Generator(np.random.PCG64(seed))
    idx = rng.integers(0, len(a), size=(resamples, len(a)))
    ratios = a[idx].mean(axis=1) / b[idx].mean(axis=1)
    lo, hi = np.percentile(ratios, [2.5, 97.5])
    return [float(a.mean() / b.mean()), float(lo), float(hi)]


def decide(lo, hi, discordant):
    if discordant < DISCORDANT_FLOOR:
        return "inconclusive"
    if hi < 1 / MARGIN:
        return "NEAR better"
    if lo > MARGIN:
        return "control better"
    if lo >= 1 / MARGIN and hi <= MARGIN:
        return "tie"
    return "inconclusive"


def recompute(data):
    """Endpoint and every count, from the regenerated truth and the saved estimates only."""
    seeds = sorted(s for s in data["scenes"] if s in COHORT)
    per = {}
    for s in seeds:
        truth, arr = regenerate(s)["clean"], data["scenes"][s]["arrays"]
        keys = {m: "noisy" if m == "benchmark_full_noisy" else m for m in ALL_SCENES + SUBSET_ONLY}
        per[s] = {m: nrmse(arr[key], truth) for m, key in keys.items() if key in arr}
    near = np.array([per[s]["near_k2"] for s in seeds])
    ctrl = np.array([per[s]["knls_k2"] for s in seeds])
    ratio, lo, hi = boot_ratio(near, ctrl)
    near_wins = int(np.sum(near < (1 - DISCORDANT_REL) * ctrl))
    control_wins = int(np.sum(ctrl < (1 - DISCORDANT_REL) * near))
    failures = int(np.sum(~np.isfinite(ctrl) | (ctrl > 1.0)))
    decision = decide(lo, hi, near_wins + control_wins)
    if failures > CONTROL_FAIL_SHARE * len(seeds):
        decision = "control failure"
    means = {m: {"mean": float(np.mean([per[s][m] for s in seeds if m in per[s]])), "n": sum(m in per[s] for s in seeds)}
             for m in ALL_SCENES + SUBSET_ONLY}
    sub = [s for s in seeds if all(m in per[s] for m in SUBSET_ONLY)]
    col = lambda m: np.array([per[s][m] for s in sub])
    status = {}
    for s in seeds:
        st = data["scenes"][s]["json"].get("emac_status")
        status[st] = status.get(st, 0) + 1
    return {
        "n_scenes": len(seeds), "seeds": seeds, "per_scene_nrmse": per,
        "primary_endpoint": ratio, "ci95": [lo, hi], "near_wins": near_wins, "control_wins": control_wins,
        "discordant": near_wins + control_wins, "control_failures": failures, "decision": decision,
        "target_met": bool(ratio >= 1 / MARGIN and lo >= 1 / MARGIN),
        "near_k2_inside_baseline_band": bool(BASELINE_BAND[0] <= means["near_k2"]["mean"] <= BASELINE_BAND[1]),
        "means": means,
        "kmax4_subset": {"n": len(sub), "near_k4_over_near_k2": boot_ratio(col("near_k4"), col("near_k2")),
                         "knls_k4_over_knls_k2": boot_ratio(col("knls_k4"), col("knls_k2")),
                         "near_k4_over_knls_k4": boot_ratio(col("near_k4"), col("knls_k4"))} if sub else {"n": 0},
        "wilcoxon_p_two_sided": float(wilcoxon(near - ctrl).pvalue),
        "near_k2_seconds_mean": float(np.mean([data["scenes"][s]["json"]["seconds"]["near_k2"] for s in seeds])),
        "emac_status_counts": status,
        "ratio_per_scene_min_median_max": [float((near / ctrl).min()), float(np.median(near / ctrl)), float((near / ctrl).max())],
        "largest_share_scene": {"seed": seeds[int(np.argmax(near))], "share_of_near_sum": float(near.max() / near.sum()),
                                "share_of_control_sum": float(ctrl[int(np.argmax(near))] / ctrl.sum()),
                                "slowest_spatial_frequency_rad_per_step": slowest_frequency(seeds[int(np.argmax(near))])},
        "n_receipts": sum(data["scenes"][s]["receipt"] is not None for s in seeds),
        "n_progress_lines": len(data["progress"]),
        "receipt_seconds_min_max": [min(data["scenes"][s]["receipt"]["seconds"] for s in seeds),
                                    max(data["scenes"][s]["receipt"]["seconds"] for s in seeds)],
    }


def canonical(verdict):
    v = str(verdict or "").lower()
    if v.startswith("inconclusive"):
        return "inconclusive"
    if v.startswith("failure") or v.startswith("control failure"):
        return "control failure"
    return v


def close(a, b, rel=NRMSE_REL_TOL, abs_tol=0.0):
    return a is not None and b is not None and math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_tol)


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def semantic_checks(data, reported, sealed_at):
    """Every check that can be run on the loaded data. Disk hash checks are separate (see disk_checks)."""
    ck = Checks()
    sc = data["scenes"]
    seeds = sorted(sc)

    ck.add("membership: scene records are exactly seeds 10000 to 10029", seeds == COHORT and not data["orphans"],
           f"{len(seeds)} scene records; missing {sorted(set(COHORT) - set(seeds))}; extra {sorted(set(seeds) - set(COHORT))}; orphan files {data['orphans']}")
    has_sub = sorted(s for s in seeds if all(m in sc[s]["json"].get("nrmse", {}) and m in sc[s]["arrays"] for m in SUBSET_ONLY))
    ck.add("membership: K_max 4 arm is exactly seeds 10000 to 10014", has_sub == KMAX4_SUBSET, f"{len(has_sub)} scenes carry near_k4 and knls_k4")
    missing = [(s, m) for s in seeds for m in ALL_SCENES
               if m not in sc[s]["json"].get("nrmse", {}) or (m != "benchmark_full_noisy" and m not in sc[s]["arrays"])]
    missing += [(s, a) for s in seeds for a in ("clean", "noisy") if a not in sc[s]["arrays"]]
    ck.add("membership: every scene has the 5 all-scene methods and both reference arrays", not missing, f"missing {missing[:6]}")

    ck.add("split: cohort seeds are disjoint from the development seeds", not (set(seeds) & DEV_SEEDS),
           f"overlap {sorted(set(seeds) & DEV_SEEDS)}")
    dev_dir = os.path.join(PKG, "results", "baseline", "dev-run1")
    dev_seeds = sorted(int(m.group(1)) for n in os.listdir(dev_dir) if (m := re.fullmatch(r"scene-(\d+)\.json", n))) if os.path.isdir(dev_dir) else []
    ck.add("split: dev-run1 scenes lie outside the cohort", not (set(dev_seeds) & set(COHORT)), f"dev-run1 seeds {dev_seeds}")
    prog = {}
    for p in data["progress"]:
        prog.setdefault(p.get("seed"), []).append(p)
    early = [p["seed"] for p in data["progress"]
             if datetime.strptime(p["at"], "%Y-%m-%dT%H:%M:%S%z") - timedelta(seconds=p["seconds"]) < sealed_at]
    ck.add("split: every scene started after the seal time (finish time minus receipt seconds)", not early and bool(data["progress"]),
           f"started before seal: {early}")

    bad_id, bad_cmd = [], []
    for s in seeds:
        js = sc[s]["json"]
        if (js.get("seed"), js.get("targets"), js.get("snr_db"), js.get("pattern")) != (s, K, SNR_DB, PATTERN):
            bad_id.append(s)
        cmd = (sc[s]["receipt"] or {}).get("cmd", [])
        arg = {cmd[i]: cmd[i + 1] for i in range(len(cmd) - 1) if cmd[i].startswith("--")}
        want = {"--seed": str(s), "--targets": str(K), "--snr": "20", "--pattern": PATTERN,
                "--kmax-list": "2,4" if s in KMAX4_SUBSET else "2", "--emac": "1", "--out": data["run_dir"]}
        rc = (sc[s]["receipt"] or {}).get("returncode")
        if any(arg.get(k2) != v for k2, v in want.items()) or rc != 0 or (sc[s]["receipt"] or {}).get("timed_out"):
            bad_cmd.append(s)
    ck.add("identity: scene JSON seed and settings match the file name and the cohort rule", not bad_id, f"bad {bad_id}")
    ck.add("identity: receipt command, return code and output directory match the cohort rule", not bad_cmd, f"bad {bad_cmd}")
    bad_prog = [s for s in seeds if len(prog.get(s, [])) != 1 or prog[s][0].get("returncode") != 0]
    ck.add("identity: one progress line per scene with return code 0", not bad_prog and len(data["progress"]) == len(seeds),
           f"{len(data['progress'])} lines; bad {bad_prog}")

    bad_param, worst_clean, worst_noise, bad_clean, bad_noise = [], 0.0, 0.0, [], []
    for s in seeds:
        g = regenerate(s)
        js, arr = sc[s]["json"], sc[s]["arrays"]
        ang = np.array(js.get("angles_deg", []), float)
        amp = np.array(js.get("abs_amplitudes", []), float)
        want = np.stack([g["theta"], g["phi"]], axis=1)
        if ang.shape != want.shape or amp.shape != (K,) or np.abs(ang - want).max() > 1e-9 or np.abs(amp - np.abs(g["x"])).max() > 1e-12:
            bad_param.append(s)
        if "clean" in arr:
            d = float(np.abs(arr["clean"] - g["clean"]).max())
            worst_clean = max(worst_clean, d)
            if d > ARRAY_TOL:
                bad_clean.append(s)
        if "noisy" in arr and "clean" in arr:
            d = float(np.abs(arr["noisy"] - g["clean"] - g["noise"]).max())
            worst_noise = max(worst_noise, d)
            if d > ARRAY_TOL:
                bad_noise.append(s)
    ck.add("regeneration: angles and amplitude magnitudes follow the seed rule", not bad_param, f"bad {bad_param}")
    ck.add("regeneration: saved noiseless response equals the PROTOCOL.md Data formula", not bad_clean,
           f"max abs difference {worst_clean:.2e} over {len(seeds)} scenes; bad {bad_clean}")
    ck.add("regeneration: saved noisy array equals the noiseless response plus sigma_n times the unit noise stream", not bad_noise,
           f"max abs difference {worst_noise:.2e}; bad {bad_noise}")

    bad_metric, bad_receipt, worst = [], [], 0.0
    for s in seeds:
        truth = regenerate(s)["clean"]
        stored = sc[s]["json"].get("nrmse", {})
        rec = receipt_nrmse(sc[s]["receipt"])
        if rec != stored:
            bad_receipt.append(s)
        for m, v in stored.items():
            est = sc[s]["arrays"].get("noisy" if m == "benchmark_full_noisy" else m)
            got = nrmse(est, truth) if est is not None else None
            if got is None or not close(got, v):
                bad_metric.append((s, m))
            else:
                worst = max(worst, abs(got - v) / max(abs(v), 1e-300))
    ck.add("metric: every per-scene NRMSE recomputed from the saved estimate and the regenerated truth matches the scene JSON",
           not bad_metric, f"largest relative difference {worst:.1e}; bad {bad_metric[:6]}")
    ck.add("metric: receipt stdout carries the same NRMSE values as the scene JSON", not bad_receipt, f"bad {bad_receipt}")

    bad_label = []
    for s in seeds:
        arr = sc[s]["arrays"]
        for m, rank_cap, low_rank in (("knls_k2", 2, True), ("knls_k4", 4, True), ("near_k2", 2, False), ("near_k4", 4, False), ("near_without_reg", 2, False)):
            if m in arr:
                sv = np.linalg.svd(arr[m], compute_uv=False)
                tail = sv[rank_cap] / sv[0]
                if (tail >= 1e-10) if low_rank else (tail <= 1e-6):
                    bad_label.append((s, m, f"{tail:.1e}"))
    ck.add("labels: control outputs have rank at most K (resynthesis of K exponentials); NEAR outputs are not exactly rank K",
           not bad_label, f"violations {bad_label[:6]}")

    if not (seeds == COHORT and not missing):
        ck.add("endpoint: recomputed", False, "cohort incomplete, endpoint not recomputed")
        return ck, None
    rc = recompute(data)
    ck.add("endpoint: recomputed R, interval and decision", True,
           f"R {rc['primary_endpoint']:.6f}, 95% interval [{rc['ci95'][0]:.6f}, {rc['ci95'][1]:.6f}], decision {rc['decision']}, "
           f"discordant {rc['discordant']} of {rc['n_scenes']}, control failures {rc['control_failures']} of {rc['n_scenes']}")
    compare_reported(ck, rc, reported)
    return ck, rc


def compare_reported(ck, rc, reported):
    an = reported.get("analysis")
    if an is not None:
        pr = an.get("primary", {})
        ok = (an.get("n_scenes") == rc["n_scenes"] and an.get("seeds") == rc["seeds"]
              and close(pr.get("ratio_mean_nrmse_near_over_control"), rc["primary_endpoint"])
              and pr.get("near_wins") == rc["near_wins"] and pr.get("control_wins") == rc["control_wins"]
              and pr.get("control_failures") == rc["control_failures"]
              and canonical(pr.get("verdict")) == canonical(rc["decision"])
              and (close(pr.get("margin"), MARGIN - 1, rel=1e-12) or close(pr.get("margin"), MARGIN, rel=1e-12)))
        ck.add("reported: analysis.json primary point estimate, counts and verdict equal the recomputation", ok,
               f"reported R {pr.get('ratio_mean_nrmse_near_over_control')}, wins NEAR {pr.get('near_wins')} control {pr.get('control_wins')}, "
               f"failures {pr.get('control_failures')}, verdict {pr.get('verdict')!r}")
        ci = pr.get("ci95") or [None, None]
        ck.add("reported: analysis.json 95% interval equals the protocol bootstrap (PCG64 seed 20261201, 10,000 resamples)",
               close(ci[0], rc["ci95"][0], rel=1e-12) and close(ci[1], rc["ci95"][1], rel=1e-12),
               f"reported {ci}, recomputed {rc['ci95']}")
        se = an.get("secondary", {})
        bad = [m for m in ALL_SCENES + SUBSET_ONLY
               if not (close(se.get(f"mean_nrmse_{m}", {}).get("mean"), rc["means"][m]["mean"]) and se.get(f"mean_nrmse_{m}", {}).get("n") == rc["means"][m]["n"])]
        sub = se.get("kmax4_subset", {})
        bad += [k for k in ("near_k4_over_near_k2", "knls_k4_over_knls_k2", "near_k4_over_knls_k4")
                if not all(close(a, b, rel=1e-12) for a, b in zip(sub.get(k) or [None] * 3, rc["kmax4_subset"].get(k, [None] * 3)))]
        bad += [] if sub.get("n") == rc["kmax4_subset"]["n"] else ["kmax4 n"]
        bad += [] if close(se.get("wilcoxon_p_two_sided"), rc["wilcoxon_p_two_sided"], rel=1e-6) else ["wilcoxon"]
        bad += [] if close(se.get("near_k2_seconds_mean"), rc["near_k2_seconds_mean"]) else ["near_k2_seconds_mean"]
        ck.add("reported: analysis.json secondary means, scene counts, subset ratios and Wilcoxon p equal the recomputation", not bad, f"differ: {bad}")
    rec = reported.get("record")
    if rec is not None:
        co, pc, pr = rec.get("cohort", {}), rec.get("protocol_checks", {}), rec.get("primary", {})
        secs = rec.get("receipt_seconds", {})
        ok = (co.get("expected_seeds") == 30 and co.get("scene_records") == rc["n_scenes"] and co.get("receipts") == rc["n_receipts"]
              and co.get("progress_lines") == rc["n_progress_lines"] and co.get("missing_scene_records") == [] and co.get("nonzero_return_codes") == []
              and [secs.get("min"), secs.get("max")] == rc["receipt_seconds_min_max"]
              and co.get("kmax4_scenes_with_near_k4") == rc["kmax4_subset"]["n"]
              and close(pc.get("near_k2_cohort_mean"), rc["means"]["near_k2"]["mean"])
              and pc.get("near_mean_inside_baseline_band") == rc["near_k2_inside_baseline_band"]
              and list(pc.get("baseline_band", [])) == list(BASELINE_BAND)
              and pc.get("control_failures_nrmse_above_1_or_nonfinite") == rc["control_failures"]
              and pc.get("emac_status_counts") == rc["emac_status_counts"]
              and close(pr.get("ratio_mean_nrmse_near_over_control"), rc["primary_endpoint"])
              and canonical(pr.get("verdict")) == canonical(rc["decision"])
              and rec.get("target", {}).get("met") == rc["target_met"])
        ck.add("reported: run record counts, protocol checks, primary block and target equal the recomputation", ok,
               f"record cohort {co}; protocol checks {pc}; target met {rec.get('target', {}).get('met')}")


def disk_checks(pkg, run_dir, record_path):
    ck = Checks()
    with open(os.path.join(pkg, "results", "freeze.json")) as f:
        seal = json.load(f)
    changed = [rel for rel, d in seal["files"].items() if not os.path.exists(os.path.join(pkg, rel)) or sha256(os.path.join(pkg, rel)) != d]
    ck.add("hashes: the 15 sealed files match results/freeze.json", not changed and len(seal["files"]) == 15,
           f"{len(seal['files'])} sealed files; changed {changed}")
    if record_path:
        with open(record_path) as f:
            listed = json.load(f).get("output_sha256", {})
        bad = [rel for rel, d in listed.items() if not os.path.exists(os.path.join(pkg, rel)) or sha256(os.path.join(pkg, rel)) != d]
        rel_run = os.path.relpath(run_dir, pkg)
        on_disk = sorted(os.path.relpath(os.path.join(dp, n), pkg) for dp, _, ns in os.walk(run_dir) for n in ns if n != ".DS_Store")
        unlisted = [r for r in on_disk if r not in listed]
        ck.add(f"hashes: every output listed in {os.path.relpath(record_path, pkg)} matches its sha256", not bad and bool(listed),
               f"{len(listed)} listed; mismatched {bad}")
        ck.add(f"hashes: no file in {rel_run} is missing from the run record", not unlisted, f"{len(on_disk)} files on disk; unlisted {unlisted}")
    return ck


def corrupt(data, analysis_path, name):
    d = copy.deepcopy(data)
    sc = d["scenes"]

    def swap_in_scene(s, a, b):
        sc[s]["arrays"][a], sc[s]["arrays"][b] = sc[s]["arrays"][b], sc[s]["arrays"][a]
        n = sc[s]["json"]["nrmse"]
        n[a], n[b] = n[b], n[a]
        sc[s]["receipt"]["stdout"] = json.dumps(n) + "\n"

    if name == "label flip: NEAR and control swapped in scene 10005 (arrays, scene JSON and receipt all consistent)":
        swap_in_scene(10005, "near_k2", "knls_k2")
    elif name == "reorder: NEAR results shifted by one scene against the control (arrays, JSON and receipts moved together)":
        arrs = [sc[s]["arrays"]["near_k2"] for s in COHORT]
        vals = [sc[s]["json"]["nrmse"]["near_k2"] for s in COHORT]
        for i, s in enumerate(COHORT):
            sc[s]["arrays"]["near_k2"] = arrs[i - 1]
            sc[s]["json"]["nrmse"]["near_k2"] = vals[i - 1]
            sc[s]["receipt"]["stdout"] = json.dumps(sc[s]["json"]["nrmse"]) + "\n"
    elif name == "score change: NEAR NRMSE of scene 10013 halved in the scene JSON and the receipt":
        sc[10013]["json"]["nrmse"]["near_k2"] *= 0.5
        sc[10013]["receipt"]["stdout"] = json.dumps(sc[10013]["json"]["nrmse"]) + "\n"
    elif name == "score change: NEAR estimate of scene 10000 moved halfway to the truth, scene JSON and receipt rewritten to match":
        truth = regenerate(10000)["clean"]
        sc[10000]["arrays"]["near_k2"] = 0.5 * (sc[10000]["arrays"]["near_k2"] + truth)
        sc[10000]["json"]["nrmse"]["near_k2"] = nrmse(sc[10000]["arrays"]["near_k2"], truth)
        sc[10000]["receipt"]["stdout"] = json.dumps(sc[10000]["json"]["nrmse"]) + "\n"
    elif name == "score change: reported R in analysis.json multiplied by 0.9":
        return d, "scale_R"
    elif name == "membership change: scene 10029 dropped":
        del sc[10029]
    elif name == "membership change: scene 10029 replaced by development scene 1 relabelled as 10029":
        dev = load_run(os.path.join(PKG, "results", "baseline", "dev-run1"))["scenes"][1]
        dev["json"]["seed"] = 10029
        cmd = dev["receipt"]["cmd"]
        cmd[cmd.index("--seed") + 1] = "10029"
        sc[10029] = dev
    elif name == "membership change: scene 10014 drops its K_max 4 fits":
        for m in SUBSET_ONLY:
            sc[10014]["arrays"].pop(m)
            sc[10014]["json"]["nrmse"].pop(m)
        sc[10014]["receipt"]["stdout"] = json.dumps(sc[10014]["json"]["nrmse"]) + "\n"
    else:
        raise ValueError(name)
    return d, None


CORRUPTIONS = [
    "label flip: NEAR and control swapped in scene 10005 (arrays, scene JSON and receipt all consistent)",
    "reorder: NEAR results shifted by one scene against the control (arrays, JSON and receipts moved together)",
    "score change: NEAR NRMSE of scene 10013 halved in the scene JSON and the receipt",
    "score change: NEAR estimate of scene 10000 moved halfway to the truth, scene JSON and receipt rewritten to match",
    "score change: reported R in analysis.json multiplied by 0.9",
    "membership change: scene 10029 dropped",
    "membership change: scene 10029 replaced by development scene 1 relabelled as 10029",
    "membership change: scene 10014 drops its K_max 4 fits",
]
# Detectable only against a reported endpoint, so skipped for a run directory with no analysis.json and no run record.
NEEDS_REPORT = set(CORRUPTIONS[3:5])

INDEPENDENCE = (
    "Written by an agent that did not write src/ or scripts/; it imports neither. The computations use PROTOCOL.md, the paper's "
    "Appendix C.1.2 and the raw run files only. Not blind to the claimed direction: the stage card required reading CONTINUATION.md "
    "first, and its stage 9 entry states the reported R, interval and verdict. analysis.json and the run record are read only for the "
    "reported-versus-recomputed checks and the hash check. PROTOCOL.md fixes the two PCG64 streams but not the draw order inside them; "
    "the order used in regenerate() was found by matching scene 10000's stored angles and then has to hold for every scene. "
    "scripts/run_extension.py and scripts/runlib.py (runner only, no metric code) were read before this file was written, to start "
    "the rerun; scripts/analyze.py was read after the recomputation matched, and canonical() was then added to accept its "
    "longer inconclusive and failure verdict strings."
)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/extension")
    ap.add_argument("--analysis", default=None, help="default: <run>/analysis.json when it exists")
    ap.add_argument("--record", default=None, help="run record with output_sha256, e.g. results/extension-run.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    run_dir = os.path.join(PKG, a.run)
    analysis_path = os.path.join(PKG, a.analysis) if a.analysis else os.path.join(run_dir, "analysis.json")
    record_path = os.path.join(PKG, a.record) if a.record else None
    out_path = os.path.join(PKG, a.out)

    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        sealed_at = datetime.strptime(json.load(f)["sealed_at"], "%Y-%m-%dT%H:%M:%S%z")
    data = load_run(run_dir)
    reported = {"analysis": None, "record": None}
    if os.path.exists(analysis_path):
        with open(analysis_path) as f:
            reported["analysis"] = json.load(f)
    if record_path:
        with open(record_path) as f:
            reported["record"] = json.load(f)

    disk = disk_checks(PKG, run_dir, record_path)
    sem, rc = semantic_checks(data, reported, sealed_at)
    checks = disk.items + sem.items

    tests = []
    for name in CORRUPTIONS:
        if name in NEEDS_REPORT and reported["analysis"] is None and reported["record"] is None:
            continue
        bad, special = corrupt(data, analysis_path, name)
        rep = copy.deepcopy(reported)
        if special == "scale_R":
            rep["analysis" if rep["analysis"] is not None else "record"]["primary"]["ratio_mean_nrmse_near_over_control"] *= 0.9
        ck, _ = semantic_checks(bad, rep, sealed_at)
        failed = ck.failed()
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})

    inputs = {os.path.relpath(p, PKG): sha256(p) for p in sorted(
        [os.path.join(dp, n) for dp, _, ns in os.walk(run_dir) for n in ns if n != ".DS_Store"]
        + [os.path.join(PKG, "PROTOCOL.md"), os.path.join(PKG, "results", "freeze.json")]
        + ([record_path] if record_path else []))}
    out = {
        "validator": os.path.relpath(os.path.abspath(__file__), PKG),
        "label": "separately implemented local validation",
        "run": a.run,
        "inputs": inputs,
        "passed": all(c["ok"] for c in checks) and bool(tests) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "corruption_note": "Corruptions are applied in memory and checked with every check except the on-disk hash checks, so each rejection comes from recomputation, not from a changed file hash.",
        "recomputed": None if rc is None else {k: v for k, v in rc.items() if k != "per_scene_nrmse"},
        "recomputed_per_scene_nrmse": None if rc is None else {str(s): v for s, v in rc["per_scene_nrmse"].items()},
        "sources": ["PROTOCOL.md (Data, Evaluation cohort, Primary endpoint, Analysis plan, Validation scope)",
                    "paper Appendix C.1.2 NRMSE: mean over scenes of ||Y_hat - Y||_F / ||Y||_F"],
        "validator_sha256": sha256(os.path.abspath(__file__)),
        "independence_note": INDEPENDENCE,
    }
    with open(out_path, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(("PASS" if out["passed"] else "FAIL"), "validation", a.run, "->", a.out)
    for c in checks:
        print(" ", "ok  " if c["ok"] else "FAIL", c["name"], "|", c["detail"][:160])
    for t in tests:
        print(" ", "rejected" if t["rejected"] else "ACCEPTED", t["name"], "|", ", ".join(t["failed_checks"])[:200])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
