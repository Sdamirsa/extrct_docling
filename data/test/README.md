<!-- last-reviewed: 2026-11-27 -->

# data/test/

The real test material of this project: what each task of the engine is
scored against, one folder per task, and the release set that every release
converts. Unlike the rest of `data/`, this folder is tracked by git.

The truths of past measurements stay where those measurements recorded them
(mostly `docs/mini-bench/`): 57 tracked files name paths under
`docs/mini-bench/` (13 of them outside it, `git grep -l docs/mini-bench`),
so moving the truths would break recorded evidence and copying them would
let two versions drift. Each task
folder holds an **index card** (`README.md`) instead: what the truth is,
where it lives, how big it is, which code reads it, how to score against it,
the licence of the papers it comes from, and where the last measurement is.
A new truth is written into its task folder here.

| Folder | Task | Truth | Size |
|---|---|---|---|
| [`figure-to-data/`](figure-to-data/README.md) | the numbers behind a chart | `extrct.figure-data/1` JSON per figure, in `docs/mini-bench/chart-to-data/` and `tests/data/figure_data/` | 15 figures (560 values); 6 showcase figures (573 values) + a 60-value sample; 5-figure smoke set |
| [`figure-panels/`](figure-panels/README.md) | cutting a figure into its charts | one box per chart, 0-1000 grid | 51 figures, 236 charts |
| [`figure-types/`](figure-types/README.md) | figure typing (BiomedCLIP) | a 97-figure hand-labelled sample: **labels not found** | numbers only |
| [`noise-filter/`](noise-filter/README.md) | hiding logos, badges, banners | 68 pictures labelled by eye: **labels not found** | numbers only, encoded in the code and tests |
| [`tables/`](tables/README.md) | table structure and cell text | no cell-level hand truth; 4 showcase tables by eye; the PDF's own words per table box | |
| [`text-layer/`](text-layer/README.md) | the text of the page | no hand truth: the PDF's own text layer, through `check.json` | every bundle |
| [`structure/`](structure/README.md) | furniture, captions, headings, levels | rules + unit tests on built documents | 11 + 1 tests |
| [`release-set/`](release-set/README.md) | the whole conversion, release to release | the maintainer's own paper + 3 synthetic inputs with exact truths (`release-set/truth/`); one conversion per release | 73 pages, converted by r9 and r10 |

## Licences, in short

- **Release set:** the maintainer's paper under CC BY-NC-ND 4.0 and three
  synthetic inputs under CC0 1.0; every input has its licence beside it
  (`inputs/<input>.license`, texts in `release-set/LICENSES/`), every bundle
  its `LICENSE.md`. Per file:
  [`release-set/SOURCES.md`](release-set/SOURCES.md). The third-party papers
  it held until 2026-11-29 are in `data/private-test-set/`, git-ignored.
- **Showcase paper** (`showcase/Public-test-manuscript.pdf`, arXiv:2409.00084 /
  npj Digit Med 8, 797; without the page of authors' email addresses):
  CC BY-NC-ND 4.0 (`showcase/LICENSE`).
- **aca papers** (`data/aca-papers/`, 18 papers on medical AI agents and 5
  supplements) and **nirct papers** (`data/nirct_*`, trial papers): not
  openly licensed. Only numbers derived from them (truth values, boxes,
  counts) are in git; their figure images and page renders are not
  (`docs/mini-bench/chart-to-data/figures/` and
  `round-4-plus-splitter/figures/` are git-ignored).

## Paths written before 2026-11-27

`data/` was called `samples/` until 2026-11-27. Truth files and test sets
written before then name their bundles and PDFs as `samples/...`
(`docs/mini-bench/chart-to-data/testset.json`,
`tests/data/figure_data/testset-5.json`); read them as `data/...`. They are
records and stay as written.
