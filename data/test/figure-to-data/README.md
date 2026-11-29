<!-- last-reviewed: 2026-11-27 -->

# figure-to-data: the numbers behind a chart

**Task.** `amir-figdata step` (and `amir-batch --figure-data`) reads each
chart of a converted paper and writes its values. The truth says, per
figure, which charts it holds and every value they show.

**Format.** One `extrct.figure-data/1` JSON per figure, the schema the
engine itself writes (`docling/engines/figure_data/schema.py`, `ChartData`),
so truth and prediction go through the same code. A figure is named by its
bundle and `self_ref` (`figure.bundle`, `figure.self_ref`); each panel has
`kind`, `axes`, `series` and `data` rows (`category`, `series`, `value`,
`err_lo` / `err_hi`, `source`: `printed`, `vector` or `raster`). The rules
the truth agents worked under (no model output seen, printed numbers first,
axes calibrated on three or more ticks) are in the first README below.

## The truths

Counted on 2026-11-27 (files; panels; `data` rows):

| Set | Where | Size | Made | Papers |
|---|---|---|---|---|
| Bench, rounds 1-3 | [`docs/mini-bench/chart-to-data/truth/`](../../../docs/mini-bench/chart-to-data/truth/README.md) | 15 figures (10 with data, 5 without); 33 panels; **560 values** | 2026-11-17, three `claude-fable-5-2` agents (`PROMPT-A/B/C-*.md`) | 11 aca papers (`docs/mini-bench/chart-to-data/testset.json`, `FIGURES.md`) |
| Showcase, round 4 | [`docs/mini-bench/chart-to-data/round-4/truth/`](../../../docs/mini-bench/chart-to-data/round-4/truth/README.md) | 6 figures (S02-S06, S08); 13 charts; **573 values** | 2026-11-19, three `claude-fable-5-2` agents (`PROMPT.md`) | the showcase paper |
| Showcase sample | [`docs/mini-bench/chart-to-data/round-4/truth-sample/`](../../../docs/mini-bench/chart-to-data/round-4/truth-sample/STRUCTURE.md) | 5 figures (pictures 10-14); 10 panels; **60 values** (printed "Correct" shares; the figures hold thousands) | 2026-11-19 | the showcase paper |
| Round 5 | `docs/mini-bench/chart-to-data/round-5/truth/`, `round-5/truth-sample/` | **byte-identical copies** of round 4's two folders (`diff -r` empty, sha256 of all 8 + 7 files equal, checked 2026-11-27) | | |
| Smoke set | `tests/data/figure_data/truth/` (F1-F5) + `tests/data/figure_data/testset-5.json` | 5 figures; 35 panels; 650 values | 2026-11-09, one agent | F1, F2 the showcase paper (the same figures as round 4's S04, S06); F3 HeartAgent, F4 AMIE-Mx, F5 AMIE-Cardiology (aca papers) |

Round 4 checked two truths of the same figures against each other: S04
agrees with F1 on all 144 values, S06 with F2 on the 40 of 52 that pair
(`round-4/truth/README.md`). Change round 4's and round 5's copies together,
or not at all.

## Who reads it

- `amir-figdata score <truth dir> <prediction dir> [--out DIR]`
  (`docling/engines/figure_data/scoring.py`, `score_dirs`): every
  `extrct.figure-data/1` file under the prediction folder (recursively) is
  paired with the truth of the same bundle name and `self_ref`; a truth
  without a prediction scores as empty. Reports panels, kind, series and
  category F1, values within 0.02 / 0.05 (`|pred - true| / range`, the
  range of the truth's value axis), mean error, printed MAPE, seconds and
  GPU memory (`--out` writes `score.json` +
  `score.md`).
- The bench's own analysis, rounds 1-5:
  `docs/mini-bench/chart-to-data/scripts/` (`analyze.py`, `judge_inputs.py`,
  `compare_runs.py`, `compare_bundles.py`, `control_score.py`,
  `control_charts.py`, `plot_metrics.py`, `import_agent_answers.py`,
  `run_round3.sh`; `BENCH_ROUND=round-4` picks a round's truth). How each
  round was run: the round's README, section "Repeat it" / "Reproduce".
- `tools/figure-labeler/validate.py` validates a truth file.
- No test reads `tests/data/figure_data/truth/`;
  `tests/test_engines/test_figure_data.py` reads only
  `tests/data/figure_data/ollama_recorded.json` (recorded model replies, not
  truth).

## How to score a new reading

```bash
# prepare into a scratch folder (the bundles stay untouched), read, score
uv run --no-sync amir-figdata prepare data/aca-papers_out --pdf-dir data/aca-papers \
    --out <scratch>/run
uv run --no-sync amir-figdata read <scratch>/run --method ollama
uv run --no-sync amir-figdata score docs/mini-bench/chart-to-data/truth <scratch>/run \
    --out <scratch>/score
```

The truth names pictures by the `self_ref` of the conversion it was drawn
on (the bench: the r4 bundles of `aca-papers`, per its README; round 4:
`showcase/default/Public-test-manuscript`, per `round-4/testset.json`). A conversion that numbers the pictures
differently does not pair: compare `figure.page` and `figure.bbox` first.

## Licence

- aca papers: not openly licensed. Only derived numbers are in git; the
  figure crops of the bench (`docs/mini-bench/chart-to-data/figures/`) are
  git-ignored, re-cut from a bundle with `FIGURES.md`.
- Showcase paper: CC BY-NC-ND 4.0 (`showcase/LICENSE`).

## Last measured

- Bench, 15 figures: round 3, 2026-11-18,
  `docs/mini-bench/chart-to-data/round-3/README.md` (one cloud call per
  figure with Sonnet 5.5 returned all 560 values; the local model left 6 of
  10 charts usable).
- Showcase: round 5, 2026-11-19,
  `docs/mini-bench/chart-to-data/round-5/README.md` (local 148 of 573 right,
  cloud 378 of 573; 46 of 60 sampled bars right in the cloud).
- Not yet read: the release set's synthetic charts have exact values
  (`../release-set/truth/synthetic-two-column.json` → `charts[]`: two ROC
  curves, a confusion matrix, a grouped bar chart, a line chart with error
  bars, 65 values; the scan's ROC curves again, 38), the first truth here
  that is CC0 and exact rather than read by hand.
