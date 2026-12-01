# Backlog: features to add and bugs to fix

One entry per feature or bug, found in use or in a test. An entry is never
deleted and its number never reused: when something changes, its status
changes and a dated line says why.

| Status | Means |
|---|---|
| **open** | to do |
| **fixed** | done; the entry names the release that has the fix |
| **left** | known and kept as it is for now; the entry says why |
| **closed** | dropped or not planned; the entry says why and when to look again |

What each release faced, solved and left unsolved is in its release notes
(`docling/engines/pipeline_template/notes/<version>.json`, shown on the
[pipeline site](https://sdamirsa.github.io/extrct_docling/)). This file is
the list of what to do next; when a release fixes or leaves an entry, its
notes and this file say so.

| # | Kind | Status | Title |
|---|---|---|---|
| [1](#1-a-table-that-continues-on-the-next-page-becomes-two-tables) | bug | open | A table that continues on the next page becomes two tables |
| [2](#2-read-figure-data-with-open-source-models) | feature | closed | Read figure data with open-source models |

## 1. A table that continues on the next page becomes two tables

**Bug · open** · found 2026-12-01

A table printed across a page break comes out as two tables. The part on
the second page is a table of its own, usually without the header row, in
`tables.jsonl`, `document.json`, the HTML, the markdown and the chunks, so
a reader of the chunks or of `tables.jsonl` sees half a table twice.

Docling finds and structures tables page by page, and neither Docling nor
this fork joins the parts afterwards.

- Example: to add (paper and pages).
- A fix could join, after the conversion, a table that ends at the foot of
  a page with one at the top of the next page that has the same columns and
  no caption of its own, and record in `tables.jsonl` which tables were
  joined. To measure first: how often it happens in the sample sets, and how
  often two tables that only look alike would be joined wrongly.

## 2. Read figure data with open-source models

**Feature · closed** 2026-12-01 · look again around 2027-12

The figure-to-data step reads chart values with a local model (Gemma 4 26B
in Ollama, `configs/figure-to-data/recommended-local.toml`) as well as with
a cloud model. The local reading is far behind, so the cloud config is the
one recommended for values that matter.

Tried, in the chart-to-data mini bench (rounds 1 to 5,
[`docs/mini-bench/chart-to-data/`](docs/mini-bench/chart-to-data/README.md)):

- seven open vision models in Ollama through this fork's figure-to-data
  engine: Gemma 4 12B, 26B-A4B and 31B (8-bit and 4-bit builds) and Qwen 3.8
  27B (standard and MTP builds);
- a model made for charts: Granite-Vision 4.1-4B through Docling's
  chart-to-CSV stage. It made 1 of 10 data charts usable, 8 of the 15
  figures would mislead, and 1 % of its values were within 5 % (round 1).

The best open model, Gemma 4 26B-A4B in 4 bits, had 148 of the 573 values of
the showcase paper's six main figures right; Claude Sonnet 5.5 through
OpenRouter at medium effort had 258 (both from the r9 tag, 2026-11-30,
[`showcase/README.md`](showcase/README.md#-the-figure-to-data-step)).

Closed because open models are still far from the cloud ones on this task,
and better engine work around them did not close the gap. Look again in
about a year with one of: a clearly better open vision model, an agent
built around an open model, or a model trained for chart data. To compare,
run the new reading on the showcase bundle and score it against round 5's
truth with `docs/mini-bench/chart-to-data/scripts/compare_bundles.py`, as
the r9 showcase readings were.
