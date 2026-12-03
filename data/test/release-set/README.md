<!-- last-reviewed: 2026-11-29 -->

# release-set: the same inputs, converted by every release

A small set of inputs that every release of this fork converts with its
full defaults, from a clean checkout of its tag. The bundles of each
release are kept side by side in `conversions/<version>/`, so what a
release changed can be read file by file. Every input can be published:
the maintainer's own paper (CC BY-NC-ND 4.0) and three synthetic inputs
made for this set (CC0), each with its licence beside it. The sample sets
in `data/` cannot be published (their papers are not openly licensed), and
neither can the third-party papers this set held until 2026-11-29, now in
`data/private-test-set/` (git-ignored).

## Why these inputs

Per-file details, licences and sha256: [`SOURCES.md`](SOURCES.md).

| Input | Pages | What it exercises |
|---|---|---|
| `Public-test-manuscript.pdf` | 67 | the maintainer's paper (the showcase): a long single-column manuscript from Word, 15 figures, 16 tables (one printed as an image), a supplement; without the page of authors' email addresses |
| `synthetic-two-column.pdf` | 4 | a two-column journal article: masthead logo and badges for the noise filter, a flow diagram, a 12-lead ECG, ROC curves, a confusion matrix, bar and line charts, an MRI-like phantom, a 45 × 9 table across the page |
| `synthetic-two-column-p2-scan.pdf` | 1 | its page 2 as an image only (200 dpi greyscale, slightly turned, light noise): OCR and image-only tables |
| `synthetic-table.docx` | 1 | the Word → LibreOffice → PDF path; a table with merged header cells |

4 inputs, 73 pages. The synthetic inputs stand in for what the third-party
papers exercised and the maintainer's paper does not (two columns,
publisher marks, clinical images, a scan, a Word file). They are invented
throughout and their truths are **exact**: [`truth/`](truth/README.md) holds
the chart values, table grids, figure types and noise pictures they were
drawn from.

## Layout

```text
release-set/
  inputs/                       the inputs, each with <input>.license beside it
  LICENSES/                     the full licence texts the sidecars name
  truth/                        exact truths of the synthetic inputs
  tools/make_synthetic.py       makes the synthetic inputs and their truths
  tools/score_synthetic.py      scores a release's synthetic bundles against them
  SOURCES.md                    where each input comes from, its licence, sha256
  conversions/<version>/        what `amir-batch -o` wrote for that release
    _converted/                 the PDF made from the Word file (+ its .license)
    <id>/                       one bundle per input (<id> = file stem),
                                with LICENSE.md: the input's notice
    pipeline_extrct_docling-<version>.html   the folder's pipeline page
```

## Licences, beside every file

Each input has a sidecar, `inputs/<input>.license`: SPDX tags
(`SPDX-FileCopyrightText`, `SPDX-License-Identifier`), then the work, its
licence, what was changed and how it may be used. Its licence's full text
is in `LICENSES/<SPDX id>.txt` (`CC-BY-NC-ND-4.0.txt`, `CC0-1.0.txt`, the
official texts from creativecommons.org). The conversion writes each
bundle's `LICENSE.md` from its input's sidecar, so what was made from an
input carries the input's licence (`scripts/pipeline/convert_release_set.py`;
an input without a sidecar gets a warning and no notice).
`check_sensitive.sh` (release-tag skill) refuses to publish an input not
listed by sha256 in `SOURCES.md`, an input without its sidecar, a sidecar
whose licence text is not in `LICENSES/`, and a bundle without its
`LICENSE.md`.

## Convert a release

From the repository root, with the release's code in a sparse worktree of
its tag (only `docling/` and `pyproject.toml`, about 5 MB):

```bash
V=2.131.0-r9
TAG=extrct_docling-v$V
WT=.claude/worktrees/$V-release
git worktree add --no-checkout --detach $WT $TAG
git -C $WT sparse-checkout set --no-cone '/docling/' '/pyproject.toml'
git -C $WT checkout
git -C $WT status --porcelain --untracked-files=no     # must print nothing

PYTHONPATH=$WT uv run --no-sync python scripts/pipeline/convert_release_set.py \
    --tag $TAG --inputs data/test/release-set/inputs \
    -o data/test/release-set/conversions/$V
```

`scripts/pipeline/convert_release_set.py` refuses to convert (exit 2) unless
`docling` is imported from the worktree, `ENGINE_VERSION` is the tag's
version and the engine's own provenance (what goes into every `run.json`:
`engine.git_commit`, `git_dirty`, `release`) is the tag's commit with no
uncommitted change. It then runs `amir-batch <inputs> -o <out>` with no other
flag (the `.license` sidecars are not inputs), writes the licence notices,
checks every bundle's `run.json` (`engine.version`, `git_dirty: false`,
the tag's commit, status SUCCESS or PARTIAL_SUCCESS, complete, no engine
error) and prints pages, status, minutes, the `check.json` result and the MB
git tracks and ignores per bundle. Exit 1 if a bundle fails those checks;
`check.json` issues are printed for reading, not counted as failures.

Then score the synthetic bundles against their truths:

```bash
uv run --no-sync python data/test/release-set/tools/score_synthetic.py \
    data/test/release-set/conversions/$V data/test/release-set/truth
```

The folder's pipeline page,
`conversions/<version>/pipeline_extrct_docling-<version>.html` (the
release's pipeline with per-step bundle counts, settings against the
release's defaults, checks; [RUN.md § The pipeline page of an output
folder](../../../RUN.md#the-pipeline-page-of-an-output-folder)), is written
by `amir-batch` at the end of every run of a release that has it. r9's code
writes no such page: the page of `conversions/2.131.0-r9/` is written by
the code after r9 (`write_set_page`), which reads the bundles and changes
none of them; the page's header says which code drew it.

- The Python environment is the checkout's own (`uv run --no-sync`); it
  must hold the release's dependencies (`uv.lock` at the tag). `run.json` →
  `environment` records the versions used.
- A bundle that is already a finished run of the same file, release and
  options is skipped (`amir-batch --skip-existing`, the default): after
  adding an input, the same command converts only the new one.
- `--summary-only` converts nothing; it writes the licence notices again
  and prints the checks and the summary of an existing
  `conversions/<version>/`.
- GPU: full defaults peaked at 19,225 MiB on the showcase paper (GB10,
  2026-10-01, `.claude/AMIR_STAGE.md`); not measured on this set. r9 took
  4.3 minutes of wall clock for the 4 inputs, model loading included. From r10 the
  defaults load Granite-Vision once: 12,083 MiB at the peak on this set and
  1.8 minutes on an RTX 5080 (16 GB).

## Tracked and rebuilt

Tracked per bundle: `run.json`, `check.json`, `structure.json`,
`provenance.html`, `methods.md`, `LICENSE.md`, `<id>.md`, `<id>.html`,
`chunks.jsonl`, `figures.jsonl`, `tables.jsonl`, `nodes.jsonl`, the picture
and table crops (`images/picture_*.png`, `images/table_*.png`); per release
folder `_converted/` and the pipeline page.

Ignored (`data/.gitignore`) and rebuilt by converting again from the tag and
the inputs: page renders (`images/page_*.png`), `preview.html`,
`preview.embedded.html`, `*.embedded.md`, `document.json`. Without
`document.json` a bundle cannot be re-checked (`--check-only`) or read by
`amir-figdata`; convert it again first. The showcase (`showcase/`) keeps
the paper's full bundles, viewers included.

Measured on r9 (4 bundles, 73 pages): 14.3 MB tracked (the paper's bundle
11.3 MB, mostly its HTML and crops), 80.9 MB ignored. The inputs add 5.5
MB once (the paper is the same file as `showcase/Public-test-manuscript.pdf`,
which git stores once).

## Compare two releases

```bash
diff -r data/test/release-set/conversions/<v1>/<id> data/test/release-set/conversions/<v2>/<id>
diff -r -q data/test/release-set/conversions/<v1> data/test/release-set/conversions/<v2>   # which files changed
```

`run.json` always differs (timing, environment, engine block);
`provenance.html` and the HTML manifest embed parts of it. The text is in
`<id>.md` and `chunks.jsonl`, the grids in `tables.jsonl`, the outline in
`structure.json`, the self-check in `check.json`; for the synthetic inputs
the scorer's output says what changed against the truth.

## Conversions

### 2.131.0-r10 (2026-12-03)

Converted from `extrct_docling-v2.131.0-r10` (`b862ff0a`), sparse worktree,
`git_dirty: false` in every `run.json`, on the second machine (NVIDIA
GeForce RTX 5080, 16 GB, x86_64; r9's conversion below is the DGX Spark's).
`amir-batch` exit code 0, 1.8 minutes of wall clock for the 4 inputs with
model loading; the whole GPU peaked at 12,083 MiB (11.8 GiB, `nvidia-smi`
twice a second), where r9's defaults did not fit 16 GB.

| Bundle | Pages | Pictures | Tables | Minutes | Status | `check.json` |
|---|---:|---:|---:|---:|---|---|
| `Public-test-manuscript` | 67 | 15 | 16 | 1.1 | SUCCESS | ok |
| `synthetic-table` | 1 | 0 | 1 | 0.0 | SUCCESS | ok |
| `synthetic-two-column` | 4 | 10 | 3 | 0.3 | SUCCESS | ok |
| `synthetic-two-column-p2-scan` | 1 | 2 | 2 | 0.2 | SUCCESS | ok |

Against the synthetic truths, `tools/score_synthetic.py` prints for r10
what it prints for r9, line for line: the same noise hidden, figure types
(with the same confidences), table shapes and cells right (article Table 3
373 of 405 exactly, 374 forgiving dashes), and OCR of the scan again holds
506 of the truth's 530 words of 3+ letters (0.955). The misses listed under
r9 stand. Every `check.json` equals r9's field for field but for the
release's name and the paper's HTML items (2,045 for 2,047).

Against r9's conversion (`diff -r -q`), 45 tracked files differ. That is
two machines more than two releases: r9's code run on this machine writes
the same `document.json`, tables, figures, chunks and markdown as r10's,
byte for byte, on the maintainer's paper without the VLM
(`.claude/reference/machines/MACHINES.md`). What differs here:

- `run.json`, `check.json`, `methods.md`, `LICENSE.md` and the HTML header
  name the release, commit, machine and times; `provenance.html` gains
  r10's Configuration section.
- Granite-Vision words its figure descriptions differently on the other
  GPU, with the same model, revision and prompt: 13 of the paper's 15, 5 of
  the article's 10 and 1 of the scan's 2. They carry into the markdown, the
  chunks and the HTML. Figure types and printed captions are the same.
- Tables: every table's markdown and HTML is the same in all four bundles;
  the cell boxes of 7 tables differ by at most 0.1 pt, no cell's text.
- The scan's OCR text differs in two places: a garbled header line has one
  letter less, another line one space more.
- `_converted/synthetic-table.pdf` is made by this machine's LibreOffice
  (26.2.7.3); the bundle's markdown and chunks are the same as r9's.

### 2.131.0-r9 (2026-11-29)

Converted from `extrct_docling-v2.131.0-r9` (`fdcb8bd1`), sparse worktree,
`git_dirty: false` in every `run.json`. `amir-batch` exit code 0. (The
third-party set's r9 conversion of 2026-11-27 is kept privately in
`data/private-test-set/conversions/2.131.0-r9/`.)

| Bundle | Pages | Pictures | Tables | Minutes | Status | `check.json` |
|---|---:|---:|---:|---:|---|---|
| `Public-test-manuscript` | 67 | 15 | 16 | 3.1 | SUCCESS | ok |
| `synthetic-table` | 1 | 0 | 1 | 0.0 | SUCCESS | ok |
| `synthetic-two-column` | 4 | 10 | 3 | 0.5 | SUCCESS | ok |
| `synthetic-two-column-p2-scan` | 1 | 2 | 2 | 0.5 | SUCCESS | ok |

Against the synthetic truths (`tools/score_synthetic.py`; details in
[`../tables/README.md`](../tables/README.md),
[`../noise-filter/README.md`](../noise-filter/README.md),
[`../figure-types/README.md`](../figure-types/README.md),
[`../text-layer/README.md`](../text-layer/README.md)):

- **Pictures:** the logo and both badges hidden as noise, all 7 content
  pictures shown; figure types 7 of 7 on the article (the phantom as `ct`,
  an allowed alternate), 2 of 2 on the scan.
- **Tables:** all 6 shapes right. Cells: article Tables 1 and 2 all right
  but for en dashes read as hyphens; article Table 3, 374 of 405, its last
  rows misaligned (two rows merged, one pushed into the pooled row) and its
  2-row headers kept in the second row only; the scan's two tables by
  Granite-Vision 49 of 50 (one digit); the Word table 48 of 50 forgiving
  dashes and the space it puts before footnote markers, its 3-row
  "Survey year" header in the last row only.
- **Text:** OCR of the scan holds 0.955 of the page's words.

None of the table misses shows in `check.json`, which checks the PDF's
words, not the grid: they are what the exact truths are for.
