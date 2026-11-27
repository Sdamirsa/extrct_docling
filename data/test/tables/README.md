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
| Grid size of 4 tables of the showcase paper, by eye | `showcase/README.md`, section "Tables" (table 3: 8 × 11; 14: 8 × 3; 15: about 10 × 8; 17: about 9 columns) | 4 tables | hand truth, dimensions only |
| The PDF's own words in each table's box | computed per bundle into `check.json` → `tables` (`count`, `by_structure_model`, `low_recall`, `degenerate`) by `docling/engines/export_check.py` | every table | automatic: word recall, not structure |
| Structure judged by eye on 22 tables (TableFormer better in 11, Granite-Vision in 1, both right in 9, mixed in 1) | numbers in `.claude/reference/quality/2026-11-20-r5-bundles-tables-and-text.md` §1; per-table verdicts not kept ("Agent scripts and outputs were in the session's scratch folder and are not kept") | 22 tables | hand check, **labels not found** |
| Upstream Docling's table ground truth | `tests/data/pdf/groundtruth/` (and the other `tests/data/*/groundtruth/`), regenerated for docling-parse 7.28 in commit `8af5b194` | upstream's test PDFs | Docling's regression data, not this project's |
| The Word table of the release set | `data/test/release-set/inputs/mmwr-mm7302a1_table1.docx`, made from the MMWR web page's table | 1 table: 3 header rows + 7 rows × 5 columns, merged header cells | the input is its own truth; no truth file written yet |

**Who reads it.** `check_bundle` (`docling/engines/export_check.py`,
`_check_tables`) for `check.json`; `tests/test_engines/test_export_check.py`
(`test_check_reports_a_missing_html_item_an_empty_chunk_and_a_degenerate_table`)
on a built bundle. Upstream's tests (`tests/test_e2e_conversion.py` and
others) compare against `tests/data/pdf/groundtruth/`.

**How to score.** Today: read `check.json` → `tables.low_recall` and
`degenerate` per bundle (`uv run --no-sync amir-batch <pdfs> -o <out>
--check-only` rewrites it), and compare the showcase grids by eye with
`tables.jsonl` (`num_rows`, `num_cols`). A cell-level truth (rows, columns,
spans, cell text per table) would go in this folder; the release set's
tables are openly licensed (BMC 1, PLOS ONE 1, arXiv 5, the Word table 1,
and BMC's table again as an image on the image-only page, in r9).

**Licence.** Showcase paper: CC BY-NC-ND 4.0. The 22 judged tables were on
pages of the trial papers of the r5 bundles (not openly licensed).
Upstream's test data is distributed with upstream Docling (not checked
here).

**Last measured.** r5 bundles of 65 trial papers and supplements (1,705
tables) and 23 aca papers (135 tables), 2026-11-20, in the report above; showcase grids, r7, in `showcase/README.md`; the release
set's r9 `check.json` files (`../release-set/conversions/2.131.0-r9/*/check.json`):
9 tables, no table issue: 8 by TableFormer, and the image-only page's by
Granite-Vision (21 × 2, the same grid TableFormer gives the born-digital
page); one arXiv table (`#/tables/2`) holds 0.914 of its box's words and
keeps the PDF text beside its grid.
