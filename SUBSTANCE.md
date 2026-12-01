# Substance: study-005 (NEAR, ICML 2025)

## What an expert learns

In NEAR's own simulated setting (2 targets, 20 dB, 8 x 8 samples of a 20 x 20 virtual array), a classical least-squares fit told the same number of targets had lower NRMSE than NEAR in 30 of 30 frozen scenes (mean ratio 1.364, 95% interval 1.194 to 1.976), so the paper's simulation tables, where only NEAR is told K, do not separate what the network adds from what knowing K is worth.

## Strongest objection

The simulation is the control's home ground. The scenes are exactly K far-field 2D exponentials in white Gaussian noise, the model the control assumes, so its least-squares fit is the maximum-likelihood fit; NEAR is meant for real radar, where that model holds only approximately, and the real-radar tables (4 to 6) cannot be checked because the data is not released. Two further points weaken the comparison: NEAR ran in the released code configuration (L1 loss, inputs in [0, 1], an unreported learning-rate step) rather than the paper-text one, and one scene (10013) holds 52.5% of NEAR's NRMSE sum and 65.2% of the control's.

What the record says in reply, and what it leaves open:

- The claim is limited to the simulated table, which is where the paper sets NEAR against EMaC. Nothing here speaks to real radar.
- The direction does not rest on scene 10013: the control was better by more than 1% in 30 of 30 scenes, and leaving that scene out post hoc raises the ratio to 1.862 over 29 scenes (interval 1.721 to 2.010) instead of lowering it.
- Still open, and unrun: the paper-text NEAR configuration, a simulation with model mismatch (per-element gain and phase errors), and the cause of the failure on scene 10013.

## Auditor verdict

Accept, on a re-check after the site and packaging fixes. All 31 claims trace to their evidence files and to the site text, and every displayed number matches its source at the shown rounding.

- The objection holds, and the record already limits the claim to fit it. The control is the maximum-likelihood fit for these scenes, but NEAR's regularizer encodes the same structure (along every row and column, each entry is a fixed combination of the K entries before it), and this simulation is the one the paper uses to rank NEAR above EMaC. The comparison is fair for the simulated table and says nothing about real radar; FINDINGS.md puts that limit beside the result.
- C27's reading holds. The sealed protocol predicted a tie or a control win if knowing K is enough to match NEAR, and the control won by more than 1% in 30 of 30 scenes. That outcome does not split NEAR's lead over EMaC between the network and its K-informed regularizer, and C27 does not claim it does.
- "What knowing K is worth" is shorthand: the control also assumes the exact sum-of-exponentials form. Since NEAR's regularizer assumes that form too, the lesson stands as written.
- Scene 10013 does not carry the direction: 30 of 30 scenes favour the control, and leaving it out post hoc raises the ratio.
