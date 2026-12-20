"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed.

Per-scene maps are scaled by the scene's RMS cell magnitude (||Y||_F / 20), so the root mean square of an
error map equals that method's NRMSE. Values are stored as integers: fills x 100, errors x 1000.
"""
import argparse
import ast
import hashlib
import json
import math
import os
import re
import struct
import zipfile

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = "results/extension"
VALIDATION = "results/extension-validation.json"
GRID = 20
METHODS = [
    ("benchmark_full_noisy", "Noisy full array"),
    ("near_k2", "NEAR"),
    ("near_without_reg", "NEAR without its regularizer"),
    ("knls_k2", "K-informed fit (control)"),
    ("emac", "EMaC"),
]
MAP_METHODS = ["near_k2", "knls_k2", "emac"]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_npz(path):
    """Read the complex128 arrays of an .npz without numpy (format 1.0 to 3.0 .npy members)."""
    arrays = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            raw = z.read(name)
            assert raw[:6] == b"\x93NUMPY", f"{name} is not an .npy member"
            major = raw[6]
            hlen, start = (struct.unpack("<H", raw[8:10])[0], 10) if major == 1 else (struct.unpack("<I", raw[8:12])[0], 12)
            header = ast.literal_eval(raw[start:start + hlen].decode("latin1"))
            assert header["descr"] == "<c16" and not header["fortran_order"] and header["shape"] == (GRID, GRID), f"{name}: {header}"
            body = raw[start + hlen:]
            vals = struct.unpack(f"<{2 * GRID * GRID}d", body[: 16 * GRID * GRID])
            arrays[name[:-4]] = [complex(vals[2 * i], vals[2 * i + 1]) for i in range(GRID * GRID)]
    return arrays


def observed_indices():
    text = open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8").read()
    m = re.search(r"Observed entries: rows and columns \{([0-9, ]+)\}", text)
    assert m, "PROTOCOL.md does not state the observed rows and columns"
    return [int(x) for x in m.group(1).split(",")]


def scene_maps(arrays, observed):
    truth = arrays["clean"]
    rms = math.sqrt(sum(abs(v) ** 2 for v in truth) / len(truth))
    maps = {
        "rms": rms,
        "truth": [round(v.real / rms * 100) for v in truth],
        "samples": [round(arrays["noisy"][r * GRID + c].real / rms * 100) for r in observed for c in observed],
        "fill": {m: [round(v.real / rms * 100) for v in arrays[m]] for m in MAP_METHODS},
        "error": {m: [round(abs(e - t) / rms * 1000) for e, t in zip(arrays[m], truth)] for m in MAP_METHODS},
    }
    return maps



def input_matches(rel, digest, public_manifest=None):
    path = os.path.join(PKG, rel)
    if os.path.isfile(path) and sha256(path) == digest:
        return True
    if public_manifest is None:
        return False
    for entry in public_manifest["path_replaced_in_public_release"]:
        if (entry["file"] == rel and entry["sha256"] == digest
                and os.path.isfile(path) and sha256(path) == entry["public_copy_sha256"]):
            return True
    if os.path.exists(path):
        return False
    for entry in public_manifest["copies"]:
        copy_path = os.path.join(PKG, entry["copy"])
        if (entry["source"] == rel and entry["source_sha256"] == digest
                and os.path.isfile(copy_path) and sha256(copy_path) == entry["copy_sha256"]):
            return True
    return False


def build(public_copy=False):
    public_manifest = None
    if public_copy:
        with open(os.path.join(PKG, "results/public/public-copies.json")) as f:
            public_manifest = json.load(f)
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert input_matches(rel, digest, public_manifest), f"{rel} changed after {name}"
    val = json.load(open(os.path.join(PKG, VALIDATION)))
    assert val["run"] == RUN
    observed = observed_indices()
    scenes = []
    for seed in val["recomputed"]["seeds"]:
        rel = f"{RUN}/scene-{seed}.json"
        rec = json.load(open(os.path.join(PKG, rel)))
        assert rec["seed"] == seed
        recomputed = val["recomputed_per_scene_nrmse"][str(seed)]
        for key, _ in METHODS:
            assert abs(rec["nrmse"][key] - recomputed[key]) <= 1e-9 * abs(recomputed[key]), f"{rel} {key} disagrees with {VALIDATION}"
        arrays = read_npz(os.path.join(PKG, f"{RUN}/scene-{seed}.npz"))
        maps = scene_maps(arrays, observed)
        maps.pop("rms")
        scenes.append({
            "seed": seed,
            "source": rel,
            "arrays": f"{RUN}/scene-{seed}.npz",
            "angles_deg": rec["angles_deg"],
            "nrmse": {key: rec["nrmse"][key] for key, _ in METHODS},
            "emac_status": rec["emac_status"],
            "maps": maps,
        })
    ratios = sorted((s["nrmse"]["near_k2"] / s["nrmse"]["knls_k2"], s["seed"]) for s in scenes)
    median = (ratios[14][0] + ratios[15][0]) / 2
    example = min(ratios, key=lambda r: (abs(r[0] - median), r[1]))[1]
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
        "grid": {"size": GRID, "observed": observed, "source": "PROTOCOL.md, Data"},
        "methods": [{"key": k, "name": n} for k, n in METHODS],
        "map_methods": MAP_METHODS,
        "map_scale": {"fill": 100, "error": 1000, "unit": "RMS cell magnitude of the noiseless response"},
        "example_seed": example,
        "validation": {"file": VALIDATION, "label": val["label"], "passed": val["passed"]},
        "scenes": scenes,
    }
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-copy", action="store_true", help="Check the documented path-free copies when an original was withheld or path-replaced")
    args = parser.parse_args()
    data = build(public_copy=args.public_copy)
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, PKG), "example scene", data["example_seed"], f"{os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
