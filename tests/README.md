# tests

Unit tests for the generator, the metric, the control, EMaC and the runners (17 tests).

```
OMP_NUM_THREADS=1 environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

Run from the package root after `uv sync` in `environment/`. Expected: `17 passed` (3.5 s on an Apple M4 Pro).
