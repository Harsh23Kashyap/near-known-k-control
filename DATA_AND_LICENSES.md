# Data and licences

## Data

- No external dataset is used. Every scene is simulated by `src/near_sim.py`, written from Appendix C.1.1 of the NEAR paper (PMLR, ICML 2025): a 20 x 20 virtual array, 2 targets with angles uniform in [-60, 60] degrees, complex amplitudes drawn as CN(0, 1), 20 dB SNR per target, and the 8 x 8 sampling pattern with indices {0, 1, 2, 3, 4, 9, 14, 19}. Seeds: 1 to 8 for development, 10000 to 10029 for the sealed evaluation.
- `results/` holds the saved outputs of this study (scene JSON and NPZ files, analysis, validation and rerun records). They are released under the same MIT licence as the code.
- The paper's real-radar measurements (its Tables 4 to 6) are not released and were not used.
- The paper itself is cited, not redistributed. Quoted numbers from its tables are used for comparison only.

## Code and assets

| Item | Licence | Where |
|---|---|---|
| This study's code, site and documents | MIT | LICENSE |
| `src/near_model.py` (adapted NEAR code, commit 87138ec) | MIT | src/LICENSE-NEAR |
| Newsreader and Martian Mono fonts | SIL Open Font License 1.1 | website/public/fonts/*/LICENSE |
| unslop (design review method, credited, nothing copied) | CC BY 4.0 | THIRD_PARTY_NOTICES.md |
| Python dependencies (installed by uv from environment/uv.lock, not shipped) | see THIRD_PARTY_NOTICES.md | environment/uv.lock |
| Vite and TypeScript (build only, not shipped) | MIT, Apache 2.0 | website/package-lock.json |
