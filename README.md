# extrct_docling · the Amir Engine

A fork of [Docling](https://github.com/docling-project/docling) that turns one PDF into one folder an AI agent (or a tired human) can use: the manuscript as one HTML file, JSONL for chunks, tables and figures, a page viewer, a self-check and a record of how it was made. Docling's own README is [at the end](#docling-upstream).

<!-- extrct-pipeline:start -->
_The pipeline diagram of the latest release is generated here by `scripts/pipeline/render_readme.py`._
<!-- extrct-pipeline:end -->

Blue: **Docling as released** · orange: **Docling patched in this fork** · teal: **added by extrct_docling** (dashed: off by default). Every version's pipeline, its settings and a GPU-based config picker: [the pipeline site](https://sdamirsa.github.io/extrct_docling/) ([source](website/index.html)).

## Quick start

```bash
git clone https://github.com/Sdamirsa/extrct_docling.git && cd extrct_docling
uv sync --frozen --no-group docs --extra standard --extra feat-ocr-rapidocr-onnx --extra models-vlm-inline   # install
uv run amir-batch my-paper.pdf -o out                                   # convert → out/my-paper/
```

Then open `out/my-paper/preview.embedded.html` in a browser (one file, works offline). A folder works too (`amir-batch papers/ -o out`), and so do Word files (turned into a PDF with LibreOffice, then converted like any PDF) and ZIP archives of supplements (the PDF and Word files inside).

Needs [uv](https://docs.astral.sh/uv/) and Python 3.10+. On Linux x86_64 with an NVIDIA GPU, CUDA torch comes from PyPI and plain `uv run` is fine. On the **DGX Spark (Linux aarch64, the tested machine)** CUDA torch is installed by hand after the install command (`uv pip install --reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu130`; that machine runs torch 2.14.0+cu130) and every command runs as **`uv run --no-sync ...`**: a plain `uv run` syncs the environment and puts the locked PyPI torch back. Windows, macOS, `make setup` on aarch64 and the default models: [RUN.md § Install](RUN.md#install).

## Pick a config for your GPU

| Your GPU | Flags for `amir-batch` | Measured peak | 68-page paper |
|---|---|---|---|
| none, or 8 GB | `--picture-description off --no-granite-vision-tables` (no VLM: printed captions, figure types, TableFormer tables) | 1.6 GiB | 55 s |
| 16 GB | `--no-granite-vision-tables` (VLM figure descriptions, TableFormer tables) | 11.5 GiB | 3.5 min |
| 24 GB | none: the defaults (VLM figure descriptions, each table by the model that has its text) | 18.8 GiB | 5.2 min |
| 48 GB+ or unified memory | the defaults + `--figure-data-config configs/figure-to-data/recommended-local.toml` (the numbers behind the charts, read by Gemma 4 26B in Ollama: 16 GB of its own, loaded after the conversion) | 18.8 GiB, then Ollama's | 5.2 min + 52 min |

At any tier, `--figure-data-config configs/figure-to-data/recommended-cloud.toml` reads the charts through a cloud API instead (Claude Sonnet 5.5 through OpenRouter: + 5.0 min and 0.69 USD on this paper; the figures leave the machine). Both configs: [`configs/figure-to-data/`](configs/figure-to-data/README.md). Times: the [showcase](showcase/README.md) paper's `run.json` files and figure-to-data runs, release r7 on an NVIDIA GB10 (DGX Spark, 128 GB unified memory) with another conversion on the same GPU, so upper bounds; CPU-only is untimed. Peaks: GPU memory of the conversion process, measured 2026-10-01/02 on Docling v2.131.0 with the GPU otherwise idle (`.claude/AMIR_STAGE.md`); not tested on discrete 8, 16 or 24 GB cards. The first run downloads Granite-Vision 4.1-4B (about 13 GB on disk).

## What you get per PDF

```
out/
├── pipeline_extrct_docling-<version>.html   how this folder's bundles were made: the steps per release, checks, fixes, figure readings
└── my-paper/
    ├── my-paper.html           the manuscript as ONE HTML file, figures inlined; every block tagged with page + box,
    │                           a JSON manifest for agents; nothing Docling extracted is dropped (headers, logos, figure text marked)
    ├── preview.embedded.html   clickable page viewer, one file (preview.html: the same, linking images/)
    ├── my-paper.md             markdown, figures linked from images/ (my-paper.embedded.md: figures inlined)
    ├── chunks.jsonl            text chunks + headings + pages + self_refs, ready for embeddings
    ├── tables.jsonl            one row per table: caption, markdown, html, cells, the model that made it
    ├── figures.jsonl           one row per figure: caption, figure type, VLM description, noise flag
    ├── nodes.jsonl             every document node with its box;  document.json: the full DoclingDocument
    ├── structure.json          outline (heading levels), each element's role, section and caption links
    ├── run.json                release + git commit, options, models, package versions, timing, errors, quality
    ├── check.json              self-check: every item in the HTML, PDF text recall per page, export fidelity, issues
    ├── provenance.html         every step the PDF went through, in order (Docling / patched / ours / skipped), with model, settings, outcome
    ├── methods.md              a methods paragraph for a paper + software versions, with this run's numbers
    ├── figure-to-data/         only after the figure-to-data step: per chart figure the image, the reading, each run's config
    └── images/                 page renders + figure/table crops
```

Every chunk, table and figure carries a `self_ref` (e.g. `#/texts/12`): `preview.html?ref=%23%2Ftexts%2F12` opens the page with that box highlighted, `my-paper.html#texts-12` the same block in the reading view ([citation hand-off note](docs/hand-off-notes/hand-off-note-for-citation.md)). VLM descriptions read well but can misstate numbers: check the figure before citing a value. File by file: [RUN.md](RUN.md#what-lands-in-dataoutpdf-stem).

## The numbers behind the charts (figure-to-data)

A step of its own after the conversion reads the data out of every chart figure and writes it back at the figure, marked as a model's reading; it never changes a conversion's status. Run it with the conversion (`amir-batch ... --figure-data-config <file>`) or later on any output folder (`amir-figdata step <output folder> --config <file>`).

- **Methods**: `ollama` (a local model, nothing leaves the machine), `cloud` (an OpenAI-compatible API endpoint, OpenRouter by default), `agent` (the Claude Code CLI, one session per figure).
- **The cloud key**: by default the variable `OPENROUTER_API_KEY` (environment or `.env`); [`recommended-cloud.toml`](configs/figure-to-data/recommended-cloud.toml) names `OPENROUTER_API_KEY_GG` (`api_key_env`): put your own variable's name there, or pass `--figure-data-key-env` (`amir-figdata step --api-key-env`).
- **Latest whole-paper measurement**, [round 5](docs/mini-bench/chart-to-data/round-5/README.md) (2026-11-19, the showcase paper, 573 values in its six main figures, cloud at effort high): Sonnet 5.5 378 right, Gemma 4 26B 148. At the recommended effort medium (a check of 2026-11-20): 258 right, 96 % of what it returned, for 0.70 instead of 1.06 USD. No method reads a dense paper completely; each run says what it left unread.
- **Evidence**: [the chart-to-data mini bench](docs/mini-bench/chart-to-data/README.md), rounds 1 to 5 (the agent and Gemini 3.8 Flash last in [round 4](docs/mini-bench/chart-to-data/round-4/README.md)); how to run it: [RUN.md](RUN.md#figure-to-data-the-numbers-behind-the-charts).

## Examples

- **[`showcase/`](showcase/README.md)**: one 68-page paper (Safavi-Naini et al., [arXiv:2409.00084](https://arxiv.org/abs/2409.00084)) in three conversion configs, full output committed, plus the figure-to-data step on the default bundle. Made by release r7 (2026-11-20), so its bundles have no `provenance.html` or `methods.md` (both came in r9). The paper and its outputs are **CC BY-NC-ND 4.0, not MIT** ([`showcase/LICENSE`](showcase/LICENSE)).
- **[`data/test/release-set/`](data/test/release-set/)**: six openly licensed inputs (US public domain and CC BY 4.0 papers, one page as an image only, a Word file), converted with the defaults by every release from r9 on into `conversions/<version>/`; sources, hashes and licence texts in `SOURCES.md`.

## What this fork adds on top of Docling

- **`docling/engines/`, the Amir Engine** (`PdfEngine`), the fork's own code subtree, and the **`amir-batch`** CLI: batch conversion with a summary table, skip-existing and retries, Word and ZIP inputs, supplements paired with their manuscript, and a self-check per bundle (`check.json`; `--check-only` re-checks existing bundles).
- **One folder per PDF made for agents**: a standalone `<stem>.html` that keeps everything Docling extracted (marked, not dropped), JSONL for chunks, tables, figures and nodes, a clickable viewer deep-linkable by `self_ref`, model-written text marked as such in the markdown and the chunks.
- **Structure**: the title as `<h1>`, heading levels from numbering, section names and the PDF's own type, each block's role and section, tables and figures tied to their caption and number, running lines and watermarks kept as furniture or background (`structure.json`); a conversion that lost its structure reports `PARTIAL_SUCCESS`, not `SUCCESS`.
- **Tables by the model that has their text**: TableFormer where the PDF holds the table's text, Granite-Vision 4.1-4B (a VLM) for a table of contents, an image-only table and a page read by OCR, each redoing what the other cuts off or leaves out.
- **Figures**: Granite-Vision 4.1-4B descriptions, BiomedCLIP medical figure types (`ct`, `ecg`, `kaplan_meier`, ...), and a noise filter for journal logos and repeated banners.
- **Text the PDF gets wrong**, repaired against the PDF's own text: words split around ligatures, fonts without a Unicode map (decoded, or the page read by OCR), words docling-parse runs together in tight justified text (temporary); plus upstream bugs patched in place (cross-page merges, diagonal watermarks, `<` inside table cells).
- **The numbers behind the charts**: the figure-to-data step (`amir-figdata`) with a local, a cloud and an agent method.
- **Provenance**: every bundle's `run.json` names the release, commit and options; `provenance.html` and `methods.md` describe the run; each output folder gets `pipeline_extrct_docling-<version>.html`; releases are git tags you can pin.

More: [RUN.md](RUN.md) (CLI reference) · [.claude/HANDOFF.md](.claude/HANDOFF.md) (architecture, defaults, known issues).

## Releases: pin a version

Releases of this fork are git tags named `extrct_docling-v<docling version>-r<n>`: the upstream Docling version the fork is built on, plus `-r<n>`, the fork's revision on that base (`-r2` is the next fork release on the same Docling, a Docling upgrade restarts at `-r1`). Every bundle's `run.json` has an `engine` block with that version and, when run from a git checkout, the exact commit (`git_commit`) and whether tracked files had uncommitted changes (`git_dirty`). Any output can be traced back to the code that produced it.

| Release | Date | Based on | What's in it |
|---|---|---|---|
| [`extrct_docling-v2.131.0-r9`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r9) | 2026-11-25 | Docling v2.131.0 | **docling-parse 7.28, and how each bundle was made.** Docling's PDF parser moves from docling-parse 7.20 to 7.28 (docling-core 2.98 → 2.99): it reads r8's look-alike letters right by itself (r8's letter repair is gone) and splits fewer words ("I mplantation", "L VEF" read whole; on a 352-page supplement document recall 0.974 → 0.991 and tables with low cell recall 76 → 16 of 176). The words it still runs together in tightly justified text are now spaced by the gaps between their glyphs, since r8's second decode does nothing on 7.28: on a JAMA paper the check is clean and recall 0.981 → 0.985; letters never change (`PdfPipelineOptions.repair_parser_text`, temporary). Every bundle has `provenance.html`, a diagram of each step the PDF went through (Docling's, the fork's patches, the engine's) with its model, settings and outcome, and `methods.md`, a methods paragraph for a paper filled from the bundle's own record (`amir-batch --check-only` writes both for existing bundles). A batch run from a worktree records its inputs' paths again. Reconvert the bundles r8 repaired or the check flags first; results: `.claude/reference/quality/2026-11-25-parser-faults-and-upgrade-plan.md` §9. |

<details><summary>Earlier releases (r1–r8)</summary>

| Release | Date | Based on | What's in it |
|---|---|---|---|
| [`extrct_docling-v2.131.0-r8`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r8) | 2026-11-25 | Docling v2.131.0 | **Reconvert papers whose words run together or whose characters read as look-alikes.** Docling's PDF parser (docling-parse 7.20) joins the words of tightly justified text without space characters ("studiesandsmallrandomizedclinicaltrials", JAMA papers: 17 of 416 bundles, 82 pages) and reads some Calibri subsets as look-alikes ("RepoƌtiŶg SuŵŵaƌǇ", "ϴϱϬϬ" for 8500). A temporary repair (`docling/utils/parser_repair.py`, until the parser upgrade) decodes such a page again with tighter word spacing, kept only where that separates the words and splits none, and takes pdfium's reading for the look-alike characters; Greek letters a Symbol font prints from ASCII codes (μm, π) are left as they are. `run.json` → `quality.parser_repair` names the pages; `check.json` → `text_quality` names pages that still show either fault, or glyph numbers of a font without a Unicode map. A PDF made from a Word file named like a PDF of the batch is bundled as `<name>_docx`, and the PDF keeps the plain name (was `_2`). `PdfPipelineOptions(repair_parser_text=False)` turns the repair off. |
| [`extrct_docling-v2.131.0-r7`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r7) | 2026-11-20 | Docling v2.131.0 | **Reconvert for the tables.** Each table goes to the model that has its text: TableFormer (cell text from the PDF) for a table whose box holds PDF text, Granite-Vision for a table of contents, an image-only table and a page read by OCR, and each redoes what the other cuts off or leaves out. Granite-Vision, the only table model before, retyped cells from the image: on 65 trial papers it left printed rows out and misread digits in tables the check passed (177 for 172, 118/1379 for 1178/1379). Measured on single pages: of 18 flagged tables 17 hold 0.95 of their printed words instead of 0, of 80 random flagged ones 68, of 40 that passed 38; the table stage is about 100 times faster. `tables.jsonl` → `structure_model` names the model. The OTSL parser no longer ends a cell at a printed `<` ("p<0.001"). The footnotes of tables and figures are in the markdown and the chunks too, as in the HTML (350 footnotes were in the HTML only). Two recommended configs of the figure-to-data step in `configs/figure-to-data/` (cloud: Sonnet 5.5, effort medium; local: Gemma 4 in Ollama), for `amir-figdata step --config` and `amir-batch --figure-data-config`; the step reads several bundles at a time (`--workers`, each in a process of its own). |
| [`extrct_docling-v2.131.0-r6`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r6) | 2026-11-20 | Docling v2.131.0 | **Reconvert PDFs whose text does not say what the page prints:** a font embedded without a Unicode map leaves its glyph codes in the PDF's text (`6DPSOH VL]H` where the page prints "Sample size"), and r5 converted such pages to unreadable text with status `SUCCESS` (found in 5 of 87 PDFs, 135 pages; one supplement on all of its 57). The conversion now reads the PDF's text through its fonts (`docling/utils/text_layer.py`): glyph numbers of the standard order are decoded exactly, a page that cannot be decoded is read by OCR, and `run.json` → `quality.text_layer` and `check.json` → `text_layer` name the pages. `amir-batch <folder> --only <file.pdf>` converts chosen PDFs of a folder again and leaves the other bundles as they are. Also: the cloud method's read call asks for `medium` reasoning effort (was `high`: a third cheaper and twice as fast, with fewer values from dense charts; `amir-figdata read --effort high` for those); the pre-push scan no longer takes a paper's name for a key. |
| [`extrct_docling-v2.131.0-r5`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r5) | 2026-11-19 | Docling v2.131.0 | **The numbers behind the charts**: `--figure-data ollama|cloud|agent`, a step of its own on finished bundles that reads the data out of every chart figure and writes it back at the figure, marked as read by a model (markdown, HTML, chunks, JSON, the page viewer); `amir-figdata` runs it on any output folder. The model that reads a figure also lists its charts and the rules cut the figure by that list: on 51 figures the cut is right on 37 with the local model and 46 with a cloud model, against 24 by rules alone. `amir-batch` takes **Word files and ZIP archives** of supplements (a `.docx` becomes a PDF through LibreOffice and is converted like any PDF; `run.json` records `source.converted_from`). An embedded figure bitmap is captured with its transparency mask. Evidence: the [chart-to-data mini bench](docs/mini-bench/chart-to-data/README.md), rounds 1 to 5. |
| [`extrct_docling-v2.131.0-r4`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r4) | 2026-11-16 | Docling v2.131.0 | **Reconvert watermarked PDFs:** a diagonal watermark (SSRN "Preprint not peer reviewed", a journal's "ARTICLE IN PRESS") no longer folds each page into one text block (a 20-page paper came out as 5 text items and no headings, status SUCCESS); the watermark is kept as background-layer text. Structure pass (`structure.json`, `structure_version` 1): title is `<h1>`, heading levels from numbering, standard section names and the PDF's own type (`<h2>`..`<h6>`, markdown `##`/`###`, chunk heading paths), `data-role` / `data-section-ref` on every block, tables and figures tied to their caption and number (`data-number`, `data-caption-ref`, `data-for`, first mention), a line repeated in the page margin becomes a page header/footer instead of a heading, caption-like headings (`Table S11. …`, `Algorithm 1 …`) become captions. `run.json` adds `quality` (label counts, warnings with stable codes; a blocking one — `few_text_blocks`, `no_body_text` — sets `PARTIAL_SUCCESS`), `document_role` and `related`; `amir-batch` pairs a supplement with its manuscript by file name or `--supplement`. Figure-to-data v1 (`--figure-data`, `amir-figdata`; off by default). Labels of some items differ from r3 bundles (title, captions, furniture): locators made against an r3 bundle of the same PDF may not hold |
| [`extrct_docling-v2.131.0-r3`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r3) | 2026-11-04 | Docling v2.131.0 | Bundle self-check (`check.json`: every item in the HTML, PDF text-layer recall per page, export fidelity vs `document.json`, ligature splits, degenerate tables, empty chunks; `--check-only` re-checks existing bundles); `amir-batch` skips complete bundles (same file, release and options), retries engine exceptions, exits 1 / 3 / 0 for failures / check issues / clean, builds one engine per batch and suffixes colliding folder names; VLM captions no longer end in `<\|end_of_text\|>`; markdown and chunks mark VLM descriptions and carry a table's printed PDF text when the table model dropped words; heading-only chunks dropped; crops and noise flags matched by `self_ref`; table PDF-text recall read from the right region on cropped or rotated pages; Granite-Vision truncation logged; failed export steps recorded in `run.json` (written last, `complete: true`) instead of aborting the bundle; HTML manifest built from this run's files; `picture_area_threshold` 0.03 (was 0.05); `run.json` adds `engine.release`, `source.binary_hash`, torch CUDA build; a Granite-Vision table whose generation loops (budget hit) or whose grid is degenerate is redone by TableFormer matched to the PDF text cells (`tableformer_fallback`, default on) |
| [`extrct_docling-v2.131.0-r2`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r2) | 2026-11-03 | Docling v2.131.0 | The HTML also keeps captions and footnotes of code blocks (a boxed prompt Docling reads as code loses its "Table SI.x" caption in Docling's HTML) and any other child of a text item; `html_written_by` in the manifest names the release that wrote the HTML when it differs from the one that converted the PDF (`rebuild_document_html`) |
| [`extrct_docling-v2.131.0-r1`](https://github.com/Sdamirsa/extrct_docling/tree/extrct_docling-v2.131.0-r1) | 2026-11-03 | Docling v2.131.0 | First release: everything listed above, plus a cap on Granite-Vision table generation (it used the tokenizer's unset ~1e30 `model_max_length`, so a boxed prompt laid out like a table generated for over an hour) and, for a table whose model-typed cells miss words printed in its box, that box's PDF text in the HTML |

</details>

Pin it from another project:

```bash
# as a git submodule
git submodule add https://github.com/Sdamirsa/extrct_docling.git vendor/extrct_docling
git -C vendor/extrct_docling checkout extrct_docling-v2.131.0-r9

# or as a dependency (uv.lock then records the resolved commit)
uv add "docling-slim[standard,feat-ocr-rapidocr-onnx,models-vlm-inline] @ git+https://github.com/Sdamirsa/extrct_docling@extrct_docling-v2.131.0-r9"
```

In code, `docling.engines.ENGINE_VERSION` gives the release (`"2.131.0-r9"`).

## Licence and how to cite

The code is under the MIT licence, as Docling's ([`LICENSE`](LICENSE)); the models have their own licences (see their packages). The showcase paper and its conversions are CC BY-NC-ND 4.0 ([`showcase/LICENSE`](showcase/LICENSE)); the release set's inputs keep their own licences, quoted in `data/test/release-set/SOURCES.md`.

To cite a conversion, name the release and commit its `run.json` records under `engine` (the tag links above), and cite Docling (the Docling Technical Report, arXiv:2408.09869; BibTeX in [Docling's README](#docling-upstream) under References). Each bundle's `methods.md` holds a methods paragraph with that run's versions, models and numbers.

---

<a id="docling-upstream"></a>

<p align="center">
  <a href="https://github.com/docling-project/docling">
    <img loading="lazy" alt="Docling" src="https://github.com/docling-project/docling/raw/main/docs/assets/docling_processing.png" width="100%"/>
  </a>
</p>

<details><summary><b>Docling (upstream) README</b></summary>

# Docling (upstream)

<p align="center">
  <a href="https://trendshift.io/repositories/17240" target="_blank"><img src="https://trendshift.io/api/badge/repositories/17240" alt="DS4SD%2Fdocling | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</p>

[![arXiv](https://img.shields.io/badge/arXiv-2408.09869-b31b1b.svg)](https://arxiv.org/abs/2408.09869)
[![Docs](https://img.shields.io/badge/docs-live-brightgreen)](https://docling-project.github.io/docling/)
[![PyPI version](https://img.shields.io/pypi/v/docling)](https://pypi.org/project/docling/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/docling)](https://pypi.org/project/docling/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Pydantic v2](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/pydantic/pydantic/main/docs/badge/v2.json)](https://pydantic.dev)
[![prek](https://img.shields.io/badge/prek-enabled-brightgreen)](https://pypi.org/project/prek/)
[![License MIT](https://img.shields.io/github/license/docling-project/docling)](https://opensource.org/licenses/MIT)
[![PyPI Downloads](https://static.pepy.tech/badge/docling/month)](https://pepy.tech/projects/docling)
[![Docling Actor](https://apify.com/actor-badge?actor=vancura/docling&fpr=docling)](https://apify.com/vancura/docling)
[![Chat with Dosu](https://dosu.dev/dosu-chat-badge.svg)](https://app.dosu.dev/097760a8-135e-4789-8234-90c8837d7f1c/ask?utm_source=github)
[![Discord](https://img.shields.io/discord/1399788921306746971?color=6A7EC2&logo=discord&logoColor=ffffff)](https://docling.ai/discord)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/10101/badge)](https://www.bestpractices.dev/projects/10101)
[![LF AI & Data](https://img.shields.io/badge/LF%20AI%20%26%20Data-003778?logo=linuxfoundation&logoColor=fff&color=0094ff&labelColor=003778)](https://lfaidata.foundation/projects/)

## What is Docling ?

Docling simplifies document processing by parsing diverse formats — including advanced PDF understanding — and providing seamless integrations with the generative AI ecosystem.

## Features

- 🗂️ Parsing of [multiple document formats][supported_formats] including PDF, DOCX, PPTX, XLSX, HTML, EPUB, Apple Pages, WAV, MP3, WebVTT, Box Notes, email formats (EML, MSG), images (PNG, TIFF, JPEG, ...), LaTeX, DocLang, plain text, and more
- 📑 Advanced PDF understanding incl. page layout, reading order, table structure, code, formulas, image classification, and more
- 🧬 A unified, expressive [DoclingDocument][docling_document] representation format
- ↪️ Various [export formats][supported_formats] and options, including Markdown, HTML, WebVTT, DocLang, [DocTags](https://arxiv.org/abs/2503.11576) and lossless JSON
- 📜 Support for several application-specific XML schemas including [DocLang](https://doclang.ai), [USPTO](https://www.uspto.gov/patents) patents, [JATS](https://jats.nlm.nih.gov/) articles, and [XBRL](https://www.xbrl.org/) financial reports.
- 🔒 Local execution capabilities for sensitive data and air-gapped environments
- 🤖 Plug-and-play [integrations][integrations] incl. LangChain, LlamaIndex, Crew AI & Haystack for agentic AI
- 🔍 Extensive OCR support for scanned PDFs and images
- 👓 Support for several Visual Language Models, such as ([GraniteDocling](https://huggingface.co/ibm-granite/granite-docling-258M))
- 🎙️ Audio support with Automatic Speech Recognition (ASR) models
- 🔌 Connect to any agent using the [MCP server](https://docling-project.github.io/docling/usage/mcp/)
- 🌐 Run Docling as a service with the [API server](https://docling-project.github.io/docling/usage/api_server/) (docling-serve)
- 💻 Simple and convenient CLI

### What's new

- 🎬 Parsing of video files (MP4, AVI, MOV, MKV, and WebM) with an ASR transcript and representative keyframes
- 📄 Parsing of ODF (OpenDocument Format) files for text documents (`.odt`), spreadsheets (`.ods`), and presentations (`.odp`)
- 💼 Parsing of XBRL (eXtensible Business Reporting Language) documents for financial reports
- 📧 Parsing of email files (`.eml`, `.msg`)
- 📚 Parsing of EPUB (Electronic Publication) files for e-books
- 🍎 Parsing of Apple Pages (`.pages`) documents and Keynote (`.key`) presentations
- 📝 Parsing of plain-text files (`.txt`, `.text`) and Markdown supersets (`.qmd`, `.Rmd`)
- 📊 Chart understanding (Barchart, Piechart, LinePlot): convert them into tables or code and add detailed descriptions

### Coming soon

- 📝 Metadata extraction, including title, authors, references & language
- 📝 Complex chemistry understanding (Molecular structures)

## Quickstart

### 1. Install

```bash
pip install docling
```

> **Note:** Python 3.9 support was dropped in docling version 2.70.0. Please use Python 3.10 or higher.

Works on macOS, Linux and Windows environments for both x86_64 and arm64 architectures.

More [detailed installation instructions](https://docling-project.github.io/docling/getting_started/installation/) are available in the docs.

## 2. Convert a document (CLI)

```bash
docling https://arxiv.org/pdf/2206.01062
```

This generates a .md file in the current directory containing structured document content.

You can also use 🥚[GraniteDocling](https://huggingface.co/ibm-granite/granite-docling-258M) and other VLMs via Docling CLI:

```bash
docling --pipeline vlm --vlm-model granite_docling https://arxiv.org/pdf/2206.01062
```

## 3. Python usage (recommended)

```python
from docling.document_converter import DocumentConverter

source = "https://arxiv.org/pdf/2408.09869"  # a document via a local path or URL
converter = DocumentConverter()
result = converter.convert(source)
print(result.document.export_to_markdown())  # output: "## Docling Technical Report[...]"
```

More advanced [usage](https://docling-project.github.io/docling/usage/) and [configuration](https://docling-project.github.io/docling/getting_started/installation/) options.

## Documentation

Check out Docling's [documentation](https://docling-project.github.io/docling/) for details on
installation, usage, concepts, recipes, extensions, and more.

## Examples

Go hands-on with our [examples](https://docling-project.github.io/docling/examples/),
demonstrating how to address different application use cases with Docling.

## Integrations

To further accelerate your AI application development, check out Docling's native
[integrations](https://docling-project.github.io/docling/integrations/) with popular frameworks
and tools.

## Get help and support

Please feel free to connect with us using the [discussion section](https://github.com/docling-project/docling/discussions).

## Technical report

For more details on Docling's inner workings, check out the [Docling Technical Report](https://arxiv.org/abs/2408.09869).

## Contributing

Please read [Contributing to Docling](https://github.com/docling-project/docling/blob/main/CONTRIBUTING.md) for details.

## References

If you use Docling in your projects, please consider citing the following:

```bib
@techreport{Docling,
  author = {Deep Search Team},
  month = {8},
  title = {Docling Technical Report},
  url = {https://arxiv.org/abs/2408.09869},
  eprint = {2408.09869},
  doi = {10.48550/arXiv.2408.09869},
  version = {1.0.0},
  year = {2024}
}
```

## License

The Docling codebase is under MIT license.
For individual model usage, please refer to the model licenses found in the original packages.

## LF AI & Data

Docling is hosted as a project in the [LF AI & Data Foundation](https://lfaidata.foundation/projects/).

### IBM ❤️ Open Source AI

The project was started by the AI for knowledge team at IBM Research Zurich.

[supported_formats]: https://docling-project.github.io/docling/usage/supported_formats/
[docling_document]: https://docling-project.github.io/docling/concepts/docling_document/
[integrations]: https://docling-project.github.io/docling/integrations/
[extraction]: https://docling-project.github.io/docling/_generated/examples/extraction/

</details>
