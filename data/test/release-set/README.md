<!-- last-reviewed: 2026-11-27 -->

# release-set: the same papers, converted by every release

A small set of openly licensed inputs that every release of this fork
converts with its full defaults, from a clean checkout of its tag. The
bundles of each release are kept side by side in `conversions/<version>/`,
so what a release changed can be read file by file, and every bundle can be
shown and shared (the sample sets in `data/` cannot: their papers are not
openly licensed).

## Why these inputs

Each one stands for a kind of input the engine meets; per-file details,
licences with their quoted sentences and sha256 are in
[`SOURCES.md`](SOURCES.md).

| Input | Pages | What it exercises |
|---|---|---|
| `bmc-s12872-024-03959-z.pdf` | 5 | two-column journal case report (BMC); clinical images (ECG, echo, MRI); journal logo and badge |
| `plos-one-0292694.pdf` | 11 | single text column beside a margin column (PLOS ONE); a 41 × 9 table; flow diagram, bar chart; three publisher badges |
| `arxiv-2410.15437v1.pdf` | 6 | LaTeX two-column preprint (IEEE style); 5 tables; 17 pictures: ROC curves, confusion matrices, bar charts, a Grad-CAM grid |
| `bmc-s12872-024-03959-z-p4-image.pdf` | 1 | an image-only page for OCR and an image-only table: page 4 of the BMC paper (its table page) rasterised at 200 dpi greyscale; an adaptation under CC BY 4.0, not a real scan |
| `mmwr-mm7302a1_table1.docx` | 1 | the Word → LibreOffice → PDF path; a table with merged header cells whose true grid is known |

5 inputs, 24 pages. The Word file replaces PLOS ONE's S1 Table: PLOS does
not state that supporting information is under the article's licence.

**Optional:** `mmwr-mm7302a1.pdf` (US public domain, 5 pages, MMWR
two-column) is not in the set: cdc.gov refuses scripted downloads. The
maintainer can add it by browser download from
https://www.cdc.gov/mmwr/volumes/73/wr/pdfs/mm7302a1-H.pdf (expected sha256
`6e9bb839fb097f9531920b7d6e2431f41c5eb6ff7cefa0a1fcc341b6a9ac5aa1`), make an
image page from it with the recipe in SOURCES.md, and run the release's
conversion again (finished bundles are skipped).

## Layout

```text
release-set/
  inputs/                       the inputs (tracked)
  tools/mmwr_table_html.py      how the Word file was made (the image page's
                                recipe is in SOURCES.md)
  SOURCES.md                    where each input comes from, its licence
  conversions/<version>/        what `amir-batch -o` wrote for that release
    _converted/                 the PDF made from the Word file
    <id>/                       one bundle per input (<id> = file stem)
    pipeline_extrct_docling-<version>.html   the folder's pipeline page
```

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
flag, checks every bundle's `run.json` (`engine.version`, `git_dirty: false`,
the tag's commit, status SUCCESS or PARTIAL_SUCCESS, complete, no engine
error) and prints pages, status, minutes, the `check.json` result and the MB
git tracks and ignores per bundle. Exit 1 if a bundle fails those checks;
`check.json` issues are printed for reading, not counted as failures.

`amir-batch` also writes the folder's pipeline page,
`conversions/<version>/pipeline_extrct_docling-<version>.html` (the
release's pipeline with per-step bundle counts, settings against the
release's defaults, checks; [RUN.md § The pipeline page of an output
folder](../../../RUN.md#the-pipeline-page-of-an-output-folder)), at the
end of every run, also when the bundles were skipped as finished. It is
tracked with the bundles. r9's code writes no such page: the page of
`conversions/2.131.0-r9/` is written by the code after r9
(`write_set_page`), which reads the bundles and changes none of them; the
page's header says which code drew it.

- The Python environment is the checkout's own (`uv run --no-sync`); it
  must hold the release's dependencies (`uv.lock` at the tag). `run.json` →
  `environment` records the versions used.
- A bundle that is already a finished run of the same file, release and
  options is skipped (`amir-batch --skip-existing`, the default): after
  adding an input, the same command converts only the new one.
- `--summary-only` converts nothing and prints the checks and the summary
  of an existing `conversions/<version>/`.
- GPU: full defaults peaked at 19,225 MiB on the showcase paper (GB10,
  2026-10-01, `.claude/AMIR_STAGE.md`); not measured on this set. r9 took
  3.1 minutes of wall clock for the 4 inputs, model loading included.

## Tracked and rebuilt

Tracked per bundle: `run.json`, `check.json`, `structure.json`,
`provenance.html`, `methods.md`, `<id>.md`, `<id>.html`, `chunks.jsonl`,
`figures.jsonl`, `tables.jsonl`, `nodes.jsonl`, the picture and table crops
(`images/picture_*.png`, `images/table_*.png`); per release folder
`_converted/` and the pipeline page.

Ignored (`data/.gitignore`) and rebuilt by converting again from the tag and
the inputs: page renders (`images/page_*.png`), `preview.html`,
`preview.embedded.html`, `*.embedded.md`, `document.json`. Without
`document.json` a bundle cannot be re-checked (`--check-only`) or read by
`amir-figdata`; convert it again first.

Measured on r9 (5 bundles, 24 pages): 6.36 MB tracked, 38.6 MB ignored.
For the first 4 bundles: 6.12 MB tracked, 3.6 MB zlib-packed (picture crops
1.4 MB, the three papers' HTML 2.5 MB). The inputs add 8.5 MB once.

## Compare two releases

```bash
diff -r data/test/release-set/conversions/<v1>/<id> data/test/release-set/conversions/<v2>/<id>
diff -r -q data/test/release-set/conversions/<v1> data/test/release-set/conversions/<v2>   # which files changed
```

`run.json` always differs (timing, environment, engine block);
`provenance.html` and the HTML manifest embed parts of it. The text is in
`<id>.md` and `chunks.jsonl`, the grids in `tables.jsonl`, the outline in
`structure.json`, the self-check in `check.json`.

## Conversions

### 2.131.0-r9 (2026-11-27)

Converted from `extrct_docling-v2.131.0-r9` (`fdcb8bd1`), sparse worktree,
`git_dirty: false` in every `run.json`; docling-parse 7.28.0, docling-core
2.99.0. `amir-batch` exit code 3 (check issues, no failed bundle). The
image page was added later the same day and converted by the same command;
the other four bundles were skipped as finished.

| Bundle | Pages | Pictures | Tables | Seconds | Status | `check.json` |
|---|---:|---:|---:|---:|---|---|
| `arxiv-2410.15437v1` | 6 | 17 | 5 | 113.6 (models loading) | SUCCESS | ok |
| `bmc-s12872-024-03959-z` | 5 | 5 | 1 | 14.7 | SUCCESS | ok |
| `bmc-s12872-024-03959-z-p4-image` | 1 | 0 | 1 | 113.8 (models loading) | SUCCESS | 1 issue |
| `mmwr-mm7302a1_table1` | 1 | 0 | 1 | 1.3 | SUCCESS | 1 issue |
| `plos-one-0292694` | 11 | 5 | 1 | 44.0 | SUCCESS | ok |

**The Word table's issue:** `export_fidelity: chunks holds 0.990 of the words of the body
of document.json (missing e.g. survey, year)` (0.9895 against the 0.99
bar). The chunker writes each table row as `2008, <column header> = value`
and leaves out the corner header "Survey year" (the header of the row-label
column); the HTML and the markdown keep it. In a one-table document the two
words are 1 % of the text; in a paper they vanish under the bar. A finding
about the chunk export, not about the input.

**The image page.** No text layer (`page_recall`: 0 PDF words,
`no_text_layer: true`), so the text is OCR's (RapidOCR, `do_ocr` on by
default; on the CPU here: onnxruntime has no CUDA provider): 8 body items,
4,617 characters. Its table went to Granite-Vision (`tables.jsonl` →
`structure_model: granite_vision`), 21 × 2, the grid TableFormer gives the
born-digital page. `run.json` → `quality.text_layer` is null: there is no
font to judge. The issue: `text_quality: p1: words run together (4 runs of
18+ letters the PDF's text does not hold), e.g. unaffectedmyocardium`: OCR
left out four spaces (`differentiatingbetween`, `fosteringVTemanating`,
`intrinsicabnormalities`, `unaffectedmyocardium`; also "Thisfibrotic"). A
finding about the OCR text, which nothing else checks.

**Seen by eye, not by the check:** two tiles of the arXiv paper's Grad-CAM
grid are hidden as noise (`../noise-filter/README.md`).
