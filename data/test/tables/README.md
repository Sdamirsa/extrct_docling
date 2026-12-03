<!-- last-reviewed: 2026-11-27 -->

# tables: structure and cell text

**Task.** Each table's grid comes from TableFormer (cell text from the PDF)
when its box holds PDF text, else from Granite-Vision 4.1-4B (cells retyped
from the image); routing since r7 (`granite_vision_tables` on by default,
`tables.jsonl[*].structure_model` names the model). A table whose cells hold
under 95 % of the words the PDF prints in its box keeps that text beside the
grid (`TABLE_TEXT_MIN_RECALL` in `docling/engines/text_repair.py`).

**The truth: no cell-level hand truth exists.** What there is:

| What | Where | Size | Kind |
|---|---|---|---|
| Every cell of the release set's 6 synthetic tables | `data/test/release-set/truth/*.json` → `tables[]`: the grid (header rows first), merged spans, footnotes; the synthetic article's Tables 1-3 (10 × 3, 4 × 5, 45 × 9 with spanning headers), the same Tables 1-2 on the image-only scan, the Word file's table (10 × 5, 4 spans) | 6 tables, 555 cells | exact: the documents were drawn from these grids |
| Grid size of 4 tables of the showcase paper, by eye | `showcase/README.md`, section "Tables" (in `tables.jsonl` order since 2026-11-29: table 2: 8 × 11; 13: 8 × 3; 14: about 10 × 8; 16: about 9 columns) | 4 tables | hand truth, dimensions only |
| The PDF's own words in each table's box | computed per bundle into `check.json` → `tables` (`count`, `by_structure_model`, `low_recall`, `degenerate`) by `docling/engines/export_check.py` | every table | automatic: word recall, not structure |
| Structure judged by eye on 22 tables (TableFormer better in 11, Granite-Vision in 1, both right in 9, mixed in 1) | numbers in `.claude/reference/quality/2026-11-20-r5-bundles-tables-and-text.md` §1; per-table verdicts not kept ("Agent scripts and outputs were in the session's scratch folder and are not kept") | 22 tables | hand check, **labels not found** |
| Upstream Docling's table ground truth | `tests/data/pdf/groundtruth/` (and the other `tests/data/*/groundtruth/`), regenerated for docling-parse 7.28 in commit `8af5b194` | upstream's test PDFs | Docling's regression data, not this project's |

**Who reads it.** `check_bundle` (`docling/engines/export_check.py`,
`_check_tables`) for `check.json`; `tests/test_engines/test_export_check.py`
(`test_check_reports_a_missing_html_item_an_empty_chunk_and_a_degenerate_table`)
on a built bundle. Upstream's tests (`tests/test_e2e_conversion.py` and
others) compare against `tests/data/pdf/groundtruth/`.

**How to score.** Today: read `check.json` → `tables.low_recall` and
`degenerate` per bundle (`uv run --no-sync amir-batch <pdfs> -o <out>
--check-only` rewrites it), and compare the showcase grids by eye with
`tables.jsonl` (`num_rows`, `num_cols`). The synthetic tables are scored
cell by cell: `uv run --no-sync python
data/test/release-set/tools/score_synthetic.py
data/test/release-set/conversions/<v> data/test/release-set/truth` pairs
each truth table with a converted one (by page and "Table N" caption) and
counts the cells whose text equals the truth's at the same row and column,
strictly and with dashes and the space before a footnote marker forgiven.

**Licence.** Showcase paper: CC BY-NC-ND 4.0. The 22 judged tables were on
pages of the trial papers of the r5 bundles (not openly licensed).
Upstream's test data is distributed with upstream Docling (not checked
here).

**Last measured.** r5 bundles of 65 trial papers and supplements (1,705
tables) and 23 aca papers (135 tables), 2026-11-20, in the report above; showcase grids, r9, in `showcase/README.md`.

The r9 release set against the synthetic truths (2026-11-29; every
`check.json` without a table issue); the r10 release set (2026-12-03, on
an RTX 5080, the default's two models from one copy of Granite-Vision)
scores the same in every row:

| Table | Model | Shape | Cells right | Forgiving dashes and marker spaces |
|---|---|---|---|---|
| article Table 1 (10 × 3) | TableFormer | ✅ | 28 / 30 | 30 / 30 |
| article Table 2 (4 × 5) | TableFormer | ✅ | 17 / 20 | 20 / 20 |
| article Table 3 (45 × 9, spanning headers) | TableFormer | ✅ | 373 / 405 | 374 / 405 |
| scan Table 1 (image only) | Granite-Vision | ✅ | 30 / 30 | 30 / 30 |
| scan Table 2 (image only) | Granite-Vision | ✅ | 19 / 20 (one digit: 0.95 for 0.96) | 19 / 20 |
| Word table (10 × 5, 4 spans) | TableFormer | ✅ | 11 / 50 | 48 / 50 |

What the misses are, none of which the self-check sees:

- **The last rows of a long table misaligned.** In article Table 3, rows S39 to
  S42 slip: S39 moves down a row (one of its cells stays behind), S40 and
  S41 are merged into one row ("S40 S41", "14 13", ...) and S42 into the
  pooled "All sites" row. The grid keeps its 45 × 9 shape and every word
  stays in the box, so `check.json` passes.
- **A header that spans header rows loses its upper rows.** "Site",
  "Region", "n", "Age" and "Female, %" span both header rows of Table 3,
  and "Survey year" spans all three of the Word table; each is recorded in
  the last header row only, and the rows above are empty there. Related:
  the chunker leaves a corner header out of its rows (seen on the MMWR
  table, now private).
- **En dashes read as hyphens.** TableFormer's cells from the text layer
  give "88-112" for "88–112" (6 cells of the article); Granite-Vision on
  the scan keeps the en dash.
- **The Word route puts a space before a superscript footnote marker**
  ("School days †"): with its dashes, that is all that differs in 37 of
  the Word table's 50 cells.

The third-party release set of 2026-11-27, now private
(`data/private-test-set/conversions/2.131.0-r9/`, git-ignored): 9 tables,
no table issue; one arXiv table held 0.914 of its box's words.
