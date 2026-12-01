# data/

Local working sets: input PDFs and the bundles `amir-batch` wrote for them.
Most papers here are not ours to publish, so `data/` is git-ignored except
this README, `.gitignore` and `test/` (see `.gitignore`). The sets are
moving to a repository of their own (`.claude/STATUS.md`).

`test/` is tracked: the truths the engine is scored against and the release
set with one conversion per release. Its own [README](test/README.md) says
what each part is and how to use it.

`amir-batch` writes to `data/out/` when no `-o` is given. For the commands
(conversion, `--check-only`, the figure-to-data step, the files of a bundle)
see [RUN.md](../RUN.md).

## Layout (2026-11-30)

| Folder | What |
|---|---|
| `aca-papers/` → `aca-papers_out/` | 23 PDFs (18 papers, 5 supplements) → 23 bundles |
| `archived/` | earlier sets (`14v1_for_aca`, `4new_for_aca`, `supp_for_aca`, `S_20pdfs`, the first test PDFs) and outputs of earlier releases, kept as they were |
| `figure-labeler-packs/` | packs made by `tools/figure-labeler/pack.py` |
| `round-4-showcase/` | the four figure-reading methods run on `showcase/Public-test-manuscript.pdf` (2026-11-19, the paper's 68-page version) |
| `private-test-set/` | the third-party open-access papers the public release set held until 2026-11-29 (BMC, PLOS ONE, arXiv, an MMWR table), their sources and r9 conversions: for our own tests, never pushed (its `README.md`) |

A Word or ZIP input is turned into PDFs under `<set>_out/_converted/`. Each
`*_out/` folder also holds one page, `pipeline_extrct_docling-<version>.html`
(`<version>`: the newest release whose code touched the folder), and the
folder's `one-time-fixes.json` when changes were made to its bundles after
their conversion; writing the page removes the folder's older ones
([RUN.md § The pipeline page of an output folder](../RUN.md#the-pipeline-page-of-an-output-folder)).
`aca-papers_out/` holds its one page (r9, drawn 2026-12-01). Its bundles were
converted by r7 (21) and r8 (2); on 2026-12-01 r9's code wrote their exports
again and checked them, without converting a page or reading a figure again
(the sixth entry of its `one-time-fixes.json`).

The two trial sets left this checkout on 2026-11-30, each with its one
page and its `one-time-fixes.json`: `nirct_validation22/` →
`nirct_validation22_out/` (61 PDFs, a Word file, a ZIP and `FILES.csv` →
67 bundles, page r8) and `nirct_remaining127_pdfs/nirct_remaining127/` →
`nirct_remaining127_out/` (316 PDFs, 5 Word files or ZIPs and `FILES.csv`
→ 326 bundles, page r9). Their earlier outputs stay in
`archived/r7_before_r8/`.

## Paths recorded before 2026-11-27

This folder was called `samples/` until 2026-11-27. Bundles made before then
record their input in `run.json` as `samples/<set>/...` (or
`samples/<set>_out/_converted/...` for a Word or ZIP input); the same file is
now `data/<set>/...`. Those records stay as written: they say where the PDF
was when it was converted.

To re-check such a bundle, pass the PDFs again, so the recorded path is not
used:

```bash
uv run --no-sync amir-batch data/<set> -o data/<set>_out --check-only
```

`amir-figdata prepare`, `step` and `embed` (and `tools/figure-labeler/pack.py`)
fall back to the recorded path; give them the PDF folder with
`--pdf-dir data/<set>`.
