"""Sealed evaluation run for PROTOCOL.md. Refuses to start if the seal does not match or results exist.

python scripts/run_extension.py [run_name]   (default run_name "extension"; writes results/<run_name>/)
"""
import os
import sys

from runlib import PKG, integrity, run_scenes

COHORT_START = 10000
COHORT_SIZE = 30
KMAX4_SCENES = 15
WORKERS = 6


def cohort_jobs():
    jobs = []
    for i in range(COHORT_SIZE):
        jobs.append({"seed": COHORT_START + i, "targets": 2, "snr": 20, "pattern": "8x8",
                     "kmax_list": "2,4" if i < KMAX4_SCENES else "2", "emac": 1})
    return jobs


def preflight(pkg, out_dir):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        return ["no seal at results/freeze.json"]
    problems = integrity.check_seal(pkg)
    if os.path.exists(out_dir):
        problems.append(f"{out_dir} already exists; first results are never overwritten")
    return problems


def main(argv=None, pkg=PKG):
    argv = sys.argv[1:] if argv is None else argv
    out_dir = os.path.join(pkg, "results", argv[0] if argv else "extension")
    problems = preflight(pkg, out_dir)
    if problems:
        print("refusing to run:", *problems, sep="\n  ")
        return 2
    codes = run_scenes(out_dir, cohort_jobs(), WORKERS)
    print("return codes:", codes)
    return 0 if all(c == 0 for c in codes) else 1


if __name__ == "__main__":
    sys.exit(main())
