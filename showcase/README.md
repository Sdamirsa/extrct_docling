# Showcase: one paper, three conversion configs, and the figure-to-data step

Same input, three `amir-batch` configurations, full output committed for each;
then the figure-to-data step on the default bundle with the recommended cloud
config. Pick the folder that matches your hardware and open its
`preview.embedded.html`; the pipeline site shows the default viewer and the
figure-to-data viewer directly.

**Input:** [`Public-test-manuscript.pdf`](Public-test-manuscript.pdf):
*Vision-Language and Large Language Model Performance in Gastroenterology*
(the authors' manuscript of the arXiv preprint, 67 pages, 15 figures, 16
tables), Safavi-Naini et al., [arXiv:2409.00084](https://arxiv.org/abs/2409.00084);
published in *npj Digital Medicine* 8, 797 (2025),
[doi:10.1038/s41746-025-02174-0](https://doi.org/10.1038/s41746-025-02174-0).
This copy holds no one's email address: page 2 of the manuscript (the
author-details table) is left out, and the two correspondence addresses on
pages 1 and 34 (now 33) are removed from the text. Nothing else changed.

**License:** the paper and all output folders are **CC BY-NC-ND 4.0**
(© The Author(s)), not the repository's MIT license; see [`LICENSE`](LICENSE).

## ⚡ Which one should I look at?

| Folder | Command | Figures | Tables | GPU | Time* |
|---|---|---|---|---|---|
| [`fast/`](fast/Public-test-manuscript/) | `amir-batch paper.pdf --picture-description off --no-granite-vision-tables` | caption + figure type | TableFormer | not required (peak 1.6 GiB) | **53 s** |
| [`figures-vlm/`](figures-vlm/Public-test-manuscript/) | `amir-batch paper.pdf --no-granite-vision-tables` | + VLM description | TableFormer | ≥ 16 GB (peak 11.5 GiB) | **2.2 min** |
| [`default/`](default/Public-test-manuscript/) | `amir-batch paper.pdf` | + VLM description | each table by the model that has its text | ≥ 24 GB (peak 18.8 GiB) | **3.1 min** |
| [`figure-to-data/cloud/`](figure-to-data/cloud/Public-test-manuscript/) | `default/` + `amir-figdata step <bundle> --config configs/figure-to-data/recommended-cloud.toml` | + the numbers behind the charts, read by Claude Sonnet 5.5 | as `default/` | as `default/` | + **4.0 min**, 0.72 USD |

\*The runs that produced these folders: NVIDIA GB10 (DGX Spark), release
`extrct_docling-v2.131.0-r9` (Docling v2.131.0), from a clean checkout of
the tag, 2026-11-29, nothing else on the GPU. Time = the `amir-batch`
duration (conversion + figure typing + all outputs) as `run.json` records
it (`timing.duration_seconds`: 53, 132 and 183 s), or the duration of the
figure-to-data step from prepare to embed (`run.json` →
`figure_to_data.seconds`: 243 s). The peaks are the GPU memory of the
conversion process, measured on 2026-10-01/02 on Docling v2.131.0 before
the fork's first release (`.claude/AMIR_STAGE.md`), and not measured again
since.

The conversion calls no external API: it runs locally. Its only VLM is
[Granite-Vision 4.1-4B](https://huggingface.co/ibm-granite/granite-vision-4.1-4b)
(HF `transformers`; vLLM is used instead when installed). The figure-to-data
step with the cloud config sends the chart images to OpenRouter. The local
config (Gemma 4 26B in Ollama, `configs/figure-to-data/recommended-local.toml`)
has no folder here yet.

## 🔍 What actually changes between configs

**Same in all three conversions:** 67 pages · 15 figures · 16 tables · 0
errors · the same `document.json` items and `self_ref` IDs, the same viewer,
the same figure types. Chunks: 124 (`fast`), 135 (`figures-vlm`), 134
(`default`): VLM descriptions add text to figure chunks.

**Figures:** `fast` gives you the printed caption and a figure type from
BiomedCLIP (`figures.jsonl[*].figure_type`: `bar_chart`, `flow_diagram`,
`heatmap`, ... plus medical types like `ct` or `ecg`). The VLM configs add a
paragraph in `figures.jsonl[*].vlm_caption`. Use VLM descriptions for search
and context: they read well but can misstate numbers, so check the figure
itself before citing a value.

Figure types are right for 13 of 15 figures here (counting `forest_plot` for
Figure 3, a mix of bar charts and dot plots). The two misses are line charts:
Figure 6 → `kaplan_meier` (confidence 0.49) and Figure 7 → `box_plot`
(0.66). Low confidence is the hint to double-check. The type is kept out of
the markdown and chunk text on purpose; join on `self_ref` to
`figures.jsonl` when you need it.

**Tables:** since r7 a table whose box holds the PDF's text is made by
TableFormer in every config, which fills its cells from that text; `default`
gives Granite-Vision the tables the PDF has no text for. Here that is one:
a heatmap of a confusion matrix printed as an image. The other 15 grids are
the same in all three folders. `tables.jsonl[*].structure_model` says which
model made each one. Rows below are numbered by their place in
`tables.jsonl`.

| Table | Truth | TableFormer (all three) | Granite-Vision (`default`) |
|---|---|---|---|
| 2 (wide, 11 cols) | 8 × 11 | ✅ 8 × 11 | ❌ 14 × 10 (r3 to r6) |
| 13 (temperature) | 8 × 3 | ❌ 7 × 3 | ✅ 8 × 3 (r3 to r6) |
| 14 (heatmap of a confusion matrix, an image) | ~10 × 8 | ❌ 11 × 8 (`fast`, `figures-vlm`) | ❌ 12 × 8 (`default`, r7 and r9) |
| 16 (sparse, many empty cols) | ~9 cols | ❌ 15 × 6 | ❌ |

Why TableFormer for tables with text: Granite-Vision retypes every cell from
the image. On 65 trial papers and supplements it left printed rows out and
misread digits in tables the self-check passed (177 for 172, 118/1379 for
1178/1379); on single pages of those papers 68 of 80 tables the check flagged
held 0.95 of their printed words with the routing, none without
(`.claude/reference/quality/2026-11-20-r5-bundles-tables-and-text.md`).

## 📈 The figure-to-data step

`figure-to-data/cloud/` is `default/` with the step run on it: for every
chart, the values it shows, written at the figure in the HTML, the markdown,
the chunks, `document.json` and the viewer (a `data` tag on the figure),
each with the note that these are a model's readings, not the authors'
numbers. The full reading of a figure is in
`figure-to-data/<figure>/figure-to-data.md`, with what the model was given.

| | Chart candidates | Read | No data | Not read | Values | Time | Cost |
|---|---|---|---|---|---|---|---|
| cloud: Claude Sonnet 5.5 through OpenRouter, effort medium | 12 | 11 | 1 | 0 | 530 | 4.0 min | 0.72 USD |

The one "no data" is a strip of per-question results coloured like a
heatmap, which the model judged not to be a chart with values.

Measured on this paper against a hand-made truth of its six main figures
(573 values, the chart-to-data mini bench, `docs/mini-bench/chart-to-data/`,
round 5 and a check run of 2026-11-20, on the r7 bundle): the cloud config
returned 258 of them within 5 % of the axis at effort medium (378 at high,
which costs half as much again), the local one 148 (it returns more values,
and far fewer of them are right); of the values the cloud model returned at
medium, 96 % were right. Unlabelled values of dense charts are what medium
leaves out. Both configs are in
[`../configs/figure-to-data/`](../configs/figure-to-data/README.md).

## 📦 Inside each folder

```
Public-test-manuscript/
├── preview.embedded.html   👀 viewer, one file (download → open in a browser)
├── preview.html            👀 same viewer, needs images/ next to it
├── *.md / *.embedded.md    📝 markdown (linked / inlined images)
├── *.html                  📄 standalone manuscript HTML, keeps everything Docling extracted
├── chunks.jsonl            🤖 text chunks with headings, pages, self_refs
├── tables.jsonl            🤖 one row per table, with the model that made it
├── figures.jsonl           🤖 one row per figure: figure_type (+ vlm_caption, + chart_data)
├── nodes.jsonl             🤖 every node with bbox
├── document.json           🤖 full DoclingDocument
├── structure.json          🤖 sections, roles, numbered tables and figures
├── run.json                🧾 engine release + commit, exact options, models, package versions, timing
├── provenance.html         🧾 the steps this bundle went through, with their settings and models
├── methods.md              🧾 a methods paragraph for a paper that used this bundle
├── check.json              ✅ self-check of the bundle (see below)
├── figure-to-data/         📈 figure-to-data folder only: one folder per chart, the run records
└── images/                 🖼️ page renders + crops
```

GitHub shows `.html` as source: download the file (or clone) and open it locally.

`check.json` is the bundle's self-check, and every folder passes (`ok: true`,
no issues): every one of the 2,047 items the HTML should tag is tagged once,
PDF text-layer recall is 0.998 for the document and at least 0.948 on each
page with enough text to check (60 pages; lowest: page 29), the markdown
keeps 100 % of the text and the chunks 99.95 %, no ligature splits, no empty
chunks, no degenerate table, no table whose cells miss printed words.

## 🧾 Versions

All folders were made on 2026-11-29 from release
`extrct_docling-v2.131.0-r9` (Docling v2.131.0, with BiomedCLIP figure
typing), on a clean checkout of the tag (`git_dirty: false`), from the
trimmed paper above. Each `run.json` has the engine release, the git commit
and the exact package versions. Reproduce any folder with the command in the
table above plus `-o <dir>`.

Each folder also has its pipeline page,
`pipeline_extrct_docling-2.131.0-r9.html`: the release's pipeline with the
settings against its defaults, the checks and, in `figure-to-data/cloud/`,
the figure reading per route ([RUN.md § The pipeline page of an output
folder](../RUN.md#the-pipeline-page-of-an-output-folder)). r9 writes no such
page; these are drawn by the code after r9 (commit 4a472d16), which reads
the bundles and changes none of them.
