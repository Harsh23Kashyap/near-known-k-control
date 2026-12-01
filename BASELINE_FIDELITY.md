# Baseline fidelity: NEAR simulation, 20 dB, 2 targets, 8 x 8

Reported, Ours and Tolerance were written on 2026-12-01 before the development run started. Verdict was added after it.

## Reported

Table 1 (PMLR PDF page 8), 20 dB column, which equals the 8 x 8 column of Table 2 (2 targets, 20 dB). Mean NRMSE over 50 Monte Carlo trials:

| Method | Reported NRMSE |
|---|---|
| Benchmark (noisy full 20 x 20 array) | 0.0825 |
| NEAR | 0.0495 |
| EMaC | 0.1889 |
| NEAR w/o R | 1.0504 |
| SIREN | 1.0277 |

## Ours

- Scenes: development seeds 1 to 8 (8 scenes) instead of 50 trials; scene generator rebuilt from Appendix C.1.1 and eq. 2 (src/near_sim.py), since the repository has none. One seed fixes angles and amplitudes; the unit noise comes from a separate stream, scaled by sigma_n = 10^(-SNR/20).
- NEAR: reimplemented from train.py at commit 87138ec with its released choices: L1 loss on both terms, inputs in [0, 1], learning rates times 0.1 from adaptation step 20,001, 5,000 warm-up and 25,000 adaptation steps, lambda 0.5, K_max = 2 (the true K, as the paper states). The regularizer is computed with unfold instead of a Python loop; tests/test_near_model.py checks it against the loop. Torch seed = scene seed. The paper's text settings (squared L2, (-1, 1], no decay) are not run in this stage.
- NEAR w/o R: the warm-up output of the same fit, as in train.py (pred_INR).
- EMaC: CVXPY 1.9.4 with SCS 3.3.2 (eps 1e-3, at most 3,000 iterations) instead of CVX; delta = sigma_n * sqrt(64), which the paper does not state.
- SIREN: not run (no implementation in the repository; unrun).
- Software: torch 2.15.0, numpy 2.4.6, scipy 1.17.1 on CPython 3.11.15, one thread per fit, instead of the README's torch 2.2.0, numpy 1.24.3, scipy 1.16.0, which cannot be installed together.

## Tolerance

Stated before running. With 8 scenes, the per-scene NRMSE varies with the random amplitudes (the benchmark's spread alone puts the standard error near a quarter of the mean), so the bands are wide:

1. NEAR mean within a factor of 2 of 0.0495, that is in [0.0248, 0.0990].
2. Benchmark mean in [0.6, 1.5] times 0.0825, that is in [0.0495, 0.1238]. This checks the generator.
3. EMaC mean within a factor of 2 of 0.1889, that is in [0.0945, 0.3778].
4. NEAR w/o R mean above 0.9.
5. Ordering of means: NEAR below benchmark below EMaC, as in the paper.

All 5 hold: within tolerance. Items 1 or 5 fail: investigate before the seal and either change the design or record the discrepancy as the finding. Items 2 to 4 failing alone: record and continue, since they concern the generator, the solver substitute or a failure mode rather than NEAR.

## Verdict

Within tolerance on all 5 items. Run results/baseline/dev-run1 (seeds 1 to 8, 2026-12-01 08:25 to 08:29 IST, exit 0, through `prt heavy`). The hash of this file before the run is in results/baseline/BASELINE_FIDELITY.pre-run.sha256.

| Method | Reported | Ours, mean of 8 scenes | Band | In band |
|---|---|---|---|---|
| Benchmark (noisy full array) | 0.0825 | 0.0885 | [0.0495, 0.1238] | yes |
| NEAR | 0.0495 | 0.0443 | [0.0248, 0.0990] | yes |
| EMaC | 0.1889 | 0.3539 | [0.0945, 0.3778] | yes, at 1.87 times the reported value |
| NEAR w/o R | 1.0504 | 1.0068 | above 0.9 | yes |
| SIREN | 1.0277 | unrun | none | not checked |

Ordering of means: NEAR 0.0443 below benchmark 0.0885 below EMaC 0.3539, as in the paper. Per scene, NEAR ranged 0.0207 to 0.0837 and was below the benchmark in 8 of 8 scenes.

Discrepancy kept on record: EMaC is 1.87 times the paper's value (per scene 0.2014 to 0.5882; SCS reported "optimal" in 8 of 8). Untested explanations: the noise bound delta, CVX's solver and precision, and pencil sizes, none of which the paper states. EMaC is a secondary measure in PROTOCOL.md and does not enter the primary endpoint, so the study continues with it labelled as a substitute.

Cost on the record: NEAR took 99.95 to 106.86 s per fit (one thread, 4 fits in parallel, load average 20 to 32); EMaC 16.8 to 20.7 s; the K-informed control about 0.03 s. Logs and receipts: results/baseline/dev-run1.driver.log, results/baseline/dev-run1/progress.jsonl, 8 gzip receipts in results/baseline/dev-run1/receipts/, per-scene JSON and NPZ files, summary.json.

The same run also fitted the K-informed control (mean 0.0214 over the 8 scenes). That number is development information for the design and is logged in results/exposure-ledger.md and results/dev/discriminating-power.json.
