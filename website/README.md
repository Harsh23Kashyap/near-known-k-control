# Website: NEAR scene bench

Static site for this study. It shows the paper half (what NEAR set out to do, its method, the reproduction on 8 development scenes) and the added comparison on 30 frozen scenes, with a scene bench that opens any scene, compares two methods cell by cell and downloads a checkable record.

## Build

```
npm ci
npm run build    # writes public/data.json from validated results, fills claim sentences, then builds dist/
npm run check    # compares every field of dist/data.json and every tagged sentence of dist/index.html back to claims.json and results/
```

- `build/project_data.py` reads `results/extension/scene-*.json` and `scene-*.npz` (no numpy needed), refuses to run if a `results/*-validation.json` did not pass or one of its input hashes changed, and writes `public/data.json` with a `data_sha256`.
- `build/fill_claims.py` writes each claim's text from `claims.json` into the elements of `index.html` that carry `data-claim`.
- `SITE_BASE` sets the path the host serves the site under (default `./`, relative paths).

## Export checker

The bench's "Download scene record" button saves a JSON file with the package version, the data hash and claim ids. From the package root:

```
python3 website/tools/check_export.py <file>
```

It exits 0 only if the provenance matches the built data and every per-scene value equals the saved run output and the separately implemented validation.

## Design

`UI-SPEC.md` (written before the code), `palette.json` (every declared colour pair, light and dark), `design-entry.json` and `UNSLOP_REVIEW.md` (screenshot review).
