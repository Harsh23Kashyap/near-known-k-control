# validate

Checks written separately from the study code; none of the three files imports `src/` or `scripts/`.

- `validate_extension.py --run results/<name> [--record results/<name>-run.json] --out <file>`: regenerates each scene from its seed, recomputes every per-scene NRMSE, R, the paired bootstrap interval (PCG64 seed 20261201, 10,000 resamples), the counts and the decision, then compares them with `analysis.json`. It also checks the seal and runs 8 planted corruptions, which must all be rejected. On `results/extension`: 23 of 23 checks pass.
- `validate_public_copy.py --out <file>`: runs the checks and the 8 corruptions of `validate_extension.py` on the path-free run record and receipts in `results/public/`. It is for the public release, which leaves out the originals because they contain local paths. A PROTOCOL.md with its paths replaced passes the seal check only if its sha256 equals the one `results/public/public-copies.json` records for the sealed file. On `results/extension`, 24 of 24 checks pass and 8 of 8 corruptions are rejected, both in the full package and in a fresh copy of the public release.
- `compare_rerun.py --original results/extension --rerun results/<name> --out <file> --environment <text> --commands <cmd ...>`: compares a rerun with the first run under the tolerances in PROTOCOL.md (Rerun tolerance).
