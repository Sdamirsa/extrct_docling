<!-- last-reviewed: 2026-11-27 -->

# figure-panels: cutting a figure into its charts

**Task.** Before a figure is read, the prepare phase of figure-to-data cuts
it into its charts (`docling/engines/figure_data/panels.py`; since round 5
`cut_from_list`: the reading model lists the charts, the rules cut by its
list). The truth says how many charts a figure holds and where each one is.

**Where.**
[`docs/mini-bench/chart-to-data/round-4-plus-splitter/truth/`](../../../docs/mini-bench/chart-to-data/round-4-plus-splitter/README.md),
one JSON per figure (`A3.json` ... `W30.json`) plus the brief `PROMPT.md`.
The set itself (bundle, picture, size, figure type per id) is
`round-4-plus-splitter/figures.json`.

**Format.** `{"id", "charts": [{"label", "box": [x0, y0, x1, y1]}],
"not_chart", "note", "drawn_as"}`; boxes on a 0-1000 grid of the figure
image; `note` holds the drawing agent's hard calls (W07, W22, W26, W29, W30
can change a score, see the README).

**Size.** 51 figures, 236 charts (counted 2026-11-27): 10 from the bench
(33 charts), 11 from the showcase paper (39), 30 from 12 other aca papers
(164). Drawn blind on 2026-11-19 by four agents; on the 21 figures with a
chart count from earlier truth they gave the same count.

**Who reads it.** `round-4-plus-splitter/scripts/`: `score.py` (every
splitter against the truth), `score_one_rule.py`, `score_final.py` (the
final test), `check_engine_rule.py` (runs the engine's
`panels.cut_from_list` on the stored chart lists and writes
`final-test/engine-rule.json`), `truth_parts.py`, `build_set.py`,
`make_examples.py`, `final_sample.py`, `score_figex2_reader.py`.

**How to score.** A figure is cut right when the splitter returns as many
charts as the truth has and every chart is found (IoU of half or more); a
chart is whole in its box when the box also covers nine tenths of it. With
the figures prepared again (`amir-figdata prepare`):

```bash
uv run --no-sync python docs/mini-bench/chart-to-data/round-4-plus-splitter/scripts/check_engine_rule.py \
    --prepared <prepared folders>
```

The figure images the scripts look for (`round-4-plus-splitter/figures/`,
51 PNGs) are git-ignored: they are the papers' own artwork, copied there
by `build_set.py --prepared <prepared folders>` from figures prepared with
`amir-figdata prepare data/aca-papers_out data/round-4-showcase/cloud-sonnet-5-5
--out <prepared folders>` (its docstring).

**Licence.** 40 figures from aca papers (not openly licensed) and 11 from
the showcase paper (CC BY-NC-ND 4.0). Only the boxes are in git.

**Last measured.** Round 5, 2026-11-19
(`docs/mini-bench/chart-to-data/round-5/README.md`): the engine's rule cuts
37 of 51 figures right with Gemma 4 26B's list and 46 with Sonnet 5.5's or
Gemini 3.8 Flash's, against 24 with the rules alone.
