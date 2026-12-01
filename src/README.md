# src

Study code imported by the runners and tests.

- `near_sim.py`: scene generator written from the paper's Appendix C.1.1 (20 x 20 grid, angles uniform in [-60, 60] degrees, per-target SNR) and the NRMSE metric from Appendix C.1.2.
- `near_model.py`: NEAR, adapted from the MIT-licensed repository at commit 87138ec (notice in `LICENSE-NEAR`), in its released code configuration.
- `knls.py`: the K-informed control (periodogram peaks, RELAX cycles, Levenberg-Marquardt).
- `emac.py`: EMaC with CVXPY and SCS in place of CVX.
- `fit_scene.py`: fits every method on one scene and writes its JSON and NPZ files.

These files are sealed in `results/freeze.json`; changing one breaks the seal check. Run them through `scripts/` (see the top-level README).
