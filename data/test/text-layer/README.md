<!-- last-reviewed: 2026-11-27 -->

# text-layer: does the bundle hold the text the page prints?

**Task.** Every word a born-digital PDF prints should reach the bundle's
exports (`<stem>.html`, `<stem>.md`, `chunks.jsonl`) once, spelled as
printed: no lost pages, no glyph-number garbage, no fused or split words.

**The truth: no hand truth.** The reference is the PDF's own text layer,
read through pdfium with fonts read by glyph number decoded
(`docling/engines/text_repair.py`, `pdf_page_texts`;
`docling/utils/text_layer.py`). `check_bundle`
(`docling/engines/export_check.py`) measures every bundle against it and
writes `check.json`; nothing is labelled by hand. Its blocks:

| Block | Measures | Flags (constants in `export_check.py`) |
|---|---|---|
| `page_recall` | words of each page's text layer (a multiset, hyphenation removed) found in the exports | page under 0.90 (`PAGE_RECALL_MIN`) or 50+ lost words, document under 0.97 |
| `uncovered_text` | printed words whose letters lie in no item box of their page | over 5 % or 30+ words on pages of 30+ words |
| `html_coverage` | every `document.json` item tagged once in the HTML | a missing, duplicated or phantom item |
| `export_fidelity` | html / md / chunks hold the body words of `document.json` | under 0.99 (`EXPORT_FIDELITY_MIN`) |
| `ligature_splits` | "speci fi city"-style splits left in an export | any |
| `text_layer` | pages decoded from glyph numbers; pages with no readable text (OCR reads them, nothing to check against) | an unreadable page |
| `text_quality` | pages with fused words, look-alike letters or unmapped glyph-number characters (`docling/utils/parser_repair.py`) | any such page |

A page without a text layer (a scan) has no reference: its OCR text is not
checked by `check.json`. The release set's
`synthetic-two-column-p2-scan.pdf` (page 2 of the synthetic article
rasterised, `../release-set/SOURCES.md`) is that case, and its truth
(`../release-set/truth/synthetic-two-column-p2-scan.json` → `page_text`, the
born-digital page's own text) is the reference for its OCR.

**Who reads it.** `amir-batch` writes `check.json` after each conversion
and prints its summary line; `amir-batch <pdfs> -o <out> --check-only`
rewrites it for existing bundles. Tests: `tests/test_engines/test_export_check.py`
(8 tests, on `tests/data/pdf/sources/2305.03393v1-pg9.pdf` and
`normal_4pages.pdf`), `tests/test_engines/test_text_layer.py` (6),
`tests/test_engines/test_parser_repair.py` (6). Investigation scripts:
`scripts/text_quality/compare_parsers.py` (docling-parse's own lines on
chosen pages, per version) and `scripts/text_quality/inspect_parser_faults.py`
(which pages of which bundles the parser repair changes).

**How to score.** Convert, then read `check.json` (`ok`, `issues`, the
blocks above); across releases, diff the release set's
`conversions/<v>/<id>/check.json` (`../release-set/README.md`).

**Licence.** Nothing stored here; the measurements run on any PDF.

**Last measured.**

- r9 release set, 2026-11-29
  (`../release-set/conversions/2.131.0-r9/*/check.json`): every bundle
  `ok`; the maintainer's paper: document recall 0.9976 over 60 checked
  pages, lowest page 29 at 0.9485, every HTML item tagged once, chunks hold
  0.9995 of the words. The synthetic scan: no text layer, so no `check.json`
  reference; against its truth's `page_text`, OCR (RapidOCR) holds 506 of
  the 530 words of 3+ letters (0.955), most of the misses in the running
  header; `text_quality` flags no fused words.
- r10 release set, 2026-12-03, on the other machine
  (`../release-set/conversions/2.131.0-r10/*/check.json`): each
  `check.json` equal to r9's field for field but for the release's name and
  the paper's HTML items (2,045 for 2,047: the machines differ by two text
  items); the scan's OCR again 506 of 530 words.
- The third-party release set of 2026-11-27, now private
  (`data/private-test-set/conversions/2.131.0-r9/`, git-ignored): document
  recall 0.9951 to 1.0, lowest page 0.9712 (PLOS ONE p11); the image-only
  BMC page's OCR text had 4 fused runs flagged by `text_quality`
  ("unaffectedmyocardium").
- The sample sets (416 bundles, r7 / r8; docling-parse 7.20 against 7.28):
  `.claude/reference/quality/2026-11-25-parser-faults-and-upgrade-plan.md`
  §8-§9.
- r5 bundles, tables and text:
  `.claude/reference/quality/2026-11-20-r5-bundles-tables-and-text.md`.
