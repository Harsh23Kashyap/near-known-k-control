# Third-party notices

## NEAR code (MIT)

`src/near_model.py` is adapted from https://github.com/J1mmyYu1/NEAR at commit 87138ec7624754c1f716b21a551b28fd898330ca (model.py and train.py). The full licence text is in `src/LICENSE-NEAR`:

```
MIT License

Copyright (c) 2025 J1mmyYu1

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Unslop (CC BY 4.0)

The website's design direction and its screenshot review (`website/UI-SPEC.md`, `website/UNSLOP_REVIEW.md`) follow unslop by Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, read at commit 620163e (`skills/unslop/SKILL.md` and `skills/unslop/references/signs.md`). Licensed under Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/. No unslop text or code is copied into the site; the review lists which of its signs were checked and what changed.

## Fonts (SIL Open Font License 1.1)

- Newsreader by Production Type, from Google Fonts (github.com/google/fonts, ofl/newsreader). Licence: `website/public/fonts/newsreader/LICENSE`.
- Martian Mono by Roman Shamin, Evil Martians, from Google Fonts (github.com/google/fonts, ofl/martianmono). Licence: `website/public/fonts/martian-mono/LICENSE`.

Both are self-hosted as woff2 files with their licence files beside them, and are not sold on their own.

## Build tools

The website is built with Vite and TypeScript (MIT and Apache 2.0, installed from npm by `npm ci` from `website/package-lock.json`); they are not shipped in `website/dist/`.

## Python dependencies

Installed by `uv sync --frozen` from `environment/uv.lock`; none is copied into this repository. Licences as stated in each installed wheel's metadata (28 distributions on macOS arm64, CPython 3.11):

- torch 2.15.0: Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib
- numpy 2.4.6: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
- scipy 1.17.1, sympy 1.14.0, mpmath 1.3.0, jinja2 3.1.6: BSD
- cvxpy 1.9.4, clarabel 0.11.1, osqp 1.1.3, qdldl 0.1.9.post1, sparsediffpy 0.10.0: Apache-2.0
- scs 3.3.2, highspy 1.16.0, pytest 9.2.0, pluggy 1.7.0, iniconfig 2.3.1, filelock 4.3.2, setuptools 84.2.1: MIT
- cffi 2.1.1: MIT-0
- cloudpickle 3.1.3, fsspec 2026.9.0, joblib 1.6.0, markupsafe 3.0.4, networkx 3.6.1, pycparser 3.12: BSD-3-Clause
- pygments 2.21.0: BSD-2-Clause
- packaging 26.4: Apache-2.0 OR BSD-2-Clause
- typing_extensions 4.16.0: PSF-2.0
