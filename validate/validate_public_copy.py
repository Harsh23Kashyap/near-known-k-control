#!/usr/bin/env python3
"""Run validate_extension.py on the path-free copies, so the public release can check itself.

The public release has no results/extension-run.json and no per-scene receipts (both hold local paths), and its
PROTOCOL.md has those paths replaced, so validate_extension.py stops there. This script reads the copies in
results/public/ (written by scripts/make_public_records.py) in their place and runs the same checks and the same
8 planted corruptions, with three differences, each named in its check:
- a receipt's --out is compared with the run directory written as "./results/<name>", the form the copies use;
- PROTOCOL.md passes the seal check if its sha256 is the sealed one, or equals the path-replaced sha256 that
  results/public/public-copies.json records for the sealed file;
- a listed output that is absent (a withheld receipt) passes the hash check only if public-copies.json records
  the listed sha256 as the source of a path-free copy that is present and unchanged.
It imports validate_extension.py from this folder and nothing from src/ or scripts/.

  python validate/validate_public_copy.py --out <file>   (run from the package root or the public release root)
"""
import argparse
import copy
import json
import os
import re
import sys
from datetime import datetime

import validate_extension as ve

PKG = ve.PKG
PUBLIC = os.path.join(PKG, "results", "public")
LOAD_RUN = ve.load_run

NOTE = ("Wrapper written at the packaging stage, after every result was known. It adds no computation of its own: "
        "the regeneration, the recomputation, the comparisons with the reported values and the 8 corruptions are "
        "validate_extension.py's, run on the path-free receipts and run record in results/public/.")


def path_free_receipts(run_rel):
    folder = os.path.join(PUBLIC, "receipts", run_rel[len("results/"):].replace("/", "-"))
    receipts = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        m = re.fullmatch(r"scene-(\d+)\.json", name)
        if m:
            with open(os.path.join(folder, name)) as f:
                receipts[int(m.group(1))] = json.load(f)
    return receipts


def load_run_path_free(run_dir):
    """validate_extension.load_run, with each receipt and the run directory taken in their path-free form."""
    data = LOAD_RUN(run_dir)
    rel = os.path.relpath(os.path.abspath(run_dir), PKG)
    receipts = path_free_receipts(rel)
    for seed, scene in data["scenes"].items():
        scene["receipt"] = receipts.get(seed)
    data["run_dir"] = "./" + rel
    return data


def disk_checks(run_dir, record_path, manifest):
    ck = ve.Checks()
    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        seal = json.load(f)
    replaced = {e["file"]: e for e in manifest["path_replaced_in_public_release"]}
    changed, through_copy = [], []
    for rel, digest in seal["files"].items():
        path = os.path.join(PKG, rel)
        got = ve.sha256(path) if os.path.exists(path) else None
        if got == digest:
            continue
        entry = replaced.get(rel)
        if entry and entry["sha256"] == digest and got == entry["public_copy_sha256"]:
            through_copy.append(rel)
        else:
            changed.append(rel)
    ck.add("hashes: the 15 sealed files match results/freeze.json (a path-replaced copy counts when public-copies.json "
           "records its sha256 for the sealed file)", not changed and len(seal["files"]) == 15,
           f"{len(seal['files'])} sealed files; matched through the path-replaced copy {through_copy}; changed {changed}")

    copies = {c["source"]: c for c in manifest["copies"]}
    bad_copy = [c["copy"] for c in manifest["copies"]
                if not os.path.exists(os.path.join(PKG, c["copy"])) or ve.sha256(os.path.join(PKG, c["copy"])) != c["copy_sha256"]]
    present = [c["source"] for c in manifest["copies"] if os.path.exists(os.path.join(PKG, c["source"]))]
    bad_source = [s for s in present if ve.sha256(os.path.join(PKG, s)) != copies[s]["source_sha256"]]
    ck.add("hashes: every path-free copy matches results/public/public-copies.json, and so does every original that is present",
           not bad_copy and not bad_source,
           f"{len(copies)} copies; {len(present)} originals present; changed copies {bad_copy}; changed originals {bad_source}")

    if record_path:
        with open(record_path) as f:
            listed = json.load(f).get("output_sha256", {})
        bad, linked = [], []
        for rel, digest in listed.items():
            path = os.path.join(PKG, rel)
            if os.path.exists(path):
                if ve.sha256(path) != digest:
                    bad.append(rel)
            elif rel in copies and copies[rel]["source_sha256"] == digest and copies[rel]["copy"] not in bad_copy:
                linked.append(rel)
            else:
                bad.append(rel)
        ck.add(f"hashes: every output listed in {os.path.relpath(record_path, PKG)} matches its sha256 (a withheld receipt "
               "counts through its path-free copy)", not bad and bool(listed),
               f"{len(listed)} listed; {len(linked)} checked through a path-free copy; mismatched or missing {bad}")
        on_disk = sorted(os.path.relpath(os.path.join(dp, n), PKG) for dp, _, ns in os.walk(run_dir) for n in ns if n != ".DS_Store")
        unlisted = [r for r in on_disk if r not in listed]
        ck.add(f"hashes: no file in {os.path.relpath(run_dir, PKG)} is missing from the run record", not unlisted,
               f"{len(on_disk)} files on disk; unlisted {unlisted}")
    return ck


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/extension")
    ap.add_argument("--record", default=None, help="default: results/public/<name>-run.json when it exists")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    ve.load_run = load_run_path_free  # also used by the corruption that borrows a development scene
    run_dir = os.path.join(PKG, a.run)
    name = os.path.basename(os.path.normpath(a.run))
    record_rel = a.record or f"results/public/{name}-run.json"
    record_path = os.path.join(PKG, record_rel) if os.path.exists(os.path.join(PKG, record_rel)) else None
    analysis_path = os.path.join(run_dir, "analysis.json")
    with open(os.path.join(PUBLIC, "public-copies.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        sealed_at = datetime.strptime(json.load(f)["sealed_at"], "%Y-%m-%dT%H:%M:%S%z")

    data = ve.load_run(run_dir)
    reported = {"analysis": None, "record": None}
    if os.path.exists(analysis_path):
        with open(analysis_path) as f:
            reported["analysis"] = json.load(f)
    if record_path:
        with open(record_path) as f:
            reported["record"] = json.load(f)

    disk = disk_checks(run_dir, record_path, manifest)
    sem, rc = ve.semantic_checks(data, reported, sealed_at)
    checks = disk.items + sem.items
    tests = []
    for corruption in ve.CORRUPTIONS:
        if corruption in ve.NEEDS_REPORT and reported["analysis"] is None and reported["record"] is None:
            continue
        bad, special = ve.corrupt(data, analysis_path, corruption)
        rep = copy.deepcopy(reported)
        if special == "scale_R":
            rep["analysis" if rep["analysis"] is not None else "record"]["primary"]["ratio_mean_nrmse_near_over_control"] *= 0.9
        ck, _ = ve.semantic_checks(bad, rep, sealed_at)
        tests.append({"name": corruption, "rejected": bool(ck.failed()), "failed_checks": ck.failed()})

    used = [os.path.join(dp, n) for dp, _, ns in os.walk(run_dir) for n in ns if n != ".DS_Store"]
    used += [os.path.join(PKG, "PROTOCOL.md"), os.path.join(PKG, "results", "freeze.json"), os.path.join(PUBLIC, "public-copies.json")]
    used += [os.path.join(PKG, c["copy"]) for c in manifest["copies"] if os.path.exists(os.path.join(PKG, c["copy"]))]
    out = {
        "validator": os.path.relpath(os.path.abspath(__file__), PKG),
        "runs": "validate/validate_extension.py (checks, recomputation and corruptions) on the path-free copies in results/public/",
        "label": "separately implemented local validation",
        "run": a.run,
        "record": os.path.relpath(record_path, PKG) if record_path else None,
        "inputs": {os.path.relpath(p, PKG): ve.sha256(p) for p in sorted(set(used))},
        "passed": all(c["ok"] for c in checks) and bool(tests) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": None if rc is None else {k: v for k, v in rc.items() if k != "per_scene_nrmse"},
        "validator_sha256": ve.sha256(os.path.abspath(__file__)),
        "validate_extension_sha256": ve.sha256(ve.__file__),
        "note": NOTE,
    }
    with open(os.path.join(PKG, a.out), "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(("PASS" if out["passed"] else "FAIL"), "validation on the path-free copies", a.run, "->", a.out)
    for c in checks:
        print(" ", "ok  " if c["ok"] else "FAIL", c["name"], "|", c["detail"][:160])
    for t in tests:
        print(" ", "rejected" if t["rejected"] else "ACCEPTED", t["name"], "|", ", ".join(t["failed_checks"])[:200])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
