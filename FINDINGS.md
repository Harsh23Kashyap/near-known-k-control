# Findings: study-005 (NEAR, ICML 2025)

Paper: "NEAR: Neural Electromagnetic Array Response" by Yinyan Bu, Jiajie Yu, Kai Zheng, Xinyu Zhang and Piya Pal (ICML 2025). The question, from PROTOCOL.md: in the paper's own simulation, is NEAR more accurate than a classical estimator given the same 64 samples and the same number of targets K? Claim ids in parentheses point to CLAIMS.md and claims.json.

## Primary result

Evidence labels: actual local execution, recomputed by separately implemented local validation and matched by a clean rerun.

On 30 of 30 simulated scenes generated after the protocol was frozen (seeds 10000 to 10029), NEAR's mean NRMSE was 1.364 times that of the K-informed control (95% paired bootstrap interval 1.194 to 1.976) (C1, C26). The interval lies entirely above the 1.10 equivalence margin, so the protocol's decision is "control better" (C2).

Over the same 30 scenes the control's mean NRMSE was 0.0613 and NEAR's was 0.0836 (C4). The control's NRMSE was lower than NEAR's by more than 1% in 30 of 30 scenes, so every scene is discordant and all 30 favour the control (C3). Per scene, NEAR's NRMSE was 1.098 to 2.615 times the control's, with a median of 1.807 over 30 scenes (C5).

The result clears the protocol's precision floor. The protocol calls a result inconclusive when fewer than 10 of 30 scenes are discordant or when the interval crosses a margin edge; here 30 of 30 are discordant and the interval does not cross 1.10 (C2, C3).

The comparison:

- The setting is the paper's own simulation: 2 targets, 20 dB SNR per target, and 64 of the 400 entries of a 20 x 20 virtual array observed (8 x 8 sampling) (C6). The scenes come from a generator this study wrote from the paper's Appendix C.1.1, because the released repository has no data generator (C29).
- The control fits K two-dimensional complex exponentials by least squares (periodogram peaks, up to 5 RELAX cycles, Levenberg-Marquardt refinement) from the same 64 noisy samples and the same K that NEAR gets, and it is given no noise level (C7). A control fit took 0.03 s and a NEAR fit 126.8 s on one CPU thread, each the mean of 30 fits (C20).
- NEAR ran in its released code configuration (commit 87138ec): L1 loss, inputs in [0, 1], 5,000 warm-up and 25,000 adaptation steps, learning rates multiplied by 0.1 from step 20,001, and K_max = 2 (C8).
- In the paper's simulation tables NEAR is the only method told the number of targets. Its model-based baseline, EMaC, is not, and the paper does not compare NEAR with a classical estimator that is (C9). This control fills that gap.

This is the outcome the protocol predicted if knowing K is enough to match NEAR. It does not show which part of NEAR produces its lead over EMaC (C27).

## Secondary measures

All descriptive, over 30 scenes unless a smaller count is given.

- Mean NRMSE was 0.0814 for the noisy full array, 0.2644 for EMaC and 0.9549 for NEAR without its regularizer (C16).
- EMaC ran with CVXPY 1.9.4 and SCS 3.3.2 in place of the paper's CVX. SCS reported an optimal status on 30 of 30 scenes, and the mean of 0.2644 is above the paper's 0.1889 (C17).
- With K over-specified on a 15-scene subset (K_max = 4 for NEAR, K = 4 for the control, true K = 2), NEAR's mean NRMSE was 1.336 times the control's (interval 1.131 to 1.743) (C18). Over-specifying K raised the mean NRMSE by a factor of 1.291 for NEAR (interval 1.188 to 1.963) and 1.192 for the control (1.043 to 2.219) on the same 15 scenes (C19).
- A Wilcoxon signed-rank test on the per-scene differences gave p = 1.9e-9. The test is descriptive; the decision uses the interval (C21).

## What failed

- Scene 10013. Both methods that are told K exceed an NRMSE of 1 on it (NEAR 1.3163, control 1.1986), while the noisy full array reaches 0.0684 and EMaC 0.5361 (C13). Its second target sits at elevation -0.696 degrees, and the scene holds 52.5% of NEAR's NRMSE sum and 65.2% of the control's (C12). The cause was not investigated. It is the control's only failure: its NRMSE was above 1.0 on 1 of 30 scenes (3%), under the protocol's 10% cap, so the comparison stands (C15).
- In this study's setup, one ordering in the paper's Table 1 reversed. Here NEAR's mean NRMSE (0.0836) sits slightly above the noisy full array's (0.0814); the paper's Table 1 reports NEAR below it (0.0495 against 0.0825) (C10). On the 8 development scenes before the freeze, NEAR averaged 0.0443 and the noisy full array 0.0885, the paper's ordering (C11), and that baseline run was within the tolerance written before it (C31). Post hoc and outside the protocol, leaving out scene 10013 gives NEAR 0.0411 against 0.0819 for the noisy full array over 29 scenes (C14), so the reversal comes from that one scene. Three parts of the setup are not the paper's: the random scenes, NEAR's configuration (the released code, not the one the paper's text describes, C8) and the scene generator, which this study wrote (C29).
- PROTOCOL.md asked for a validator blind to the claimed direction, and this one is not: it was written after its author had read the run's numbers (C23). It recomputed every number from the saved outputs; 23 of 23 checks passed and 8 of 8 planted corruptions were rejected (C22).
- No scene run failed. 30 of 30 exited with code 0 in the first run and 30 of 30 in the rerun, so the protocol needed no amendment (C30).

## Limits

- The simulation follows the control's model exactly. Each scene is a sum of K two-dimensional complex exponentials in white Gaussian noise, so the control's least-squares criterion is the maximum-likelihood criterion (PROTOCOL.md, Control). The paper also tests NEAR on real radar, where measured responses need not follow this model. That data is not released, and this study used no real-radar data.
- Only one cell of the paper's simulation tables was run: 2 targets, 20 dB, 8 x 8 sampling (C6).
- NEAR ran in the released code configuration, which differs from the paper text in the loss, the input range and a learning-rate step (C8, C28).
- One scene, seed 10013, holds 52.5% of NEAR's NRMSE sum and 65.2% of the control's (C12). The direction does not depend on it: the control was better in 30 of 30 scenes (C3), and post hoc, leaving that scene out raises the ratio to 1.862 over 29 scenes (interval 1.721 to 2.010) (C14). The reported result stays the 30-scene ratio of 1.364 (C1).
- The validator is not blind (C23), and it works from the saved estimates. It does not refit NEAR or the control.
- The clean rerun matched the first run on the same laptop with the same lock file: 456 fields compared, 0 differences, and every per-scene NRMSE bitwise identical (C24). That shows the run is deterministic on this machine. It has not been reproduced on another machine (C25).
- EMaC used a different solver from the paper, and its mean is above the paper's (C17).

## Unrun

Not run (C28; PROTOCOL.md, Unrun):

- NEAR in the paper-text configuration (squared L2 loss, inputs in (-1, 1], no learning-rate step).
- SIREN and NeRF2.
- The other cells of Tables 1 to 3, and Figures 2 and 3.
- K_max below the true K.
- A simulation with model mismatch, such as per-element gain and phase errors.
- The real-radar experiments, whose data is not released.
