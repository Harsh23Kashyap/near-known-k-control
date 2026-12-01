# Protocol: does NEAR's simulated advantage come from the network or from knowing K?

## Status at registration

UNRUN; locally frozen. results/freeze.json hashes this file, every runner and analysis script, the source files they import, the tests and both lockfiles. This is a local freeze written before the evaluation cohort was generated, not a public pre-registration. Registered 2026-12-01.

## Question

In the NEAR paper's own simulation (2 targets, 20 dB, 8 x 8 sampling of a 20 x 20 virtual array), is NEAR more accurate than a classical estimator that is given the same 64 samples and the same number of targets K?

## Hypothesis

NEAR's regularizer encodes the rank-K structure of a sum of K exponentials, and in the paper only NEAR is told K. If that prior, and not the neural representation, is what lets NEAR beat EMaC and the noisy full array, then a K-informed parametric fit reaches a mean NRMSE no worse than 1.10 times NEAR's (tie or control better). If the neural representation adds accuracy beyond the prior, NEAR's mean NRMSE is below 1/1.10 of the control's.

Contribution: a missing equally informed control for the paper's simulation table, run on scenes nobody looked at before this freeze. What it is not: a new estimator (the control combines RELAX, Li and Stoica 1996, with Levenberg-Marquardt), a test of the real-radar results (data not released), or a claim about any setting other than the one below.

## Data

- Simulated scenes only, from src/near_sim.py: Y[r, c] = sum_k x_k exp(j pi (c sin(phi_k) cos(theta_k) + r sin(phi_k) sin(theta_k))) on a 20 x 20 grid; x_k ~ CN(0, 1); azimuth theta_k and elevation phi_k uniform in [-60, 60] degrees; noise CN(0, sigma_n^2) with sigma_n = 10^(-SNR/20) on every grid entry.
- Seed rule: angles and amplitudes from SeedSequence([seed, K, 0]), unit noise from SeedSequence([seed, K, 1]), both PCG64.
- Observed entries: rows and columns {0, 1, 2, 3, 4, 9, 14, 19} (64 entries). The noiseless Y is used only by the metric.
- No external data. File identities are the sha256 values in results/freeze.json.

## Evaluation cohort

- Rule fixed now: seeds 10000 to 10029 (30 scenes), K = 2, SNR 20 dB, 8 x 8 pattern. The K_max = 4 secondary arm uses seeds 10000 to 10014 (15 scenes). Every scene the rule names is included; there are no exclusions.
- Development slice used before the seal: seeds 1 to 8 (baseline and design check) and scratch seeds 0, 3, 5, 7 and 900 to 905 (timing, tests, smoke tests). The exposure ledger is results/exposure-ledger.md. No cohort seed was generated before the seal.
- Decisions made after seeing development numbers: the cohort size of 30 (precision check below) and the 15-scene K_max = 4 subset (cost). The hypothesis, margin and endpoint were written in IDEAS.md before the development run.
- Leakage boundaries: NEAR and the control see the 64 observed entries and K; EMaC sees the 64 entries and sigma_n; the benchmark sees all 400 noisy entries. No method sees the noiseless response.

## Methods

1. NEAR (src/near_model.py fit_near), the released code configuration from commit 87138ec: two INR networks (40 to 256 to 256 to 256 to 1, ReLU), NeRF encoding with 10 frequencies on inputs in [0, 1], L1 loss on data and regularizer terms, 5,000 warm-up steps (Adam, lr 1e-4, betas 0.9 and 0.999, weight decay 1e-4), then 25,000 adaptation steps (lambda 0.5, lr 1e-3 for the networks and 3e-3 for m1 and m2, times 0.1 from step 20,001), K_max = 2, torch seed = scene seed, one CPU thread.
2. K-informed control (src/knls.py fit_knls), K = 2: greedy peaks of the zero-filled 512 x 512 periodogram, least-squares refinement of the frequency pairs with amplitudes solved linearly (scipy least_squares, method "lm", xtol and ftol 1e-12), up to 5 RELAX cycles, then resynthesis on the 20 x 20 grid.
3. Secondary methods: the noisy full array (benchmark); NEAR without the regularizer (the warm-up output of method 1); EMaC (src/emac.py, CVXPY 1.9.4 and SCS 3.3.2, eps 1e-3, at most 3,000 iterations, delta = sigma_n * sqrt(64)); NEAR with K_max = 4 and the control with K = 4 on the 15-scene subset.
4. Runner: scripts/run_extension.py runs src/fit_scene.py once per scene with 6 parallel workers, one gzip receipt per scene. scripts/analyze.py computes the endpoint.

## Control

The K-informed parametric fit is the strongest equally informed control available: it gets exactly NEAR's inputs (the 64 noisy samples, the sampling pattern and K) and no noise level. Under the simulation's white Gaussian noise its least-squares criterion is the maximum-likelihood criterion. It uses the full model of K 2D exponentials, which is tighter than NEAR's row-wise and column-wise rank-K prior; both use the same information.

## Primary endpoint

R = mean NRMSE of NEAR / mean NRMSE of the control over the 30 cohort scenes, with NRMSE = ||Y_hat - Y||_F / ||Y||_F per scene (paper Appendix C.1.2). Numerical target from the hypothesis: R at or above 1/1.10 = 0.909, with its 95% interval entirely at or above 0.909. On the development slice R was 2.07 (exploratory; 8 scenes).

## Analysis plan

- Independent unit: the scene. Scenes are independent draws, so there is no clustering. Every method runs on the same scenes, so the analysis is paired.
- Interval: paired percentile bootstrap of the ratio of means, 10,000 resamples of scenes, generator PCG64 seeded 20261201.
- Equivalence margin: 10% on the ratio, the interval [1/1.10, 1.10]. The paper's own two values for the same setting (Tables 1 and 3: 0.0495 and 0.0461 for NEAR) differ by 7%.
- Decision: interval entirely below 1/1.10, NEAR better; entirely above 1.10, control better; entirely inside [1/1.10, 1.10], tie; otherwise inconclusive.
- Discordant-pair floor: a scene is discordant when one method's NRMSE is lower than the other's by more than 1%. Fewer than 10 discordant scenes of 30 makes the result inconclusive whatever the interval says.
- Minimum detectable effect and sample size: on the development slice the per-scene log ratio had standard deviation 0.252, so with 30 scenes the minimum detectable effect at two-sided alpha 0.05 and power 0.80 is 2.8 * 0.252 / sqrt(30) = 0.129 on the log scale (a ratio of 1.14). Resampling the 8 development scenes to 30 gave a predicted 95% half-width of 0.081 on the log scale, inside the margin's 0.095, so a tie can be told apart from both wins at this size (results/dev/discriminating-power.json).
- Secondary test, descriptive only: Wilcoxon signed-rank on the per-scene differences.
- Below the precision floor (discordant scenes under 10, or an interval that crosses a margin edge) the result is inconclusive, never favourable to either method.

## Secondary measures

All descriptive, reported with their scene counts and without significance claims: mean NRMSE of the benchmark, NEAR without the regularizer and EMaC on 30 scenes; on the 15-scene subset, the ratios NEAR K_max 4 / NEAR K_max 2, control K 4 / control K 2 and NEAR K_max 4 / control K 4 with bootstrap intervals; mean NEAR wall time per fit. If any secondary is later used as a test, Holm adjustment across all of them applies.

## Costs

Measured on the development run: about 100 to 107 s per NEAR fit on one thread, 17 to 21 s per EMaC solve, 0.03 s per control fit. The cohort needs 45 NEAR fits, 30 EMaC solves and 45 control fits, about 5,300 CPU-seconds, about 15 to 20 minutes of wall time with 6 workers when the cores are free. Command:

```
cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py
./environment/.venv/bin/python ./scripts/analyze.py ./results/extension
```

## Rerun tolerance

- Control: numpy and scipy on the same machine and wheels; per-scene NRMSE must match to 1e-9 absolute.
- NEAR: CPU, one thread, fixed seeds; tests show identical arrays for repeated short fits. Expected exact on the same machine. Declared tolerance: per-scene NRMSE within 1% relative, and R within 0.02.
- EMaC: per-scene NRMSE within 1e-3 absolute.
- In every case the primary decision must not change.

## Failure handling

- The runner refuses to start if any sealed file changed or results/extension exists; outputs are opened in exclusive mode.
- A scene with a non-zero return code keeps its receipt and log. It may be rerun once, into a new run directory recorded in AMENDMENT-1.md; the first attempt is never deleted.
- Control NRMSE above 1.0 or non-finite on more than 10% of scenes: the comparison is reported as a failure of the control, not as a NEAR win.
- NEAR cohort mean outside the baseline band [0.0248, 0.0990]: the primary result is still reported, flagged as measured against an out-of-tolerance baseline.
- Stopping rules: none. All 30 scenes run; no interim looks at cohort results.

## Validation scope

A separate validator, started fresh and blind to the claimed direction, recomputes from the saved scene NPZ files and this protocol: the noiseless responses from the seeds using the formula in Data (not importing src/), every NRMSE, R and its interval, and the decision. It must reject planted corruptions: swapped method labels, scenes reordered between methods, an altered NRMSE, and a dropped scene.

## Unrun

- The evaluation run and its analysis (commands under Costs).
- NEAR in the paper-text configuration (squared L2 loss, inputs in (-1, 1], no learning-rate step).
- SIREN and NeRF2; every other cell of Tables 1 to 3 (10 and 30 dB, 6 x 6 and 10 x 10 sampling, 1 and 3 targets); Figures 2 and 3 (resolution probability, DOA error); K_max below the true K.
- Real-radar Tables 4 to 6 and Figures 6 to 13: data not released.
- Publication boundary: nothing leaves this laptop; results stay in this package until Harsh approves it.
