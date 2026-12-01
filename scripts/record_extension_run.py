"""Write results/extension-run.json after the sealed run: what ran, exit codes, the protocol checks, output hashes.

python scripts/record_extension_run.py [run_name]   (default "extension"; refuses to overwrite an existing record)

Not part of the seal: it only reads the run directory. The sealed receipts carry no output hashes
(run_with_receipt is called without inputs), so every output's sha256 is recorded here instead.
"""
import collections
import glob
import gzip
import json
import math
import os
import re
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
from prt import integrity  # noqa: E402

COHORT = list(range(10000, 10030))
KMAX4 = COHORT[:15]
BASELINE_BAND = (0.0248, 0.0990)
TARGET = 1 / 1.10
ROOT = os.path.dirname(os.path.dirname(PKG))
RUN_CMD = (f"cd {ROOT}/toolkit && python3 -m prt heavy -- "
           f"{PKG}/environment/.venv/bin/python "
           f"{PKG}/scripts/run_extension.py")
ANALYZE_CMD = (f"{PKG}/environment/.venv/bin/python "
               f"{PKG}/scripts/analyze.py "
               f"{PKG}/results/extension")


def rel(path):
    return os.path.relpath(path, PKG)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    name = argv[0] if argv else "extension"
    run_dir = os.path.join(PKG, "results", name)
    log_path = os.path.join(PKG, "results", f"{name}-runner.log")
    log = open(log_path).read() if os.path.exists(log_path) else ""
    m = re.search(r"runner exit=(\d+)", log)
    exit_code = int(m.group(1)) if m else None

    with open(os.path.join(run_dir, "progress.jsonl")) as f:
        progress = [json.loads(line) for line in f if line.strip()]
    receipts = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "receipts", "scene-*.json.gz"))):
        with gzip.open(p) as f:
            r = json.load(f)
        seed = int(re.search(r"scene-(\d+)\.json\.gz$", p).group(1))
        receipts[seed] = {"returncode": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                          "stderr_tail": r["stderr"][-400:] if r["returncode"] else ""}
    scenes = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "scene-*.json"))):
        with open(p) as f:
            rec = json.load(f)
        scenes[rec["seed"]] = rec

    failed = sorted(s for s, r in receipts.items() if r["returncode"] != 0)
    near = [scenes[s]["nrmse"]["near_k2"] for s in COHORT if s in scenes]
    ctrl = [scenes[s]["nrmse"]["knls_k2"] for s in COHORT if s in scenes]
    near_mean = sum(near) / len(near) if near else None
    emac_status = collections.Counter(scenes[s].get("emac_status") for s in COHORT if s in scenes)

    analysis_path = os.path.join(run_dir, "analysis.json")
    primary = None
    if os.path.exists(analysis_path):
        with open(analysis_path) as f:
            primary = json.load(f)["primary"]

    outputs = [log_path] + sorted(glob.glob(os.path.join(run_dir, "**", "*"), recursive=True))
    outputs = [p for p in outputs if os.path.isfile(p)]
    record = {
        "ran": True,
        "label": "actual local execution",
        "run_dir": rel(run_dir),
        "command": RUN_CMD,
        "analysis_command": ANALYZE_CMD,
        "exit_code": exit_code,
        "failure_kept": bool(failed) and all(os.path.exists(os.path.join(run_dir, "receipts", f"scene-{s}.json.gz")) for s in failed),
        "seal": {"freeze_json_sha256": integrity.sha256_file(os.path.join(PKG, "results", "freeze.json")),
                 "check_seal_problems_at_record_time": integrity.check_seal(PKG)},
        "runner_log": log.strip().splitlines(),
        "cohort": {"expected_seeds": len(COHORT), "progress_lines": len(progress), "receipts": len(receipts),
                   "scene_records": len(scenes), "missing_scene_records": [s for s in COHORT if s not in scenes],
                   "nonzero_return_codes": failed,
                   "kmax4_scenes_with_near_k4": sum("near_k4" in scenes[s]["nrmse"] for s in KMAX4 if s in scenes)},
        "receipt_seconds": {"min": min(r["seconds"] for r in receipts.values()) if receipts else None,
                            "max": max(r["seconds"] for r in receipts.values()) if receipts else None},
        "failures": {str(s): receipts[s] for s in failed},
        "protocol_checks": {
            "near_k2_cohort_mean": near_mean,
            "baseline_band": list(BASELINE_BAND),
            "near_mean_inside_baseline_band": None if near_mean is None else BASELINE_BAND[0] <= near_mean <= BASELINE_BAND[1],
            "control_failures_nrmse_above_1_or_nonfinite": sum(not math.isfinite(c) or c > 1.0 for c in ctrl),
            "emac_status_counts": dict(emac_status),
        },
        "primary": primary,
        "target": None if primary is None else {
            "rule": "R at or above 1/1.10 with its 95% interval entirely at or above 1/1.10",
            "threshold": TARGET,
            "met": primary["ratio_mean_nrmse_near_over_control"] >= TARGET and primary["ci95"][0] >= TARGET,
        },
        "outputs": [rel(p) for p in outputs],
        "output_sha256": {rel(p): integrity.sha256_file(p) for p in outputs},
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with integrity.open_new(os.path.join(PKG, "results", f"{name}-run.json")) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({k: record[k] for k in ("exit_code", "cohort", "protocol_checks", "target")}, indent=1))


if __name__ == "__main__":
    main()
