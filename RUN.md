# Running `amir-batch`

How to convert PDFs through `PdfEngine` (the Amir Engine), and what happens
to PDFs that were already processed. Local working sets live in `data/`
(git-ignored except `data/README.md` and `data/test/`); without `-o` the
bundles go to `data/out/`.

The commands below are written `uv run ...`. Where CUDA torch was installed
by hand (the DGX Spark and other Linux aarch64 machines, Windows; see
[Install](#install)) write `uv run --no-sync ...` instead: a plain `uv run`
syncs the environment to `uv.lock` and puts the PyPI torch back.

## TL;DR — the command you need right now

The working set is `data/aca-papers/` (18 papers and 5 supplements); its
bundles go to `data/aca-papers_out/`. The two trial sets
(`nirct_validation22`, `nirct_remaining127`) and their bundles left this
checkout on 2026-11-30; everything older (earlier sample sets and their
outputs) is under `data/archived/`. Run `ls data` for what is there now.

```bash
uv run --no-sync amir-batch data/aca-papers -o data/aca-papers_out \
    --supplement "PULSE Supplementary.pdf=Wang_et_al_2026_A_knowledge_enhanced_domain_aware_large_language.pdf"
```

The numbers behind the charts are a step after it, with one of the two recommended step configs
(`configs/figure-to-data/README.md`): `uv run --no-sync amir-figdata step data/aca-papers_out --config
configs/figure-to-data/recommended-cloud.toml` (Claude Sonnet 5.5 through OpenRouter, five bundles at a
time) or `recommended-local.toml` (Gemma 4 in Ollama); `amir-batch ... --figure-data-config <file>` does
both in one command.

Four supplements are paired with their manuscript by file name
(`AMIE-Mx Supplementary.pdf` ↔ `AMIE-Mx.pdf`); `--supplement` names the fifth,
whose name shares nothing with its manuscript's. Run it from a clean checkout
of the release tag so every `run.json` records the release with
`git_dirty: false`.

**`amir-batch` skips finished bundles by default.** A PDF is skipped when
`<output>/<stem>/run.json` says the conversion completed (`complete: true`,
status SUCCESS or PARTIAL_SUCCESS, no step errors) for the same file
(`source.binary_hash`, else name and size) with the same engine release and
the same options; the row shows `SKIPPED` with the saved `check.json`
summary. Anything else is converted again and the reason printed
(`reconverting <stem>: engine version differs (2.131.0-r3 -> 2.131.0-r4)`,
`options differ (make_html_preview)`, `previous run had errors`, ...). So a
new release reconverts every older bundle it is pointed at, on purpose, and
the simple command is also the right one:

```bash
uv run amir-batch data/papers -o data/papers_out                     # converts only what is new
uv run amir-batch data/papers -o data/papers_out --no-skip-existing  # redo everything
uv run amir-batch data/papers -o data/papers_out --check-only        # re-check existing bundles, no conversion
```

Bundles written before `-r3` have no `complete` field, so they are converted
once more and then skipped from then on.

A PDF whose engine raised is retried once (`--retries N` to change). Ctrl-C
stops the batch, prints the rows done so far and exits 130; the interrupted
bundle has no `complete: true`, so the next run redoes it.

## Install

```bash
git clone https://github.com/Sdamirsa/extrct_docling.git && cd extrct_docling
uv sync --frozen --no-group docs --extra standard --extra feat-ocr-rapidocr-onnx --extra models-vlm-inline
```

The same install command everywhere; only the PyTorch step differs. Needs
[uv](https://docs.astral.sh/uv/) and Python 3.10+.

| Platform | After the install command | Run with |
|---|---|---|
| **Linux x86_64** + NVIDIA, a tested machine (Ubuntu 26.04, RTX 5080, torch 2.14.0+cu130 from `uv.lock`) | nothing: CUDA torch comes from PyPI | `uv run ...` |
| **DGX Spark / Jetson (Linux aarch64)**, a tested machine (the DGX Spark) | CUDA torch by hand: `uv pip install --reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu130` (the DGX Spark runs torch 2.14.0+cu130). Do **not** use `--all-extras` / `make setup`: there is no `onnxruntime-gpu` wheel for aarch64 | **`uv run --no-sync ...`**; a plain `uv run`, `uv sync` or `make check` puts the locked PyPI torch back. Package upgrades go in with `uv pip install <name>==<version>` |
| **Windows 10/11** + NVIDIA | `uv pip install --reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu128` (PyPI torch on Windows is CPU-only) | **`uv run --no-sync ...`**, which stops uv from swapping the CUDA build back to the CPU one |
| macOS (Apple Silicon) | nothing | `uv run ...`; runs on MPS/CPU, the default VLM config is slow, prefer the fast config |

Check the GPU is visible: `uv run --no-sync python -c "import torch; print(torch.cuda.is_available())"`.
Paths work with either slash style (`out\my-paper` on Windows is fine); all
outputs are UTF-8 and use `/` in their internal links, so a bundle made on
Linux opens on Windows and vice versa.

### Hardware

| Config | Command | GPU | 67-page paper |
|---|---|---|---|
| **Default**: VLM figure descriptions; each table by the model that has its text (TableFormer, Granite-Vision VLM for tables without PDF text) | `amir-batch paper.pdf` | **≥ 16 GB** (measured peak **11.6 GiB**) | 65 s |
| TableFormer for every table: VLM figure descriptions, no Granite-Vision tables | `amir-batch paper.pdf --no-granite-vision-tables` | **≥ 16 GB** (measured peak 11.6 GiB) | 66 s |
| Fast: no VLM | `amir-batch paper.pdf --picture-description off --no-granite-vision-tables` | not required (peak 1.7 GiB when a GPU is present; CPU-only is slower, untimed) | 54 s |

Times: `run.json` → `timing.duration_seconds` of the showcase paper on an
NVIDIA GeForce RTX 5080 (16 GB, Ubuntu 26.04 x86_64), HF `transformers`
backend, BiomedCLIP figure typing on, nothing else on the GPU: release r10
on 2026-12-03 (the TableFormer row on 2026-12-02, on the commit before the
one that loads Granite-Vision once). Peaks: the whole GPU's memory sampled
with `nvidia-smi` during the same runs
([the two machines](.claude/reference/machines/MACHINES.md)). On an NVIDIA
GB10 (DGX Spark) release r9 took 183, 132 and 53 s for the three rows
([showcase](showcase/README.md)). Up to r9 the default loaded Granite-Vision
twice, peaked at 18.8 GiB and needed 24 GB; since r10 tables and picture
descriptions share one copy. The first run downloads the Granite-Vision
4.1-4B weights (about 13 GB on disk). The figure-to-data step with the local
config needs a GPU with 16 GB for Gemma 4 26B in Ollama, loaded after the
conversion models are released (so far run on the DGX Spark only). The three tiers
with their exact commands:
[README § Pick a config for your GPU](README.md#pick-a-config-for-your-gpu).

### The default config (what `amir-batch` does without flags)

| Stage | Model | Why |
|---|---|---|
| Layout + reading order | Docling **Heron** layout model | upstream default, fast |
| Tables | **TableFormer** (cell text from the PDF) for a table whose box holds PDF text; **Granite-Vision 4.1-4B** (VLM, same weights as figures) for a table of contents, an image-only table and a page read by OCR; each one redoes what the other cuts off or leaves out | Granite-Vision retypes cells from the image: on trial tables it left rows out and misread digits; routed, 0.95 of the printed words in 17 of 18 flagged tables instead of 0 (r7) |
| Figure descriptions | **Granite-Vision 4.1-4B** (VLM) | one paragraph per figure → `figures.jsonl[*].vlm_caption` |
| Figure type | **BiomedCLIP** (zero-shot, PubMed-trained) | `ct`, `angiography`, `ecg`, `kaplan_meier`, `bar_chart`, ... → `figures.jsonl[*].figure_type` (83.5 % on a 97-figure medical sample vs 16.5 % for Docling's generic classifier) |
| Noise filter | Docling generic picture classifier + bbox-repeat heuristic | tags + strips logos / badges / QR codes / repeated banners ("noise"); its generic label is *not* a figure type |
| Chunking | Docling `HybridChunker`, MiniLM tokenizer, 512 tokens | ready for embeddings / RAG |

VLM runtime: HF `transformers` by default; if
[vLLM](https://github.com/vllm-project/vllm) is installed it is picked up
automatically (`picture_description_engine="vllm"` to force). The conversion
makes no LLM API calls: everything runs locally. The outputs are shaped so
*your* LLM can read them (chunks, tables, figures as JSONL).


## Which files of the input are processed

From `docling/engines/cli.py` (`_collect_sources`) and
`docling/engines/sources.py`:

- A **directory** argument is scanned **non-recursively** for PDF, Word
  (`.docx`) and ZIP files, the suffix in any case. Subfolders,
  extension-less files and every other kind (a `.csv` index, say) are
  invisible to it.
- A **file** argument is taken when it has one of those three suffixes;
  anything else is skipped with a yellow console warning, not an error.
- A **Word file** is turned into a PDF first, with LibreOffice through
  Docling's own helper (a throwaway profile, macros off, a timeout), and
  then converted like any PDF: its bundle has pages, boxes, the page
  viewer, the checks and figure data. Without LibreOffice the file gets an
  `EXCEPTION` row and the batch exits 1.
- A **ZIP archive** stands for the PDF and Word files inside it. Each
  becomes a bundle named `<archive>__<file>`; the files of
  `12345_supplements.zip` are paired with `12345.pdf` as its supplements.
- What was made or taken out is kept under `<output>/_converted/`, so the
  checks and the figure-to-data step find the PDF again and an unchanged
  source is not converted twice. `run.json` records where a bundle's PDF
  came from under `source.converted_from` (file name, size, hash, the
  archive, the converter).
- The final list is deduplicated and sorted by resolved path: the order is
  deterministic, not input order.
- Output folder names are the sanitized stem; two PDFs of a batch that map to
  the same name (`Smith 2020.pdf` and `Smith_2020.pdf`, or `main.pdf` in two
  input folders) get `_2`, `_3`, ... suffixes, logged at run time. A PDF
  made from a Word file named like a PDF of the batch (a trial gave
  `x_supplement1.docx` and `x_supplement1.pdf`) is `x_supplement1_docx`, and
  the PDF keeps the plain name (since r8).

## Full command reference

```bash
uv run amir-batch <pdf-or-dir> [<pdf-or-dir> ...] [OPTIONS]
```

| Option | Default | What it does |
|---|---|---|
| `-o, --output-dir` | `data/out` | Root output directory; one subfolder per PDF stem. |
| `-c, --compare / --no-compare` | off | Runs standard vs. full-page-VLM A/B per PDF (writes `standard/`, `full_page_vlm/`, `comparison.md` instead of the normal bundle). |
| `--preview / --no-preview` | on | Renders the clickable HTML bbox viewer (`preview.html`). |
| `--vlm-preset` | `granite_docling` | Full-page VLM preset, only used with `--compare`. |
| `--images-scale` | `1.5` | Scale factor for rendered page/crop images (rendering only — does not affect layout or `self_ref` assignment). |
| `--granite-vision-tables / --no-granite-vision-tables` | **on** | On: each table goes to the model that has its text (r7): TableFormer for a table whose box holds PDF text, Granite-Vision VLM (4.1-4b) for a table of contents, an image-only table and a page read by OCR; `tables.jsonl` → `structure_model` names it. Off: plain TableFormer for every table. With it on, a table whose generation hits the token budget or whose grid is degenerate is redone by TableFormer (logged as `structure taken from TableFormer`). |
| `--picture-description` | `granite_vision_4b` | VLM preset for figure captions. Other values: `granite_vision`, `smolvlm`, `pixtral`, `qwen25_vl_3b`, or `off`. |
| `--figure-types / --no-figure-types` | **on** | Types every figure with BiomedCLIP (`ct`, `angiography`, `ecg`, `ultrasound`, `kaplan_meier`, `bar_chart`, ...) → `figures.jsonl[*].figure_type`. Runs in every config, VLM or not; ~0.8 GB GPU, ~15 ms per figure. Needs the `models-vlm-inline` extra (open-clip-torch). |
| `--picture-area-threshold` | `0.03` | Smallest picture (fraction of the page area) that gets a VLM caption. Docling's default of 0.05 left real charts at 4-5 % of the page uncaptioned. |
| `--skip-existing / --no-skip-existing` | **on** | Skip a PDF whose bundle is complete and error-free for the same file (binary hash, else name + size), engine release and options; otherwise reconvert and print why. |
| `--retries` | `1` | Rerun a PDF that many more times when the engine raises, before marking it `EXCEPTION`. |
| `--only FILE.pdf` | none | Convert only the PDFs with these file names (repeatable) and leave the other bundles as they are, whatever release wrote them; the whole input is still read, so a supplement keeps its manuscript. |
| `--check-only` | off | Run the bundle self-check on existing bundles (writes `check.json`, rewrites `provenance.html` and `methods.md`, and the folder's pipeline page), no conversion. |
| `--pair-supplements / --no-pair-supplements` | **on** | A PDF named like another of the batch plus `Supplementary` (`supplement`, `supp`, `SI`, `appendix`, an optional number) is recorded as that manuscript's supplement: `run.json` of both gets `related` (role, file name, size, hash, bundle folder), the supplement `document_role: "supplement"`, and every element of its HTML `data-document-role`. |
| `--supplement SUPP.pdf=MANUSCRIPT.pdf` | none | Pair two PDFs of the batch whose names do not say so (repeatable); recorded with `pairing: "explicit"`. |
| `--figure-data` | `off` | Adds the figure-to-data step on the finished bundles: `ollama` (a local model, nothing leaves the machine), `cloud` (a cloud model's API endpoint: a short call that lists the charts, then one call per figure) or `agent` (one agent session per figure). See [Figure-to-data](#figure-to-data-the-numbers-behind-the-charts). |
| `--figure-data-model` | the backend's own | `gemma4:26b-a4b-it-qat` on Ollama, `anthropic/claude-sonnet-5.5` on the cloud endpoint (OpenRouter's name), `claude-sonnet-5-5` for the agent. |
| `--figure-data-backend` | the method's own | Where the model runs. `cloud`: `openai-compatible` (an API endpoint). `agent`: `claude-cli` (the Claude Code CLI with its own login) or `ollama` (the agent on a local model). |
| `--figure-data-base-url` | `https://openrouter.ai/api/v1` | `cloud`: the chat-completions endpoint, any that speaks the OpenAI format (a provider, a gateway, a local Ollama at `http://127.0.0.1:11434/v1`). |
| `--figure-data-key-env` | `OPENROUTER_API_KEY` | `cloud`: the variable that holds the endpoint's API key, read from the environment, else from `.env`. `recommended-cloud.toml` sets `OPENROUTER_API_KEY_GG`. |
| `--figure-data-ollama-url` | `http://127.0.0.1:11434` | `ollama`, and `agent` on the `ollama` backend: where Ollama listens. |
| `--figure-data-when` | `end` | `end`: read the figures once the whole batch is converted (the conversion models are released first, the reading model loads once). `each`: after each PDF. |
| `--figure-data-config FILE` | none | A step config (`configs/figure-to-data/recommended-cloud.toml`, `recommended-local.toml`): sets `--figure-data` and the `--figure-data-*` options, and passes `claude_config_dir` (no option of its own here) to the step as it is; options given on the command line win; a key it does not know or cannot take is refused (exit 2), never dropped. With `claude_config_dir` the login there is checked before the first PDF is converted (exit 1 if no one is logged in). The conversion's options are not in it. |
| `--figure-data-effort` | the method's own | `cloud` and `agent`: how hard the model is asked to think (`low`, `medium`, `high`); `cloud` medium, `agent` high. |
| `--figure-data-workers` | `1` | `cloud` and `agent`, with `--figure-data-when end`: bundles read at the same time, each in a process of its own. |

## Figure-to-data: the numbers behind the charts

An optional step after the conversion, off by default; the recommended
settings are the two step configs in
[`configs/figure-to-data/`](configs/figure-to-data/README.md) (cloud:
Sonnet 5.5 through OpenRouter; local: Gemma 4 26B in Ollama). It never
changes a conversion's status, and it can be run on its own at any later
time:

```bash
uv run amir-batch data/papers -o data/out --figure-data-config configs/figure-to-data/recommended-cloud.toml   # convert, then read the charts
uv run amir-figdata step data/out --config configs/figure-to-data/recommended-local.toml   # on an existing output folder
uv run amir-figdata step data/out --pdf-dir data/papers --method agent   # a method by hand; --pdf-dir when run.json's path no longer holds
uv run amir-figdata prepare data/out --pdf-dir data/papers   # or phase by phase
uv run amir-figdata read data/out --method cloud
uv run amir-figdata embed data/out
```

Without `--config` or `--method`, `amir-figdata step` and `read` use
`ollama`.

Three phases: **prepare** (no model: each chart candidate is captured from
the PDF at high resolution with its printed text), **read** (one of three
methods), **embed** (the reading is written at the figure in the markdown,
the HTML, `chunks.jsonl`, `figures.jsonl`, `document.json`, with a note that
a model read it; the page viewer is rebuilt, so a figure with a reading
carries a `data` tag and shows note, table and a link in its side panel;
`run.json` gets a `figure_to_data` block, `check.json` the counts, and the
batch summary's `check` column shows them as `charts shown/read/candidates`).

| Method | The figure goes to | Needs | Use it when |
|---|---|---|---|
| `ollama` | nowhere | Ollama, a GPU with 16 GB for the default model | nothing may leave the machine; expect about half the charts usable and review them |
| `cloud` | the endpoint: OpenRouter and the model host it picks | an API key in `.env` (below) | the papers may be sent out and you have an API key: with Sonnet 5.5 all ten bench charts usable and every value returned, in the least time and at the least cost |
| `agent` | the model's provider (nowhere with `--figure-data-backend ollama`) | Claude Code CLI, logged in (this shell's login, or another's with `--claude-config-dir`, below) | the papers may be sent out and you have Claude Code but no API key: all ten bench charts usable; each reading is checked and corrected in the loop |

Measured on 15 figures: [docs/mini-bench/chart-to-data/round-3](docs/mini-bench/chart-to-data/round-3/README.md).
On one whole paper, command by command (time, cost, what each leaves in
the bundle): [round-4](docs/mini-bench/chart-to-data/round-4/README.md)
(2026-11-19, all four setups, before r7's table routing: the conversion took
11 to 12 minutes and the step 6 minutes (`cloud`, Sonnet 5.5), 14
(`agent`), 27 (`ollama`) or 30 (`cloud`, Gemini 3.8 Flash) for 12 chart
candidates, some of them grids of up to eleven charts). The latest round,
[round-5](docs/mini-bench/chart-to-data/round-5/README.md) (2026-11-19,
`ollama` and `cloud` with Sonnet 5.5 at effort high, three papers): on the
showcase paper 148 and 378 of 573 values right, reading in 2,023 and 421 s.
With the two recommended configs on the r7 showcase bundle (2026-11-20,
`cloud` at effort medium): 5.0 min and 0.69 USD (cloud), 52 min (local),
prepare to embed. On the r9 showcase bundle (the 67-page copy): 4.0 min
and 0.72 USD (cloud, 2026-11-29), 33.4 min (local, 2026-11-30), each 11 of
12 candidates read; 530 and 1,531 values returned, of which 258 and 148 of
the six main figures' 573 are right (`showcase/README.md`).

**The cloud method's API key.** The method reads the variable named by
`--figure-data-key-env` (`amir-figdata`: `--api-key-env`; a config:
`api_key_env`), by default `OPENROUTER_API_KEY`. `recommended-cloud.toml`
names `OPENROUTER_API_KEY_GG`, the maintainer's: put your own variable's
name there, or override it on the command line. Export the variable, or put
it in a `.env` file in the folder you run from (or any folder above it);
`.env` is git-ignored:

```
OPENROUTER_API_KEY=sk-or-...
```

The key is read at the first figure, sent only as the request's
`Authorization` header, and never written into a run record. Without it
the figures are recorded as failed with the reason, and nothing is sent.
For another model on OpenRouter: `--figure-data-model
google/gemini-3.8-flash` (measured: nine of ten bench charts usable, no
cheaper and four and a half times slower than Sonnet 5.5). For another
endpoint: `--figure-data-base-url <url> --figure-data-key-env <VARIABLE>
--figure-data-model <its model name>`. An endpoint on this machine (a
local Ollama's `/v1`) needs no key. The call asks the model to think
(`reasoning_effort` medium since r6, in `amir-batch`, `amir-figdata step`
and `amir-figdata read`, which each take the method's own effort, cloud
medium and agent high, unless `--effort` says otherwise; up to r9 `read`
asked for `high`; high costs half as much again and returns the unlabelled
values of dense charts that medium leaves out) and allows 64,000 output tokens; an
endpoint that rejects the reply schema or the reasoning setting is asked
again without it.

**The agent method on another Claude Code login.** `amir-figdata step` and
`amir-figdata read` take `--claude-config-dir <folder>` (in a step config:
`claude_config_dir = "<folder>"`; `amir-batch` has no such option and takes
the key from its `--figure-data-config` file): the configuration folder of another
Claude Code login, e.g. `~/.claude-gg`, made once with
`CLAUDE_CONFIG_DIR=~/.claude-gg claude` and `/login` there. The agent's
sessions then run on that login alone: they get `CLAUDE_CONFIG_DIR`, and no
API key or token of this shell (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`,
`CLAUDE_CODE_OAUTH_TOKEN`, the Bedrock / Vertex / Foundry switches,
`ANTHROPIC_BASE_URL`) and none of the variables of a Claude Code session
that started the command reach them (in `claude -p` a key wins over a
login). Before the first bundle the step runs `claude auth status` on that
folder and stops if no one is logged in there (exit 1); `amir-batch` does
the same before it converts anything, so a missing login does not wait for
hours of conversion. It is for the agent method on its `claude-cli` backend
only (another method or backend with the key: exit 2).

```bash
uv run amir-figdata step data/out --method agent --claude-config-dir ~/.claude-gg
uv run amir-batch data/papers -o data/out --figure-data-config my-agent.toml   # the file sets method = "agent" and claude_config_dir
```

When the login reaches a usage limit ("You've hit your session limit ·
resets …"), the step stops with exit code 75 and prints when the limit
resets; the figure it was reading is not recorded as failed, and the same
command run again after the reset continues where it stopped. No bundle
that had not started is started after the stop (with several workers, the
ones already running are not cancelled). In `amir-batch` the conversions are
done by then (`--figure-data-when end`) or go on without the step
(`each`), and the batch exits 75 unless a conversion failed (then 1). A run names
the login by its folder's name, never the path or the account's email:
`run.json` → `figure_to_data.accounts[]` (`label` `.claude-gg`, and
`auth_method`), and `figure-to-data/runs/<run>.json` → `accounts`.

Each paper gets a `figure-to-data/` folder: `prepare.json`, one folder per
figure (`figure.png`, `figure.txt`, `evidence.json`, then
`figure-to-data.md` and `figure-to-data.json` once read) and `runs/` with
the config of every run. A bundle that already had the step with the same
method and model is skipped, so an interrupted batch continues where it
stopped. Values under the confidence threshold (0.7) stay out of the
exports; the figure then carries a pointer to its `figure-to-data.md`.
After `amir-figdata step` the output folder's pipeline page is written
again with the readings per route ([below](#the-pipeline-page-of-an-output-folder)).
Design and reasons: `.claude/reference/figure-data/STANDALONE-STEP.md`.

Defaults are VLM-heavy (`--granite-vision-tables` on, `--picture-description
granite_vision_4b`) — expect first-run model downloads and a noticeably
longer per-PDF time than a bare-bones run. If you're just checking that a new
PDF parses, add `--picture-description off --no-granite-vision-tables` for a
fast pass. (Granite-Vision 4.1-4B loads only through the fork's patches to
Docling's `transformers` engine; history in `.claude/HANDOFF.md` §9. Since
r10 the tables and the figure descriptions hold one copy of it in GPU
memory, which is what lets the defaults run on 16 GB.)

## Exit codes

The terminal report (rich table) shows one row per PDF: status, duration,
page count, figures (with noise count), tables, chunks, errors, the bundle
self-check summary (`check.json`: HTML item coverage, PDF text-layer recall
per page, printed text outside every item box, export fidelity, ligature
splits, degenerate tables, empty chunks, structure sanity) and the per-PDF
output path. A conversion whose Docling
status is SUCCESS but where an export step failed shows `SUCCESS*` with the
failed components in the errs column.

| Code | `amir-batch` (and `--check-only`) | `amir-figdata step` / `read` |
|---|---|---|
| `0` | every row SUCCESS or SKIPPED, every check clean | every bundle read, or left alone as already read |
| `1` | a row ends `FAILURE`, `PARTIAL_SUCCESS`, `EXCEPTION`, `SUCCESS*`, `MISSING` or `INCOMPLETE` (red status); also before any conversion when the login of `claude_config_dir` is not there | `step`: the step failed on a bundle (reported; the other bundles go on); both: the login of `--claude-config-dir` is not there |
| `2` | nothing to convert, or an option or config key it refuses | no bundle given (`step`), nothing prepared (`read`), or an option or config key it refuses |
| `3` | only bundle checks found issues (yellow check cell; ordinary papers often have a few, e.g. a degenerate table) | — |
| `75` | the figure-to-data step stopped at a usage limit of the agent's login; run the same command after the reset | a run stopped at a usage limit; the same command after the reset continues it |
| `130` | Ctrl-C | — |

When several apply, `amir-batch` gives the first of 1, 75, 3: a failed
conversion wins over a stopped reading, and check issues alone are 3, so
`amir-batch … && next` stops only on real failures. `amir-figdata step`
gives 75 before 1: the rerun after the reset is the next thing to do.

## What lands in `data/out/<pdf-stem>/`

```
<stem>.md              # primary markdown, noise pictures stripped
<stem>.embedded.md     # standalone markdown, base64-inlined images
<stem>.html            # standalone manuscript HTML (images inlined), see below
document.json          # full DoclingDocument (round-trippable)
nodes.jsonl            # one row per DocItem (iterate_items() order)
chunks.jsonl           # HybridChunker output: text, headings, page_nos, self_refs
tables.jsonl           # one row per table: caption, markdown, html, cells
figures.jsonl          # one row per picture: caption, image_path, figure_type, vlm_caption, is_noise
structure.json         # outline with heading levels; per element: role, section, number, caption links; relabelled items
run.json               # env, timing, full engine_config/pipeline_options, errors, complete flag (written last),
                       # quality (label counts, warnings), structure_version, document_role, related
check.json             # bundle self-check: coverage, text-layer recall, fidelity, tables, chunks, issues
provenance.html        # how the bundle was made: every step in order, with its model, settings, outcome;
                       # a collapsed Configuration section (every setting against its release's default, Reproduce)
methods.md             # a methods paragraph for a paper + software versions, with this run's numbers
images/                # page renders + picture/table crops
preview.html           # bbox viewer — needs images/ alongside it, see below
preview.embedded.html  # same viewer, images inlined — a single shareable file
figure-to-data/        # only after the figure-to-data step (see above)
```

Beside the bundles, the output folder itself holds `_converted/` (the PDFs
made from Word files or taken out of ZIP archives), one page
`pipeline_extrct_docling-<version>.html` and, when someone wrote it,
`one-time-fixes.json`: see [The pipeline page of an output
folder](#the-pipeline-page-of-an-output-folder).

`<stem>.html` is the one-file version of the manuscript for humans *and* agents:
Docling's HTML export (headings, lists, tables with merged cells, captions,
figures inline) where every block carries `id`, `data-self-ref`,
`data-label`, `data-page` and `data-bbox` (PDF points, top-left origin),
figures add `data-figure-type`, and
`<script id="extrct-manifest" type="application/json">` embeds the
`figures` / `tables` / `chunks` rows, the outline and `run.json` (its
`how_to_read` field explains the format).

Each block also says where it sits: the title is `<h1>`, section headers are
`<h2>`..`<h6>` with `data-level`, every block has `data-role` (`abstract`,
`body`, `reference`, `table-caption`, ...) and `data-section-ref` (the
section header it is under), a table or figure has `data-number`
(`Table 2`) and `data-caption-ref`, its caption `data-for`. The rules and
attribute list are in `.claude/reference/structure/RULES.md`; the same
records are in `structure.json`. `run.json` → `quality.warnings` uses stable
codes (`few_text_blocks`, `no_body_text`, `no_headings`, ...); a blocking
one turns the status into `PARTIAL_SUCCESS`.

The footnotes of a table or a figure follow it in all three text exports
since r7, one paragraph each and in the same order: in `<stem>.html`
(`div.extrct-table-notes`), in `<stem>.md` and in the chunk that holds the
table or figure. Before r7 the markdown and the chunks had none: on 65
trial papers and supplements that was 350 footnotes (analysis populations,
missing data, definitions).

Unlike the markdown and chunks, it leaves out nothing Docling extracted —
every `document.json` item is one tagged element — and marks what isn't
running text instead of dropping it: page headers/footers
(`data-content-layer="furniture"`: journal line, printed page numbers),
logos and badges (`data-noise`, dimmed), text printed inside a figure (a
collapsed "Text inside this figure" block in the figure), table footnotes,
reference / step numbers (`span.extrct-marker`, e.g. `[12]`), for a
formula Docling didn't decode its characters from the PDF text layer, and
for a table whose cells (retyped by the Granite-Vision table model) miss
words printed in its box, that box's PDF text (`data-cell-text-recall`). On
the 18 ACA papers it holds 99.5 % of the words in the PDFs' own text layer;
the rest are mostly formula spacing and text-layer artefacts. To (re)build it
for an existing bundle without reconverting:

```bash
uv run --no-sync python -c "from pathlib import Path; from docling.engines import rebuild_document_html as r; [r(p.parent) for p in Path('data/out').glob('*/document.json')]"
```

**A PDF whose text does not say what the page prints** (since r6). Some
PDFs embed a font without a Unicode map: the page prints "Sample size" and
the PDF's text reads `6DPSOH VL]H`. The conversion reads such text through
its fonts. Where the codes are glyph numbers in the standard order it
decodes them exactly, and the bundle holds the printed text. Where they
cannot be decoded and make up 30 % or more of a page, the page is read by
OCR. `run.json` → `quality.text_layer` names the pages (`glyph_order_pages`,
`unreadable_pages`, `partly_unreadable_pages`) with the warnings
`text_layer_decoded`, `text_layer_read_by_ocr` and
`text_layer_partly_unreadable`; `check.json` → `text_layer` lists the pages
read by OCR and the partly unreadable ones as issues, because nothing in
the PDF can confirm their text. A bundle converted before r6 from such a
PDF holds unreadable text with status `SUCCESS`: convert it again, alone,
with `amir-batch <folder> -o <out> --only <file.pdf>` (repeatable). The
whole folder is still read, so a supplement keeps its manuscript, and the
bundles of the other PDFs stay as they are, whatever release wrote them.

**Text Docling's PDF parser misreads** (since r8; since r9 on
docling-parse 7.28, temporary until the parser separates these words
itself). docling-parse runs the words of tightly justified text together
where the PDF holds no space characters ("studiesandsmall
randomizedclinicaltrials", JAMA papers); 7.28 less often than 7.20
(41811324 p2: 1.3 % of the words fused, 4.6 % on 7.20). On a page with three
or more runs of 18 or more letters the conversion decodes the page again
with its glyphs, and on each line holding such a run a gap between two
glyphs wider than 0.06 of the line's height, with no space there, becomes a
space; kept only where that separates the runs and splits no words. Letters
never change, and a long word printed as one ("electrophysiological") has no
such gap and stays whole. The letters 7.20 read as look-alikes in some
Calibri subsets ("RepoƌtiŶg SuŵŵaƌǇ") 7.28 reads right; r8's repair of them
is gone. `run.json` → `quality.parser_repair` names the pages
(`respaced_pages`; an r8 bundle also has `letter_pages` and `letters`) with
the warning `parser_text_repaired`; `check.json` → `text_quality` lists the
pages that still show either fault.
`PdfPipelineOptions(repair_parser_text=False)` turns the repair off.

`preview.html` is **not standalone** (use `preview.embedded.html` for that) — it references `images/page_NNNN.png`
etc. by relative path. Sharing just the `.html` file renders a blank page;
share the whole `data/out/<stem>/` folder (or zip it). See
[docs/hand-off-notes/hand-off-note-for-citation.md](docs/hand-off-notes/hand-off-note-for-citation.md)
for what to hand to another agent/student and how it's used for citing
extraction sources.

## The pipeline page of an output folder

Since 2026-11-27 (the code after r9) each output folder holds one page,
`pipeline_extrct_docling-<version>.html`, drawn from its bundles' own files
(`run.json`, `check.json`, `figure-to-data/runs/*.json`) and
`one-time-fixes.json`; it writes nothing into a bundle
(`docling/engines/pipeline_template/set_page.py`). `<version>` is the newest
release whose code touched the folder: converted a bundle (`run.json` →
`engine.version`), wrote its check (`check.json` → `checked_by`; embedding a
figure reading writes the check again, so a reading counts through it) or
made a one-time fix. The page shows:

- that release's pipeline as a graph, phase by phase, each step coloured by
  owner (Docling, patched in this fork, ours) with how many bundles ran it,
  skipped it or do not record it;
- the bundles per converting release: code (tag or commit, uncommitted
  changes), bundles, pages, dates, statuses;
- the settings across bundles: each setting's values with their bundle
  counts against the release's default, the ones changed or differing first,
  the rest folded, hidden defaults (options no flag sets) counted;
- the one-time fixes as a dated phase of their own;
- the checks: passed, with issues (per issue code), missing, which release
  wrote them;
- the figure readings per route (method, backend, model, effort, the Claude
  Code login's label, dates, figures and values of each bundle's latest run,
  cost as the endpoint reported it, stops at a usage limit);
- what that release's notes leave unsolved, a link to the release on the
  [pipeline site](https://sdamirsa.github.io/extrct_docling/) and one to
  each bundle's `provenance.html`.

The same record is in `<script id="extrct-set-provenance">` as JSON.

**When it is written:** at the end of every `amir-batch` run and of
`--check-only`, and after `amir-figdata step` (however the run ended: also
after a usage-limit stop or a failed bundle) in each folder that holds a
bundle it read; so a figure reading made later shows on the page. A folder
whose bundles `step` all left alone keeps its page. Writing it removes the
folder's other `pipeline_extrct_docling-*.html` pages (the per-release
pages and `_postfix-<date>` copies made before 2026-11-27 included): the
newest carries everything. A page that cannot be written is a warning,
never the end of a batch. `amir-figdata prepare`, `read` and `embed` do not
write it; after them, or for any folder:

```bash
uv run --no-sync python -c "from pathlib import Path; from docling.engines.pipeline_template.set_page import write_set_page; print(write_set_page(Path('data/out')))"
```

**`one-time-fixes.json`** sits beside the bundles and is written by hand:
a JSON list, one entry per change made to finished bundles that no release
made (readings put back after a reconversion, a field fixed in place, a
check run again by an older release's code). Each entry needs `key`
(one per fix; the page's anchor `#fix-<key>`), `date`, `title`, `does`, `why` and `engine_version` (the release
whose code made the change: it counts towards `<version>`); `settings`
(name → value, shown as given), `outcome` (lines) and `bundles` (folder
names) are optional; another field makes the page fail with a warning
(`docling/engines/schemas.py` → `OneTimeFix`). The page lists them oldest
first.

```json
[
  {
    "key": "2026-11-25-recheck",
    "date": "2026-11-25",
    "title": "Check run again with the PDF",
    "does": "check.json written again by r8's check, now with the PDF.",
    "why": "the earlier check had only the PDF's file name, so page recall was skipped",
    "settings": {"checked by": "2.131.0-r8"},
    "outcome": ["done on both bundles; page recall checked"],
    "bundles": ["<bundle folder>", "<other bundle folder>"],
    "engine_version": "2.131.0-r8"
  }
]
```

`data/aca-papers_out/one-time-fixes.json` (local, not tracked) holds six
such fixes. The sixth (2026-12-01) shows how to give bundles of an earlier
release the newer release's files without a GPU: `amir-figdata embed
data/aca-papers_out --pdf-dir data/aca-papers`, run with r9's code, wrote
the readings each bundle held into its exports again and checked it with
its PDF. The HTML, the two viewers and `check.json` became r9's and
`provenance.html` and `methods.md` were added; `document.json`, the
markdown, the chunks, `figures.jsonl` and `run.json` came out byte for
byte the same. r9's text changes still need a new conversion.

**Per bundle**, `provenance.html` has the same comparison in a collapsed
**Configuration** section (`docling/engines/pipeline_template/overlay.py`):
every setting of the template of the release that converted the bundle,
with the value `run.json` (or the figure step's run record) holds, that
release's default and a badge: changed, default, hidden default, not used
(recorded only while another setting holds), not recorded (an earlier
release did not write it), or no default known (a release without a
template: templates are frozen from r9 on). Then the recorded Docling
options that differ from the template's hidden defaults, each with the
changed setting that implies it, and a **Reproduce** block: the `git
checkout` of the release, the `amir-batch` command with the changed flags,
a `PdfEngine(...)` snippet for an engine argument the command line lacks,
and what neither reproduces (uncommitted changes, a figure reading on
another Claude Code login). `--check-only` and the figure-to-data step
rewrite `provenance.html`, so existing bundles get the section that way.

## After running

```bash
make validate   # mutating hooks on the changeset
make check       # read-only checks (its ruff lines use plain `uv run`: not where torch was installed by hand)
uv run --no-sync pytest tests/test_engines/ -q   # targeted tests for this engine
```
