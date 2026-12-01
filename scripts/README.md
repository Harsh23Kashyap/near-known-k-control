# scripts

Runners and analysis. Run from the package root with `environment/.venv/bin/python`.

- `run_dev.py`: baseline run on the 8 development scenes (seeds 1 to 8).
- `dev_power.py`: discriminating-power check on the development results.
- `run_extension.py [name]`: the sealed 30-scene run (seeds 10000 to 10029) into `results/<name>/` (default `extension`); it refuses an existing directory. 6 workers, about 20 minutes on an Apple M4 Pro.
- `analyze.py results/<name>`: writes `analysis.json` (R, paired bootstrap interval, counts, decision).
- `record_extension_run.py [name]`: writes `results/<name>-run.json` with exit codes and the sha256 of every output.
- `make_public_records.py`: copies `results/extension-run.json`, `results/rerun.json` and the receipts of `results/extension`, `results/rerun-1` and `results/baseline/dev-run1` into `results/public/` with local paths replaced, and writes `public-copies.json` there with the sha256 of every original and every copy. It refuses to overwrite an existing `results/public/`.
- `posthoc_drop_scene.py results/extension --drop 10013 --out <file>`: post hoc diagnostic, outside the protocol.
- `runlib.py`: shared runner code; it imports the `prt` integrity helpers from `../../toolkit`.
