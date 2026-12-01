# Environment for study-005 (NEAR simulation)

CPU only. Tested on macOS 26 (Darwin 25.6.0), Apple M4 Pro, 48 GB RAM, with CPython 3.11.15 and uv 0.11.31.

## Fresh machine

```
cd environment
uv sync --frozen --no-build --python python3.11
.venv/bin/python -c "import torch, numpy, scipy, cvxpy; print(torch.__version__, numpy.__version__, scipy.__version__, cvxpy.__version__)"
```

Expected output: `2.15.0 2.4.6 1.17.1 1.9.4`. `--no-build` installs wheels only; `--frozen` installs exactly what uv.lock lists (49 packages, about 770 MB on disk, mostly torch). No package runs install scripts, and nothing needs a login, a GPU or network access after the sync.

On the laptop where this package was built, the shared wheel cache was used: `UV_CACHE_DIR=<research root>/cache/uv`.

## Checks

```
OMP_NUM_THREADS=1 .venv/bin/python -m pytest -q -p no:cacheprovider ../tests
```

17 tests; 3.8 s on the build laptop (`17 passed in 3.84s` at the stage 17 audit).

## Why these versions

The NEAR README asks for numpy 1.24.3, scipy 1.16.0 and torch 2.2.0. These cannot be installed together: `uv pip compile` reports that scipy 1.16.0 requires numpy >= 1.25.2. The versions here were already in the shared cache for CPython 3.11. EMaC needs a convex solver; the paper used CVX (MATLAB), and CVXPY with SCS is the free substitute.
