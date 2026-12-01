# UI spec: NEAR scene bench

Written before the page code. The research object is a 20 x 20 virtual antenna array of which 64 entries are measured; every design choice below starts from that grid.

## Audience and job

- Readers: a wireless sensing or signal processing researcher who knows NEAR or array processing, and who has a few minutes.
- Job of the page: say in one screen what this study asked, what it found with its denominator and what the control scored; then let the reader pick any of the 30 frozen scenes, see the 64 samples each method gets, compare two methods cell by cell, and download a record that a bundled checker accepts.
- The paper half (what NEAR set out to do, its method in plain terms, the reproduction on 8 development scenes) and our half (the added comparison, its result, the failure scene, the checks) sit under separate headings that name their own setting.

## Type pairing

- Newsreader (Production Type, OFL 1.1) for headings and text. Its optical size axis gives tighter display cuts at heading sizes and an open text cut at 18 px. Weights 400 and 500 only; hierarchy comes from size and colour.
- Martian Mono (Evil Martians, OFL 1.1) at 87.5% width for figures that a reader compares: NRMSE readouts, seeds, array indices and chart axis labels. Never for headings, eyebrows or body.
- Scale on a 1.25 ratio from 16 px: 13, 14, 16, 18 (body), 20, 25, 32, 40. Body line height 1.6, headings 1.15, measure capped at 68ch.
- Self-hosted woff2 in `public/fonts/` with their OFL files; no font request leaves the site.

## Palette with contrast

Tinted graphite ramp toward the cool grey of an RF lab bench, one chrome accent (muted violet `#74548e`) for the primary action, links, the selected scene and the per-scene ratio. The fringe keeps its own data colours (teal and graphite) and never doubles as chrome. All pairs are declared in `palette.json` and checked by `prt contrast`. The first choice, deep teal `#0a5e6b`, was dropped after another site in the registry took a teal (CIEDE2000 1.0 apart). The second, ink navy `#1f2a6e`, was dropped after another site at the same institution registered a navy 4.6 apart. The violet was at least 18.4 from each of the 9 accents in the registry when `prt registry-claim` registered it (1 December 2026, 11:43 IST).

| Role | Light | Dark | Ratio (light / dark) |
|---|---|---|---|
| Page | `#f3f6f6` | `#0f1516` | |
| Raised surface | `#ffffff` | `#162022` | |
| Sunken surface | `#e8eeee` | `#1d292b` | |
| Primary text on page | `#132325` | `#e3ecec` | 14.92 / 15.34 |
| Secondary text on page | `#3b4d50` | `#b9c8ca` | 8.18 / 10.69 |
| Muted text on page | `#536569` | `#98abae` | 5.63 / 7.70 |
| Accent as text on page | `#74548e` | `#c6b6ea` | 5.68 / 9.90 |
| Text on accent button | `#ffffff` on `#74548e` | `#0b1517` on `#c6b6ea` | 6.17 / 9.95 |
| Control border on page | `#6e8084` | `#7d9195` | 3.80 / 5.58 |

- Fringe (real part of the response): graphite `#2b3d41` for negative, `#eef2f2` near zero, teal `#0a5e6b` for positive. In dark mode `#c9d5d7`, `#1d292b`, `#4fb3c0`.
- Error map: one sequential ramp from `#e3eaea` (no error) to primary ink (largest cell error of the two methods being compared). The two maps always share one scale.
- Semantic colour: none. The control and NEAR are told apart by position and label, not by red and green.
- Hairlines are primary ink at 12% opacity. No gradients, glows or coloured shadows.

## Spacing

4 px grid; steps 4, 8, 12, 16, 24, 32, 48, 64. Inside a group 8 to 16, between groups 24 to 32, between sections 48 to 64. Cells of the aperture grid are square with a 2 px gap so the 64 measured cells read as rows and columns, not as a texture.

## Layout archetype

- First screen: split. Left, the question, the finding with its denominator, the control's score and one action ("Open the scene bench"). Right, one saved scene drawn as a sampled aperture with the NEAR and control error maps under it.
- Then "The paper": what it set out to do, the method in plain terms, the reproduction on 8 development scenes.
- Then "The added comparison": the 30-scene result, the post hoc check beside it, the cohort plane, the failure scene.
- Then the scene bench (application), then labelled disclosures for methods, limits, checks, unrun work, sources and licences.
- Below 64rem the split stacks text first, figure second. Card rows use `.stack-grid`, label/value facts `.pair-list`, so 200% and 250% text stack instead of squeezing.

## Signature visualisation

The sampled aperture: the 20 x 20 grid as square cells, the real part of the response as a teal and graphite fringe, the 64 measured cells (rows and columns 0, 1, 2, 3, 4, 9, 14, 19) ringed in ink. Under it, each method's per-cell error on one shared scale, scaled so that the root mean square of a map equals that method's NRMSE. A second, smaller figure places the 30 scenes on a log-log plane, control NRMSE across and NEAR NRMSE up, with the equal line and the 1.10 margin line; clicking a point opens that scene in the bench.

## Control states

- Scene select (native `select`), method pair (two radio groups), view switch (fill-in or error), step buttons 1 to 4, Play, Pause, Reset, Export, disclosure summaries.
- Every control is at least 44 px tall, has a visible 3 px focus ring in primary ink, a hover step of one surface tone, a pressed state with `aria-pressed` or the checked radio, and a disabled look for Pause when nothing plays.
- Loading: a status line with `aria-busy="true"` and reserved figure space. Error: a plain sentence, the HTTP reason and a Retry button. Storage denied or corrupt: the bench opens on its defaults.

## Motion

- One user-started, finite replay of how a scene is scored: step 1 the true response, step 2 the 64 samples each method sees, step 3 the method's fill-in of the other entries, step 4 its error map and NRMSE. 1.6 s per step, stops at step 4, Pause and Reset, direct stepping.
- Under reduced motion Play is hidden and the step buttons remain. A hidden tab pauses the replay.
- Transitions: 160 ms ease-out on cell fill and opacity only. Step buttons change state at once, so their labels never pass through a half-way colour. No entrance motion, no loops.

## Copy tone

Plain and specific, sentence case, numbers with denominators, no exclamation marks, no trailing periods on labels and buttons. Claim sentences appear verbatim from `claims.json` with their ids and evidence labels. The comparison is framed as a control the paper does not run, never as "NEAR loses". The Table 1 difference appears only beside the development-scene result and the failure scene, as a difference in setup.

## References used

1. Unslop by Damir Sokolovsky, CC BY 4.0, commit 620163e (SKILL.md and references/signs.md). Decided: one accent used rarely, quiet chrome with the colour spent on the aperture figure, sentence-case labels, weights 400 and 500, and the screenshot review in `UNSLOP_REVIEW.md`.
2. NEAR paper, Figure 1 (right) and Appendix C.1.1: the 8 x 8 pattern on the 20 x 20 grid. Decided: the aperture grid with the measured rows and columns ringed, drawn in the paper's index order.
3. NEAR paper, Table 1: methods as rows, NRMSE as the measure. Decided: the bench's per-scene table keeps the paper's method names (benchmark as the noisy full array, NEAR, NEAR without its regularizer, EMaC) and adds the control as its own row.
4. WCAG 2.2 criteria 1.4.3, 1.4.11, 1.4.4, 1.4.10 and 2.2.2. Decided: the contrast floors in `palette.json`, reflow at 200% and 250% text, and the pause and reset controls on the replay.
5. Newsreader and Martian Mono specimens on Google Fonts. Decided: Newsreader's optical sizes for headings and text, Martian Mono's width axis at 87.5% so figures stay narrow in tables.
