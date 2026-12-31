# NEAR with a known-K least-squares control

[Study website](https://harsh23kashyap.github.io/near-known-k-control/)

An independent study of NEAR: Neural Electromagnetic Array Response (Yinyan Bu, Jiajie Yu, Kai Zheng, Xinyu Zhang and Piya Pal, ICML 2025); not affiliated with or endorsed by its authors. Built by Harsh Kashyap.

NEAR fills in a radar's virtual-array response from a few measured positions. A small network maps each position to a complex response, and a regularizer adds the structure that K far-field targets impose. In the paper's simulation tables NEAR is the only method told the number of targets K; its model-based baseline, EMaC, is not.

## Question

In the paper's own simulation (2 targets, 20 dB SNR per target, 64 of the 400 entries of a 20 x 20 virtual array observed), is NEAR more accurate than a classical estimator that gets the same 64 samples and the same K?

## Finding

On 30 of 30 simulated scenes generated after the protocol was sealed (seeds 10000 to 10029), NEAR's mean NRMSE was 1.364 times that of the K-informed control, with a 95% paired bootstrap interval of 1.194 to 1.976. The interval lies above the 1.10 equivalence margin, so the protocol's decision is "control better". Mean NRMSE was 0.0613 for the control and 0.0836 for NEAR, and the control was lower by more than 1% on 30 of 30 scenes.

The control fits K two-dimensional complex exponentials by least squares (periodogram peaks, up to 5 RELAX cycles, Levenberg-Marquardt refinement), with no noise level given. One control fit took 0.03 s and one NEAR fit 126.8 s on one CPU thread (means of 30 fits). This is the outcome the protocol predicted if knowing K is enough to match NEAR; it does not show which part of NEAR produces its lead over EMaC.

Limits sit with the finding. The simulated scenes follow the control's model exactly, so its least-squares fit is the maximum-likelihood fit, and nothing here speaks to real radar (that data is not released). Only one cell of the paper's tables was run. NEAR ran in its released code configuration (commit 87138ec: L1 loss, inputs in [0, 1], learning rates multiplied by 0.1 from step 20,001, K_max = 2), not the configuration in the paper's text. One scene, seed 10013, holds 52.5% of NEAR's NRMSE sum and 65.2% of the control's. FINDINGS.md has every number with its claim id, and CLAIMS.md lists all 31 claims.

## What was reproduced, extended and built

- Reproduced: the paper's simulated setting on 8 development scenes (seeds 1 to 8). NEAR 0.0443 against the paper's 0.0495, the noisy full array 0.0885 against 0.0825, EMaC 0.3539 against 0.1889, and NEAR without the regularizer 1.0068 against 1.0504. The ordering matches and the run was within the tolerance written before it (BASELINE_FIDELITY.md). The released repository has no scene generator, so `src/near_sim.py` was written from the paper's Appendix C.1.1.
- Extended and measured: the K-informed control on 30 sealed scenes (PROTOCOL.md, sealed in results/freeze.json). Secondary measures and the over-specified-K arm are in FINDINGS.md.
- Differences in setup: on the 30 scenes NEAR's mean (0.0836) is slightly above the noisy full array's (0.0814), while the paper's Table 1 has NEAR below it (0.0495 against 0.0825). Scene 10013 accounts for this; FINDINGS.md, What failed, gives the post hoc figures.
- Application: `website/` is a static page with the paper's method and results beside this study's comparison, and a scene bench that opens any of the 30 scenes, compares two methods cell by cell, replays the scoring in 4 steps and downloads a scene record that `website/tools/check_export.py` can verify.

## Evidence labels

The primary result is "actual local execution". Its numbers were recomputed by "separately implemented local validation" (validate/validate_extension.py: 23 of 23 checks, 8 of 8 planted corruptions rejected; it was written after its author saw the run's numbers, so it is not blind) and matched by a "clean rerun" in a rebuilt environment on the same laptop (456 fields, 0 differences). The protocol and code are "locally frozen", and the site is "locally QA checked". Anything not run is "unrun"; FINDINGS.md, Unrun, lists it.

## Install and run

Requires CPython 3.11 and uv; CPU only. From the package root:

```
cd environment && uv sync --frozen --no-build --python python3.11 && cd ..
OMP_NUM_THREADS=1 environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
environment/.venv/bin/python -B validate/validate_extension.py --run results/extension --record results/extension-run.json --out results/my-validation.json
```

The tests print `17 passed`. In the full package the validator prints `PASS validation results/extension` and took 2 s; it also checks the sealed files against results/freeze.json. Its saved output is results/extension-validation.json.

This public copy leaves out results/extension-run.json and the per-scene receipts, because they contain local file paths, so validate_extension.py exits with an error here. Its PROTOCOL.md also has those paths replaced, so its sha256 differs from the sealed one in results/freeze.json. validate/validate_public_copy.py runs the same checks on path-free copies of those files in results/public/. scripts/make_public_records.py wrote the copies, and results/public/public-copies.json gives the sha256 of each original and each copy.

```
environment/.venv/bin/python -B validate/validate_public_copy.py --out results/my-public-check.json
```

In a fresh copy of this public release it printed `PASS`, with 24 of 24 checks passed and 8 of 8 planted corruptions rejected. PROTOCOL.md passed the seal check because its sha256 equals the path-replaced sha256 that public-copies.json records for the sealed file. For the 30 withheld receipts, the output-hash check compared the run record's sha256 values with the source sha256 values in public-copies.json, and all 30 matched.

The full run is 30 scenes with NEAR fits of about 2 minutes each (19.5 minutes of wall time with 6 workers on an Apple M4 Pro). It refuses to write into an existing directory, so give it a new name:

```
environment/.venv/bin/python scripts/run_extension.py rerun-2
environment/.venv/bin/python scripts/analyze.py results/rerun-2
environment/.venv/bin/python -B validate/validate_extension.py --run results/rerun-2 --out results/rerun-2-validation.json
environment/.venv/bin/python -B validate/compare_rerun.py --original results/extension --rerun results/rerun-2 --out results/rerun-2-compare.json --environment "<machine and versions>" --commands "<the commands above>"
```

`scripts/runlib.py` imports the `prt` integrity helpers from a `toolkit/` folder two levels above this one; the run needs that folder.

## Website

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

The website commands use `--public-copy`: each withheld or path-replaced validation input must match the original and copy hashes recorded in `results/public/public-copies.json`. Other inputs must match their original hash directly. This checks the public release without changing the sealed protocol, validation records or saved results. The projection check compares all 30 scenes and each tagged claim against the saved sources.

Without `--public-copy`, the original strict-input commands remain available for the full private package. They stop at the path-replaced `PROTOCOL.md` in this public copy; the earlier website command list did not account for that distinction.

Preview serves on 127.0.0.1. Set `SITE_BASE` to the path the host serves the site under before building (default `./`).

## Licences and credits

Our code is MIT (LICENSE). `src/near_model.py` is adapted from the NEAR repository (MIT, notice in src/LICENSE-NEAR). Fonts are under the SIL Open Font License 1.1, and the site's design review credits unslop (CC BY 4.0). THIRD_PARTY_NOTICES.md and DATA_AND_LICENSES.md give the details.
