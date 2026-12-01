"""Check a scene record downloaded from the scene bench.

Usage: python3 website/tools/check_export.py <export.json>   (run from the package root or anywhere)

Accepts the file only if its provenance matches the built data (package version, data sha256, claim ids)
and every per-scene value equals the saved run output and the separately implemented validation.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))


def load_data():
    for rel in ("website/dist/data.json", "website/public/data.json"):
        path = os.path.join(PKG, rel)
        if os.path.exists(path):
            return json.load(open(path)), rel
    raise SystemExit("FAIL no built data.json in website/dist or website/public")


def check(export):
    problems = []
    data, data_rel = load_data()
    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "kind", "scene", "source", "methods", "nrmse", "ratio"):
        if key not in export:
            problems.append(f"missing field {key}")
    if problems:
        return problems, data_rel
    if export["schema"] != 1 or export["kind"] != "scene-comparison":
        problems.append("unexpected schema or kind")
    if export["package_version"] != data["package_version"]:
        problems.append(f"package_version {export['package_version']} is not {data['package_version']}")
    if export["data_sha256"] != data["data_sha256"]:
        problems.append(f"data_sha256 does not match {data_rel}")
    claim_ids = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    unknown = [c for c in export["claim_ids"] if c not in claim_ids]
    if unknown or not export["claim_ids"]:
        problems.append(f"claim ids not in claims.json: {unknown or 'none given'}")
    seed = export["scene"]
    scene = next((s for s in data["scenes"] if s["seed"] == seed), None)
    if scene is None:
        return problems + [f"scene {seed} is not in the cohort"], data_rel
    if export["source"] != scene["source"]:
        problems.append(f"source {export['source']} is not {scene['source']}")
    rec = json.load(open(os.path.join(PKG, scene["source"])))
    val = json.load(open(os.path.join(PKG, data["validation"]["file"])))
    recomputed = val["recomputed_per_scene_nrmse"][str(seed)]
    a, b = export["methods"]
    for m in (a, b):
        if m not in rec["nrmse"]:
            problems.append(f"method {m} not in {scene['source']}")
            continue
        if export["nrmse"].get(m) != rec["nrmse"][m]:
            problems.append(f"nrmse {m} is not the saved value in {scene['source']}")
        if abs(export["nrmse"].get(m, float("nan")) - recomputed[m]) > 1e-9 * abs(recomputed[m]):
            problems.append(f"nrmse {m} disagrees with {data['validation']['file']}")
    if not problems:
        ratio = rec["nrmse"][a] / rec["nrmse"][b]
        if abs(export["ratio"] - ratio) > 1e-12 * ratio:
            problems.append(f"ratio {export['ratio']} is not {a} / {b} = {ratio}")
    return problems, data_rel


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    export = json.load(open(sys.argv[1]))
    problems, data_rel = check(export)
    for p in problems:
        print("FAIL", p)
    if not problems:
        a, b = export["methods"]
        print(f"scene {export['scene']}: {a} {export['nrmse'][a]:.4f}, {b} {export['nrmse'][b]:.4f}, ratio {export['ratio']:.3f}; matches {export['source']} and {data_rel}")
    print("export check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
