# Feasibility: NEAR simulation and its K-informed control

Checked 2026-12-01 on the build laptop: macOS 26.7.3 (build 25G342), Apple M4 Pro, 14 cores, 48 GB RAM, about 12 GB free disk. Other packages were running; the load average was 20 to 32 during every timing below.

## Tools and versions

| Tool | Version | Source |
|---|---|---|
| CPython | 3.11.15 | Homebrew /opt/homebrew/opt/python@3.11 |
| uv | 0.11.31 | Homebrew |
| torch | 2.15.0 (BLAS: Accelerate) | PyPI wheel cp311 macosx_14_0_arm64, from the shared cache |
| numpy | 2.4.6 | PyPI wheel |
| scipy | 1.17.1 | PyPI wheel |
| cvxpy | 1.9.4, solvers CLARABEL, SCS, SCIPY, HIGHS, OSQP | PyPI wheel |
| scs | 3.3.2 | PyPI wheel |
| pytest | 9.2.0 | PyPI wheel |

## Install commands actually used

```
cd environment
export UV_CACHE_DIR=<workspace>/cache/uv
uv lock --python /opt/homebrew/bin/python3.11 --no-build
uv sync --frozen --no-build --python /opt/homebrew/bin/python3.11
```

Lockfiles: environment/uv.lock (49 packages, sha256 417c457b0515f8e5ef9cd8a29f33398a418bf68b832167f21cecd3de031e7713) and environment/pyproject.toml (sha256 5297641c30ed32443a55f2230e2b104861853ed345c783df5f820e45338f8932). The virtual environment takes 770 MB. Wheels only; no install scripts ran.

The README pins were checked first: `uv pip compile` on numpy==1.24.3, scipy==1.16.0, torch==2.2.0 fails for CPython 3.11 and 3.12 because scipy 1.16.0 requires numpy >= 1.25.2.

## Pinned inputs

| Input | Revision | sha256 |
|---|---|---|
| NEAR paper, PMLR PDF (private/paper/NEAR_bu25c.pdf) | PMLR 267:5749-5774 | 0eb6084a3c0272c4366cb60b4943b7707342254f4372ec3c9d0965b705a64d13 |
| NEAR code, model.py | commit 87138ec7624754c1f716b21a551b28fd898330ca | 2dee53b17f88c7924c5c34187b54cb51f4523994567b3e881d6894032f8b65de |
| NEAR code, train.py | same commit | 7a3d969de5b7b63332ca7daf094711b9abd3016e9011abbde7c991d7a34a038e |
| NEAR code, utils.py | same commit | 2e5e812fbf16ee875fb5b0dd8369d1ac44200bf65fa7730c0b61c9116c3941e1 |
| NEAR LICENSE (MIT), copied to src/LICENSE-NEAR | same commit | 77a61368fc8e2fa29e4d60086ddf931f3d35011f979d23db767131298ee13dbe |

No dataset is downloaded: every scene is generated from its seed by src/near_sim.py.

## Code written for this package

- src/near_sim.py: scene generator from Appendix C.1.1 and eq. 2, NRMSE, sampling patterns.
- src/near_model.py: NEAR adapted from model.py and train.py (MIT notice kept); the released loop regularizer is kept as a reference.
- src/knls.py: the K-informed parametric control.
- src/emac.py: EMaC with CVXPY and SCS; its enhancement matrix equals block_hankel from the released utils.py on a random 20 x 20 input (checked once against the clone, and in tests against the two-level Hankel definition).
- src/fit_scene.py, scripts/runlib.py, scripts/run_dev.py, scripts/run_extension.py, scripts/analyze.py.

## Preflight results

- pytest: 16 of 16 tests pass in 15.5 s (tests/test_core.py, tests/test_runners.py).
- Regularizer: the unfold version equals the released loop to float32 rounding (L1 value 2228.4380 against 2228.4382; largest gradient difference 6.2e-05).
- NEAR step time: 3.2 ms per Adam step on one thread (1,000 warm-up steps 3.27 ms, 1,000 adaptation steps 3.17 ms), so about 100 s per 30,000-step fit. Shorter 600-step runs, which include start-up cost, took 8.6, 6.8 and 10.8 ms per step on 1, 2 and 4 threads, so more threads did not help; each fit runs on one thread and fits run in parallel.
- K-informed control: 21 to 22 ms per scene (6 scratch scenes).
- EMaC: 15.8 s per scene at SCS eps 1e-3 and 48.2 s at eps 1e-4, with NRMSE 0.2960 and 0.2965 on the same scene; eps 1e-3 is used.
- Isolation: runs use a clean environment (PATH=/usr/bin:/bin, HOME=/tmp, OMP_NUM_THREADS=1, no credentials) and write only under results/.

## What does not fit

- The paper's full simulation grid (50 trials for each of 8 NEAR cells, about 11 CPU hours) does not fit the package budget; the study uses 8 development scenes and a 30-scene evaluation cohort at one setting.
- SIREN and NeRF2 baselines: not implemented (unrun).
- Real-radar experiments: data not released (unrun).
