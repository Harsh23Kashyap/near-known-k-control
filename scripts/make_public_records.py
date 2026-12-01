"""Write path-free copies of the run records that the public release leaves out.

python3 scripts/make_public_records.py   (refuses to overwrite results/public/)

`prt public-release` withholds every file under results/ that contains a local path: the run record
results/extension-run.json, results/rerun.json and the gzip receipts of results/extension, results/rerun-1
and results/baseline/dev-run1. This script writes copies of them into results/public/ with the paths replaced
by the rule `prt public-release` applies to PROTOCOL.md: the package folder becomes ".", the folder that holds
projects/ becomes "<workspace>" and any other /Users/<name> becomes "~". No other byte changes; a receipt is
written as the plain JSON it holds. results/public/public-copies.json lists the sha256 of every original and
every copy, and the sha256 that PROTOCOL.md and FEASIBILITY.md get under the same rule, so the public release can
check its path-replaced PROTOCOL.md against the sealed sha256. Nothing outside results/public/ is written.
"""
import gzip
import hashlib
import json
import os
import re
import sys

PKG = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORKSPACE = os.path.dirname(os.path.dirname(PKG))
OUT = os.path.join(PKG, "results", "public")
RECORDS = ["results/extension-run.json", "results/rerun.json"]
RECEIPT_RUNS = ["results/extension", "results/rerun-1", "results/baseline/dev-run1"]
PATH_REPLACED_IN_RELEASE = ["PROTOCOL.md", "FEASIBILITY.md"]
# Worded without the literal home-folder prefix: prt public-release withholds any results/ file that contains it.
RULE = ('package folder -> ".", the folder holding projects/ -> "<workspace>", any other home-folder path -> "~" '
        "(the rule prt public-release applies to PROTOCOL.md)")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def path_free(text):
    text = text.replace(PKG + "/", "./").replace(PKG, ".")
    text = text.replace(WORKSPACE + "/", "<workspace>/").replace(WORKSPACE, "<workspace>")
    return re.sub(r"/Users/[A-Za-z0-9._-]+", "~", text)


def write_copy(src_rel, raw, dst_rel):
    text = raw.decode("utf-8")
    out = path_free(text)
    json.loads(out)
    if re.search(r"/Users/|/home/", out):
        raise SystemExit(f"{dst_rel}: a local path is left after replacement")
    dst = os.path.join(PKG, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "x", encoding="utf-8") as f:
        f.write(out)
    with open(os.path.join(PKG, src_rel), "rb") as f:
        src_sha = sha256_bytes(f.read())
    return {"copy": dst_rel, "source": src_rel, "source_sha256": src_sha,
            "copy_sha256": sha256_bytes(out.encode("utf-8")), "changed": out != text}


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"{os.path.relpath(OUT, PKG)} exists; refusing to overwrite")
    copies = []
    for rel in RECORDS:
        with open(os.path.join(PKG, rel), "rb") as f:
            copies.append(write_copy(rel, f.read(), "results/public/" + os.path.basename(rel)))
    for run in RECEIPT_RUNS:
        rdir = os.path.join(PKG, run, "receipts")
        for name in sorted(os.listdir(rdir)):
            if not name.endswith(".json.gz"):
                continue
            src_rel = f"{run}/receipts/{name}"
            with gzip.open(os.path.join(PKG, src_rel)) as f:
                raw = f.read()
            dst_rel = f"results/public/receipts/{run[len('results/'):].replace('/', '-')}/{name[:-3]}"
            copies.append(write_copy(src_rel, raw, dst_rel))
    released = []
    for rel in PATH_REPLACED_IN_RELEASE:
        with open(os.path.join(PKG, rel), encoding="utf-8", errors="replace") as f:
            text = f.read()
        with open(os.path.join(PKG, rel), "rb") as f:
            original = sha256_bytes(f.read())
        released.append({"file": rel, "sha256": original, "public_copy_sha256": sha256_bytes(path_free(text).encode("utf-8"))})
    manifest = {
        "written_by": "scripts/make_public_records.py",
        "rule": RULE,
        "copies": copies,
        "path_replaced_in_public_release": released,
    }
    with open(os.path.join(OUT, "public-copies.json"), "x") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")
    print(f"{len(copies)} path-free copies in results/public/ ({sum(c['changed'] for c in copies)} had a local path)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
