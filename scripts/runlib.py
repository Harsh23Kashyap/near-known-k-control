"""Shared runner: one fit_scene.py subprocess per scene, one gzip receipt per subprocess, JSONL progress."""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
from prt import integrity  # noqa: E402

PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
SRC = os.path.join(PKG, "src")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0", "HOME": "/tmp"}


def run_scenes(out_dir, jobs, workers):
    """jobs: list of dicts with seed, targets, snr, pattern, kmax_list, emac. out_dir must not exist yet."""
    os.makedirs(out_dir, exist_ok=False)
    os.makedirs(os.path.join(out_dir, "receipts"))
    progress = os.path.join(out_dir, "progress.jsonl")

    def one(job):
        cmd = [PY, os.path.join(SRC, "fit_scene.py"), "--seed", str(job["seed"]), "--targets", str(job["targets"]),
               "--snr", str(job["snr"]), "--pattern", job["pattern"], "--kmax-list", job["kmax_list"],
               "--emac", str(job["emac"]), "--out", out_dir]
        receipt = os.path.join(out_dir, "receipts", f"scene-{job['seed']}.json.gz")
        rec = integrity.run_with_receipt(cmd, receipt, cwd=SRC, timeout=3600, env=CLEAN_ENV)
        integrity.append_progress(progress, {"seed": job["seed"], "returncode": rec["returncode"],
                                             "seconds": rec["seconds"], "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        return rec["returncode"]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        codes = list(pool.map(one, jobs))
    return codes


def collect(out_dir):
    rows = []
    for name in sorted(os.listdir(out_dir)):
        if name.startswith("scene-") and name.endswith(".json"):
            with open(os.path.join(out_dir, name)) as f:
                rows.append(json.load(f))
    return rows
