# Unslop review

Method: unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), `SKILL.md` and `references/signs.md`, applied to the QA screenshots in `qa/screenshots/` viewed as images, group by group. Pages taller than one viewport were cut into segments before viewing. The phone 250% full-page capture of the final run is 47,497 px tall and Chromium repeats the top of the page below about row 32,768 in it, so the lower part was checked on the viewport-by-viewport capture in `qa/segments/` (`phone-text-250.json`: 60 segments covering 47,497 px; `tablet-text-200.json`: 22 segments covering 21,427 px; `phone-expanded.json`: 23 segments covering 17,711 px; each records the sha256 of the `dist/index.html` it was taken from, which is the current build). The segments of the earlier build, 25 of them for tablet-text-200 at 23,673 px, are in `qa/history/segments-before-2026-12-01T11-49-03/`.

## Direction

- Product: a page that tells a wireless sensing researcher whether NEAR beats a classical fit told the same number of targets, in the paper's own simulation, and lets them check any of the 30 scenes.
- Character: exact, quiet, a little cool.
- World: an RF lab bench and the array itself, rows and columns of antenna cells.
- Moments: the sampled aperture on the first screen and in the bench, and the 30-scene plane.
- Signature: the 64 measured cells ringed in ink on every grid.

## Audit, first QA runs

Screens: desktop-home, desktop-dark, tablet-text-200, phone-text-250 and the step-* images of the runs whose reports are kept in `qa/history/` (8 reports generated from 10:10 to 10:31 IST: the first at 40 of 44 checks, two later ones at 43 of 44, the rest at 44 of 44 after each fix).

- Surfaces and color: one graphite ramp and one accent (teal in these runs, see fix 8); no gradients, glows, washes or glass. No sign found.
- Type: headings at weight 500, sentence case, no tracked uppercase, no italics. Numbers in the bench in Martian Mono with tabular figures, 4 decimals for NRMSE and 3 for ratios throughout. No sign found.
- Icons: none used; no emoji. The disclosure marker is a plus and minus glyph in one size.
- Spacing: one sign. On desktop the narrative column left the right 40% of the page empty for the whole comparison section, while the 30-scene plane sat below the text it explains ("big empty gaps" next to cramped stacking).
- Copy: one sign. A note under the Table 1 difference used a "this is X, not Y" construction; rewritten as a plain list of the three setup differences.
- Components: one sign. In the plane the "Scene 10024" label was drawn over neighbouring points and could not be read (`desktop-home`, comparison section).
- Landing: one primary action ("Open the scene bench") and one text link; the first screen holds the question, the setting, the finding with its denominator, the control's score and one saved scene. No sign found.
- Visuals: the only visuals are drawn from saved run outputs. No decorative filler.
- Motion: the replay is user-started, four steps, with Pause and Reset; no loops, no entrance motion.
- Enlarged text: at 250% on a phone, a heading word ("Electromagnetic") overflowed its line and widened the page; at 200% and 250% a visually hidden heading counted as squeezed text; the inline checker command (`code`) did not wrap. All three were QA failures.

## Fixes

1. Comparison section: the 30-scene result text and the plane now sit side by side above 72rem, the plane sticky beside the text it explains; below that width they stack, text first.
2. Plane labels: the selected scene's label moved to the left of its point with a halo in the surface colour; scene 10013 got its own label.
3. Copy: the note rewritten as above; the meta description now carries its denominator (30 of 30 frozen scenes).
4. Headings break long words (`overflow-wrap: break-word`, `hyphens: auto`); inline code wraps anywhere; the hidden heading became an `aria-label` on its section.
5. Secondary measures (other methods on the same 30 scenes; the 15-scene subset with K over-specified) moved into disclosures whose summaries name their setting, so the main column reads question, result, post hoc check, failure scene, Table 1 ordering.
6. Dark mode: the first-screen caption said "darker is larger", which is wrong in dark mode, where large errors are drawn light. It now says the closer a cell is to the text colour, the larger its error, which holds in both themes.
7. Double rule: the last secondary disclosure in the comparison section drew a bottom hairline 56 px above the next section's top hairline (`step-play-and-pause-the-replay.png`); its bottom rule was removed.
8. Accent: the registry check before the final build failed because another site had taken a teal 1.0 CIEDE2000 away from this one. The chrome accent is now ink navy `#1f2a6e` (18.8 from the nearest registry entry), used on the primary button, links, the selected scene point and the per-scene ratio; the fringe keeps teal and graphite as data colours. Contrast was rechecked for every pair in `palette.json`.
9. Headings: the section holding the Table 1 difference (30 frozen scenes) also repeats the development-scene result (8 scenes), so its heading now names both settings: "Table 1 ordering: the 30-scene cohort against the 8 development scenes".

## After the fixes (final QA run)

- `desktop-home` and `desktop-dark`: the first screen is one composed split with no dead band; the plane reads beside the result; labels clear the points. One accent per chart (the selected scene in ink navy), everything else in ramp steps; the navy button and the teal fringe read as two roles, not two accents competing.
- `tablet-text-200` and `qa/segments/tablet-text-200-*`: every line wraps inside the page; headings hyphenate; the bench controls stack one per row; tables scroll inside their named regions.
- `qa/segments/phone-text-250-*`: same, down to the footer, whose two lines read in full in the last segment. The grid panels keep their drawn size; every value they show is also in the text readouts and the per-scene table.
- Template check: swapping the product name would not fit another product, since the first screen is this study's own grid and numbers.

Not changed, with reasons:

- The true-response panels look busy. They are the real part of two plane waves at the sampled angles, which varies quickly from cell to cell; smoothing or showing the magnitude instead would change what the panel claims to show.
- Lighthouse SEO is 60 on both presets because the page carries the required `noindex`.
- No screen-reader session and no usability test with people were run (the QA report lists both as unverified).

## Review of the build that fixes the stage 20 defects

Screens from the 10th QA run (1 December 2026, 11:47 IST, 44 of 44 checks): the first screens of desktop-home and desktop-dark, tablet-home, the 7 step-* captures, and the viewport segments in `qa/segments/` (phone-expanded 23, tablet-text-200 22, phone-text-250 60), all taken from the `dist/index.html` with sha256 `91ef4a1c...`.

10. Accent: the registry check failed again after another site at the same institution registered a navy 4.6 CIEDE2000 from ink navy `#1f2a6e`. The chrome accent is now muted violet `#74548e`, with `#c6b6ea` in dark mode. It was at least 18.4 from each of the 9 other registered accents when `prt registry-claim` registered it at 11:43 IST. It sits where the navy was: the primary button, links, the selected scene point, the ratio rule and readout, and the 10% tint on the compared rows of the per-scene table. The fringe keeps teal and graphite as data colours. All 40 pairs in `palette.json` pass `prt contrast`; accent text is 5.26 to 6.17 in light mode and 8.03 to 9.90 in dark mode. Fix 8 and the navy notes above describe the earlier build.
11. First-screen figure: from 700 to 1,023 px the four grids sat 3 + 1 or 4 in one row, so the caption's "Top ... Bottom" was wrong. The grid now has two columns from 40rem up and one column below it, and the figure is capped at 46rem wide when the first screen stacks. In tablet-home (768 px) the true response and the samples sit on top and the two error maps below.
12. Step buttons: they no longer transition, so the pressed state switches at once and a label never shows a half-way colour. The 160 ms fade stays on the grid cells only.
13. Captures: each step capture now follows the first-screen action to the bench and waits 400 ms after the step, so the 7 captures differ and none was taken during a transition. The phone-expanded page is 17,711 px tall and its full-page capture repeats the page top below about row 16,400, so it was read on the 23 viewport segments, which are clean down to the footer. The last two segments both show the page bottom, because the scroll stops at the end.
