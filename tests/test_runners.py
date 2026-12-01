import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import analyze  # noqa: E402
import run_extension  # noqa: E402
from runlib import integrity  # noqa: E402


def _fake_pkg(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("protocol\n")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    return tmp_path


def test_runner_refuses_without_seal(tmp_path):
    (tmp_path / "results").mkdir()
    assert run_extension.main(["extension"], pkg=str(tmp_path)) == 2


def test_runner_refuses_on_changed_sealed_file(tmp_path):
    pkg = _fake_pkg(tmp_path)
    (pkg / "PROTOCOL.md").write_text("edited after the seal\n")
    assert run_extension.preflight(str(pkg), str(pkg / "results" / "extension")) == ["changed: PROTOCOL.md"]
    assert run_extension.main(["extension"], pkg=str(pkg)) == 2


def test_runner_refuses_to_overwrite_results(tmp_path):
    pkg = _fake_pkg(tmp_path)
    (pkg / "results" / "extension").mkdir()
    problems = run_extension.preflight(str(pkg), str(pkg / "results" / "extension"))
    assert len(problems) == 1 and "already exists" in problems[0]


def test_seal_cannot_be_replaced(tmp_path):
    pkg = _fake_pkg(tmp_path)
    with pytest.raises(FileExistsError):
        integrity.seal(str(pkg), ["PROTOCOL.md"])


def test_cohort_is_disjoint_from_dev_and_test_seeds():
    seeds = [j["seed"] for j in run_extension.cohort_jobs()]
    assert min(seeds) >= 10000 and len(set(seeds)) == run_extension.COHORT_SIZE
    assert sum(j["kmax_list"] == "2,4" for j in run_extension.cohort_jobs()) == run_extension.KMAX4_SCENES


def test_decision_rule():
    m = analyze.MARGIN
    assert analyze.decide(0.5, 0.8, 20) == "NEAR better"
    assert analyze.decide(1.2, 2.0, 20) == "control better"
    assert analyze.decide(1 / m + 0.01, m - 0.01, 20) == "tie"
    assert analyze.decide(0.8, 1.3, 20) == "inconclusive"
    assert analyze.decide(1.2, 2.0, 5).startswith("inconclusive")


def test_ratio_ci_on_known_data():
    a = np.full(20, 2.0)
    b = np.full(20, 1.0)
    r, lo, hi = analyze.ratio_ci(a, b)
    assert r == lo == hi == 2.0


def test_analyze_rows():
    rows = [{"seed": s, "nrmse": {"near_k2": 0.05, "knls_k2": 0.025, "benchmark_full_noisy": 0.08},
             "seconds": {"near_k2": 100.0}} for s in range(12)]
    out = analyze.analyze(rows)
    assert out["primary"]["verdict"] == "control better"
    assert out["primary"]["control_wins"] == 12
    json.dumps(out)
