# Ideas: NEAR (ICML 2025)

## Candidates

1. Equally informed control. Give a classical estimator the same 64 samples and the same K that NEAR gets: a least-squares fit of K 2D complex exponentials (RELAX-style cyclic re-estimation, then joint Levenberg-Marquardt), resynthesized on the 20 x 20 grid. Tests whether NEAR's simulated gain over EMaC comes from the neural representation or from knowing K. Cost: about 20 ms per scene for the control; NEAR fits are needed anyway.
2. K mis-specification in simulation. Run NEAR with K_max = K + 2 (the real-radar setting is K_max = 4 for 1 to 4 targets) and with K_max = K - 1. Tests whether the regularizer needs the exact rank or only a bound. Cost: one extra NEAR fit per scene per value, about 100 s each.
3. Code versus paper settings. Compare L1 against squared L2 loss, [0, 1] against (-1, 1] inputs, and the step decay at 20,000 against none, on the same scenes. Tests which configuration produced Table 1. Cost: up to 8 NEAR fits per scene.
4. Fixed compute budget. Record NEAR's NRMSE against Adam steps and wall time, next to the control's accuracy at its own cost. Tests whether NEAR needs all 30,000 steps and what accuracy one CPU-second buys for each method.
5. Response error against angle error. NEAR has lower NRMSE than the noisy full array but 2.7 to 4.1 times its DOA error at 2 and 3 targets (Figure 3). Stratify scenes by amplitude ratio and target separation to test whether NEAR's error concentrates on the weaker or the closer target.
6. Model mismatch. Add per-element gain and phase errors, or near-field curvature, so the exponential model is wrong for both methods. Tests whether NEAR's network absorbs deviations that break a parametric fit. Needs a mismatch model the paper does not give, so its settings would be my choice.
7. Off-sample blow-up. NEAR without the regularizer and SIREN have NRMSE above 1, worse than predicting zeros. Tests whether the excess comes from unobserved rows and columns far from the samples.

## Novelty check

Searched on 2026-12-01 for about 10 minutes: OpenAlex works citing NEAR (W7238683858), 14 arXiv API queries combining "implicit neural representation", "virtual array", "sparse array", "single snapshot", "Hankel", "matrix completion", "matrix pencil", "deep image prior", "MIMO radar" and "DOA", and OpenAlex lookups for the two classical estimators. The closest papers:

- V-RIS: Virtual-Aperture DoA Estimation with Sparse RIS (Zheng, Wang, Jin, Zhou, Qiu, Ling; arXiv 2607.27716, 2026; cites NEAR). Same far-field spatial recurrence as NEAR's regularizer, applied to a RIS aperture; compares against matrix-completion and least-squares baselines; does not evaluate NEAR. https://arxiv.org/abs/2607.27716
- Physics-Unrolled Neural Operator for Accelerating High-Fidelity Wireless Ray Tracing (Murshed, Rahman, Tang, Soltanaghai; arXiv 2608.18495, 2026; cites NEAR). Radio-map surrogate; unrelated to candidate 1. https://arxiv.org/abs/2608.18495
- Harnessing Holes for Spatial Smoothing with Applications in Automotive Radar (Bu, Rajamaki, Sarangi, Pal; arXiv 2401.06502). Same first author; classical single-snapshot DOA on sparse virtual arrays with holes; no neural model. https://arxiv.org/abs/2401.06502
- Model-based Implicit Neural Representation for sub-wavelength Radio Localization (Chatelier et al.; arXiv 2506.06387). Physics-structured INR for location-to-channel maps; different task, no comparison with NEAR. https://arxiv.org/abs/2506.06387
- Antenna Failure Resilience: Deep Learning-Enabled Robust DOA Estimation with Single Snapshot Sparse Arrays (Zheng et al.; arXiv 2405.02788). A trained network for single-snapshot sparse arrays, not an untrained INR. https://arxiv.org/abs/2405.02788
- The control's ingredients are classical: Hua 1992, matrix enhancement and matrix pencil (https://doi.org/10.1109/78.157226), and Li and Stoica 1996, RELAX (https://doi.org/10.1109/78.485924).

No searched paper compares NEAR with a K-informed parametric fit (candidate 1) or tests K mis-specification in NEAR's simulation (candidate 2). Candidate 1 is a control, not a new method, and is framed that way.

## Chosen hypothesis

Candidate 1, with candidate 2's K_max = 4 setting as a secondary measure.

Mechanism: NEAR's regularizer encodes the rank-K structure of a sum of K exponentials, and only NEAR is told K. If that prior, not the neural representation, is what makes NEAR beat EMaC and the noisy full array, then a K-informed parametric fit given the same 64 samples and the same K reaches a mean NRMSE no worse than 1.10 times NEAR's at 20 dB, 2 targets, 8 x 8 sampling. If the neural representation adds accuracy beyond the prior, NEAR's mean NRMSE is below 1/1.10 of the control's.

Outcomes that can be told apart (ratio R = mean NRMSE of NEAR / mean NRMSE of the control, paired 95% bootstrap interval over scenes):

- R interval entirely below 1/1.10: NEAR better; the network contributes beyond K.
- R interval inside [1/1.10, 1.10]: tie; the K prior explains NEAR's simulated advantage.
- R interval entirely above 1.10: control better; knowing K is enough, and NEAR recovers less of what K buys.
- Anything else: inconclusive.
