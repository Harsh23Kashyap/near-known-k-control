"""Compare every field in dist/data.json, and every tagged claim sentence in dist/index.html, back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import html
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import project_data  # noqa: E402

PKG = project_data.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist")


def main():
    data = json.load(open(os.path.join(DIST, "data.json")))
    problems = []
    digest = data.pop("data_sha256", None)
    if hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest() != digest:
        problems.append("data_sha256 does not match the body of dist/data.json")

    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append(f"{len(data['claims'])} claims projected, claims.json has {len(claims)}")

    fresh = project_data.build(public_copy="--public-copy" in sys.argv[1:])
    for key in ("grid", "methods", "map_methods", "map_scale", "example_seed", "validation"):
        if data[key] != fresh[key]:
            problems.append(f"field {key} differs from a fresh projection")
    val = json.load(open(os.path.join(PKG, project_data.VALIDATION)))
    if [s["seed"] for s in data["scenes"]] != val["recomputed"]["seeds"]:
        problems.append("scene list differs from the validated cohort")
    for got, want in zip(data["scenes"], fresh["scenes"]):
        seed = got["seed"]
        rec = json.load(open(os.path.join(PKG, got["source"])))
        for key in ("angles_deg", "emac_status"):
            if got[key] != rec[key]:
                problems.append(f"scene {seed}: {key} differs from {got['source']}")
        for m, v in got["nrmse"].items():
            if v != rec["nrmse"][m]:
                problems.append(f"scene {seed}: nrmse {m} differs from {got['source']}")
            ref = val["recomputed_per_scene_nrmse"][str(seed)][m]
            if abs(v - ref) > 1e-9 * abs(ref):
                problems.append(f"scene {seed}: nrmse {m} differs from the validation's recomputation")
        if got["maps"] != want["maps"]:
            problems.append(f"scene {seed}: maps differ from a fresh read of {want['arrays']}")
        for m, cells in got["maps"]["error"].items():
            rms = math.sqrt(sum((x / data["map_scale"]["error"]) ** 2 for x in cells) / len(cells))
            if abs(rms - got["nrmse"][m]) > 0.005 * got["nrmse"][m] + 0.0005:
                problems.append(f"scene {seed}: RMS of the {m} error map {rms:.5f} is not its NRMSE {got['nrmse'][m]:.5f}")

    page = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    tagged = re.findall(r'<(?:p|li|span)[^>]*data-claim="(C\d+)"[^>]*>(.*?)</(?:p|li|span)>', page, re.S)
    for cid, inner in tagged:
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", inner)).split())
        if cid not in claims:
            problems.append(f"index.html tags unknown claim {cid}")
        elif text != claims[cid]["text"]:
            problems.append(f"index.html sentence for {cid} differs from claims.json")
    for p in problems:
        print("FAIL", p)
    print(f"projection check {'FAIL' if problems else 'PASS'} ({len(data['scenes'])} scenes, {len(tagged)} tagged sentences, {len(problems)} problems)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
