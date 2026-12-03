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
| [3](#3-the-default-conversion-does-not-fit-a-16-gb-gpu) | bug | fixed | The default conversion does not fit a 16 GB GPU |
| [4](#4-a-chart-with-a-second-y-axis-loses-the-values-read-on-it) | bug | open | A chart with a second y axis loses the values read on it |
| [5](#5---only-on-a-supplement-leaves-its-manuscript-without-the-pairing) | bug | open | `--only` on a supplement leaves its manuscript without the pairing |
| [6](#6-the-agent-method-reads-a-papers-figures-one-after-another) | feature | open | The agent method reads a paper's figures one after another |
| [7](#7-name-figures-and-tables-by-the-label-the-paper-prints) | feature | open | Name figures and tables by the label the paper prints |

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

## 3. The default conversion does not fit a 16 GB GPU

**Bug · fixed** in r10 (2026-12-03) · found 2026-12-02

`amir-batch <pdf>` with no flags stopped on a 16 GB GPU while it loaded its
models: CUDA out of memory, exit code 1, no bundle (RTX 5080, 8 s in,
15.5 GiB in use). The default loaded Granite-Vision 4.1-4B twice, once for
the tables the PDF has no text for
(`docling/models/stages/table_structure/table_structure_model_granite_vision.py`)
and once for picture descriptions
(`docling/models/inference_engines/vlm/transformers_engine.py`): the same
pinned checkpoint with the same settings. Both loaders are upstream
Docling's, which holds one model per stage and does not turn the two on
together; this fork's default does.

Fixed: both stages take the model from
`shared_granite_vision_4_model` (`docling/utils/granite_vision_utils.py`),
which loads it once per setting and holds it weakly, so the batch still
frees the GPU before the figure-to-data step. On the showcase paper the
default now peaks at 11.6 GiB and takes 64 to 65 s on the RTX 5080, with the same
captions and tables as the two stages run apart
(`.claude/reference/machines/MACHINES.md`).

With r10 the GPU tiers are three (README, the template, the site): none or
8 GB, 16 GB with the defaults (11.6 GiB, 65 s on the RTX 5080) and 24 GB
with the charts read on this machine. Left: the default's peak and time on
the DGX Spark with r10, and the showcase folders, which are still r9's.

## 4. A chart with a second y axis loses the values read on it

**Bug · open** · found 2026-12-03

A line chart with a left and a right y axis (two series on each) was read
by the figure-to-data step's `agent` method. All 16 values match the
figure, but the values read on the right axis were checked against the left
axis's range (70 to 90): 7 of its 8 (45.5 to 64.9) are "outside the axis
range", confidence 0.55, so they are left out of the table embedded in the
exports and stay only in the figure's `figure-to-data.md`. The eighth
(76.4) passed only because it lies inside the left range. One left-axis
value (67.7), drawn under that axis's lowest tick, was marked the same way.

A recorded chart has one `y` axis (`docling/engines/figure_data/schema.py`),
so the agent wrote both axes into its name and the check
(`docling/engines/figure_data/verify.py`) had one range to test against.

- A fix could let a chart carry a second y axis and each series name the
  axis it is read on, in the schema, the `record_chart` tool and the range
  check. To measure first: how many charts of the sample sets have two y
  axes.
- Found on a paper of another project (private); the figure is not in this
  repository.

## 5. `--only` on a supplement leaves its manuscript without the pairing

**Bug · open** · found 2026-12-03

A supplement added to a folder after its manuscript was converted, then
converted with `amir-batch <folder> -o <out> --only <supplement>.pdf`: the
supplement's `run.json` gets `document_role: "supplement"` and `related`
(its manuscript), but the manuscript's bundle is left as it is, so its
`related` stays empty and nothing in it says a supplement exists. `RUN.md`
says both get `related`; that holds only when the two are converted in one
run.

- A fix could write `related` (and the role attribute of the HTML, if it
  changes) into the skipped bundle of the pair without converting it again,
  and record that in its `run.json`, since the bundle then no longer is
  what one run wrote.
- Until then: convert the manuscript again with the supplement in the
  folder (its figure readings are then read again), or take the pairing
  from the supplement's `run.json`.

## 6. The agent method reads a paper's figures one after another

**Feature · open** · found 2026-12-03

`amir-figdata step --method agent --workers N` reads N bundles at the same
time, but the figures of one bundle one after another. A paper with 22
chart candidates took 775 s of sessions (13 minutes), while the three other
papers of the run (1, 5 and 13 candidates) were done in 33, 161 and 418 s:
the batch waits for its largest paper. A session takes 6 to 11 s for a
figure without data and 11 to 156 s for a chart (3 to 25 tool calls at
effort high). The maintainer expected the Sonnet reading to be faster
(2026-12-03).

- A fix could read several figures of one bundle at the same time: every
  session already holds one figure only and writes into that figure's own
  folder. To settle first: the limit of sessions per login, and what a
  usage limit met by several sessions at once leaves behind (exit 75 and
  the continuation after the reset).
- The `cloud` method makes one call per figure and is the quicker one when
  an API key may be used (`RUN.md`, figure-to-data).

## 7. Name figures and tables by the label the paper prints

**Feature · open** · asked 2026-12-03

A bundle names a figure `#/pictures/4`, `images/picture_005.png` and
`figure-to-data/pictures_4/`, and a table `#/tables/0`: the index in the
document, not "Figure 5" or "Supplementary Table 1". The printed label is
only the start of `caption_text`. Where the layout model cuts one figure
into its panels (a journal page with seven pictures under one caption),
the caption is linked to one of them and the others carry none. The
maintainer asked for a name per paper and per figure and table, so that
bundles handed to another project can be told apart.

Done by hand on 2026-12-03 for five bundles, outside this repository: an
index beside the bundles (one row per figure and table) and a folder of
named copies, without changing a bundle. The scheme:

- `<paper>_<label><n>`, the label as printed: `Fig`, `EDFig` (Extended
  Data), `SuppFig`, `Table`, `EDTable`, `SuppTable`;
- `_part<k>` when several pictures belong to one printed figure, in reading
  order;
- `<paper>_p<page>_pic<index>` or `_tab<index>` where the paper prints no
  label.

A picture or table without a linked caption took the label of the only
figure (or table) caption on its page, else of the nearest one; 18 of 101
items were named that way and 6 by page.

- A fix could write `printed_label`, `part` and how the label was found
  into `figures.jsonl` and `tables.jsonl` at conversion, and take a name
  per paper from an option or a file beside the PDFs. To settle first:
  whether the label becomes part of the bundle's file names or stays a
  field.
