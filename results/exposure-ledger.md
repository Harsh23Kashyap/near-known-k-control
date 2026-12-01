# Exposure ledger

Everything any agent generated or saw before the seal. Scene seeds are passed to src/near_sim.py scene(seed, targets, snr_db). The evaluation cohort (seeds 10000 to 10029, 2 targets, 20 dB, 8 x 8) was not generated, fitted or inspected by anyone before the seal.

| When (2026-12-01, IST) | Seeds | Setting | What was run | What was seen |
|---|---|---|---|---|
| about 08:13 | 0 | 2 targets, 20 dB | NEAR timing runs of 600 to 1,000 steps (src/near_model.py) | Wall time per step only; no metric computed |
| about 08:19 | 0, 1, 2 | 2 targets, 20 dB | Smoke test of the control and EMaC, killed before it printed | Nothing printed |
| about 08:20 | 900 to 905 | 2 targets, 20 dB | Benchmark and K-informed control NRMSE | Benchmark 0.0695 to 0.1288; control 0.0233 to 0.0404 (6 scenes) |
| about 08:21 | 900 | 2 targets, 20 dB | EMaC with SCS at eps 1e-3 and 1e-4 | NRMSE 0.2960 and 0.2965; 15.8 s and 48.2 s |
| 08:25 onward | 1 to 8 | 2 targets, 20 dB | Development baseline run results/baseline/dev-run1 (NEAR, NEAR w/o R, control, EMaC, benchmark) | All per-scene NRMSEs in results/baseline/dev-run1/summary.json |
| 08:30 | 1 to 8 | 2 targets, 20 dB | scripts/dev_power.py on dev-run1 | R = 2.07, 95% interval [1.75, 2.41], 8 of 8 scenes favour the control; results/dev/discriminating-power.json |
| about 08:33 | 1 to 8 | 2 targets, 20 dB | scripts/analyze.py functions on dev-run1 in memory (dry run, nothing written) | Same R; verdict "inconclusive" because 8 discordant scenes are under the floor of 10; Wilcoxon p 0.0078 |
| during tests | 3, 5, 7 | 2 targets, 10 and 20 dB | pytest (tests/test_core.py): reproducibility, short NEAR fits with K_max 2 and 4, control fits with K 2 and 4, a noiseless control fit | Pass or fail only |

Design decisions taken after seeing development numbers (cohort size, K_max = 4 subset size, margin check) are recorded in PROTOCOL.md under Evaluation cohort and Analysis plan.
