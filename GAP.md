# Gap: NEAR (ICML 2025)

## Demonstrated

- Method: an untrained implicit neural representation (NeRF encoding with 10 frequencies, two 4-layer ReLU MLPs of width 256 for the real and imaginary parts) is fit to one noisy snapshot observed on an 8 x 8 subset of a 20 x 20 MIMO virtual array. A learned linear-prediction regularizer (Theorem 4.5) forces every row and every column of the predicted grid to be a sum of K exponentials, with K given.
- Simulation (Appendix C.1.1): x_k ~ CN(0, 1), azimuth and elevation uniform in [-60, 60] degrees, per-target SNR, 50 Monte Carlo trials per setting. Table 1 (8 x 8, 2 targets per Table 2's caption): NEAR NRMSE 0.2248 / 0.0495 / 0.0189 at 10 / 20 / 30 dB, against 0.2608 / 0.0825 / 0.0261 for the noisy full 20 x 20 array and 0.3537 / 0.1889 / 0.0921 for EMaC. NEAR without the regularizer and SIREN stay above 1.0. Tables 2 and 3 vary the pattern size and the number of targets; Figures 2 and 3 report resolution probability and DOA error.
- Real radar (IMAGEVK-74, 67 to 69 GHz): Tables 4 to 6 and Figures 6 to 13.
- Assumptions: far-field targets and planar waves; a single snapshot; K known exactly in simulation and bounded by K_max = 4 on real data; theory for polynomial activations while the network uses ReLU.
- In simulation no baseline is given K. EMaC minimizes a nuclear norm without a rank value; SIREN and NEAR without the regularizer use no structure.

## Reproducible here

- The simulation (Tables 1 to 3, Figures 2 and 3): the scene generator is rebuilt from Appendix C.1.1 and eq. 2, and NEAR is reimplemented from the MIT code at commit 87138ec. One NEAR fit is 30,000 Adam steps; on this laptop one step took 3.2 ms on one thread with the machine under a load average of about 20, so a fit takes about 100 s. The paper's 50 trials for each of 8 NEAR cells would be about 11 CPU hours, so trials are reduced and each trial is kept unchanged.
- EMaC can be run with CVXPY and SCS in place of CVX; the paper does not state the noise bound delta, so the oracle value sigma_n * sqrt(64) is used and recorded as a setting difference.
- Not reproducible: the real-radar results (data not released), the NeRF2 baseline, and Table 6 timings (different hardware, device per method not stated).
- Three code versus paper differences must be fixed before any run: L1 (code) or squared L2 (paper) loss, inputs in [0, 1] (code) or (-1, 1] (paper), and a 0.1 learning-rate step at adaptation step 20,000 (code only). The README's pins (numpy 1.24.3, scipy 1.16.0, torch 2.2.0) cannot be installed together: uv reports that scipy 1.16.0 needs numpy >= 1.25.2.

## Weakness

- The simulation does not separate the neural representation from the rank prior. NEAR is told the exact K; its only model-based competitor, EMaC, is not. A classical estimator given the same 64 samples and the same K (least-squares fit of K 2D exponentials, which is the maximum-likelihood fit under the simulation's own noise model, then resynthesis on the full grid) is the strongest equally informed control, and it is absent.
- Secondary gaps: K mis-specification is never tested in simulation, although the real-radar runs use K_max = 4 for 1 to 4 targets; NEAR's lower response error than the full array does not carry over to DOA error (2.7 and 4.1 times the full array's at 2 and 3 targets, Figure 3); seeds and minimum target separation are not stated.

## Prior work

- K-informed single-snapshot 2D frequency estimators are classical: matrix enhancement and matrix pencil (Hua 1992, https://doi.org/10.1109/78.157226) and RELAX (Li and Stoica 1996, https://doi.org/10.1109/78.485924). NEAR cites EMaC (Chen and Chi 2013) and sparse-array completion work by the same group, but none of these K-informed estimators appears as a simulation baseline.
- Later work: OpenAlex lists 2 works citing NEAR on 2026-12-01. V-RIS (arXiv 2607.27716) uses the same finite-order far-field spatial recurrence to reconstruct a virtual RIS aperture and compares against matrix-completion and least-squares baselines, in a RIS-coded single-antenna setting, without evaluating NEAR. RayNO (arXiv 2608.18495) is a ray-tracing surrogate and does not address the question. Fourteen arXiv API searches (terms in IDEAS.md) found no paper that compares NEAR with a K-informed parametric fit.
- So the control is not a new method. What is untested is NEAR's simulation result against it.

## Outcomes

- Useful either way, on a fresh evaluation cohort with a paired confidence interval: NEAR's mean NRMSE below 1/1.10 of the control's means the neural representation adds accuracy beyond the K prior; the control's mean NRMSE below 1/1.10 of NEAR's means the K prior alone buys more than NEAR extracts from it.
- Tie: the 95% confidence interval of the ratio of mean NRMSEs lies inside [1/1.10, 1.10]. That would say NEAR's advantage over EMaC is fully explained by knowing K.
- Failure: the NEAR baseline misses its fidelity tolerance, the control fails to converge on more than 10% of scenes, or the interval is too wide to fall on either side of the margin (inconclusive).
