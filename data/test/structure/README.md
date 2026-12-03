<!-- last-reviewed: 2026-11-27 -->

# structure: where each element of a paper sits

**Task.** The structure pass (`docling/engines/structure.py`,
`structure_document`, `quality_report`) runs before every export: repeated
lines become page headers and footers, caption-like lines become captions
tied to their table or figure, standard section names left as paragraphs
become headings, the title is found, heading levels are set, every item gets
a role and links (`structure.json`, `run.json` → `quality`). Watermarks are
kept out of the text in the layout stage
(`docling/utils/layout_postprocessor.py`).

**The truth: rules and unit tests, no labelled papers.**

- The rules:
  [`.claude/reference/structure/RULES.md`](../../../.claude/reference/structure/RULES.md)
  (order of the pass, heading levels, roles, quality warnings, watermarks).
  `STRUCTURE_VERSION` (`docling/engines/structure.py`, today `"1"`) names the
  rule set and is bumped when a label, level or link can come out
  differently.
- The tests that hold each rule, on documents built in the test:
  `tests/test_engines/test_structure.py` (11 tests: furniture, levels from
  numbering and lettered appendices, headings set alike, structured
  abstracts, caption lines, the title, standard section names, text packed
  into a few blocks, `structure.json` round trip, heading type read from a
  PDF) and `tests/test_watermark_overlay.py` (1 test: a diagonal watermark
  stays out of the text).
- Where the rules came from: a downstream extraction pipeline's findings on
  18 papers (2026-11-16, per RULES.md); the watermark rule was checked A/B on
  52 PDFs (50 unchanged, the two watermarked ones fixed; RULES.md and
  `.claude/issues-with-docling/watermark-cell-swallows-page.md`). Those
  papers' per-item labels are not stored.

**Who reads it.** The tests above (`uv run --no-sync pytest
tests/test_engines/test_structure.py tests/test_watermark_overlay.py -q`);
`check_bundle` reports the structure block of `check.json` (`pages`,
`body_text_items`, `section_headers`, `warnings`; only `no_headings` on a
paper of more than 5 pages is an issue).

**How to score.** Run the tests; on real papers, read `structure.json`
(`outline`: level, number, title, page per heading) and `run.json` →
`quality.warnings`, and compare a release's against the previous one on the
release set (`diff` of `conversions/<v>/<id>/structure.json`). A labelled
truth (headings with their levels, captions with their float, per paper)
would go in this folder; the release set's inputs can be published, and
the synthetic ones' captions are in their truths
(`../release-set/truth/`).

**Licence.** The tests' documents are built in code; nothing from a paper.

**Last measured.** The r9 release set, 2026-11-29: every bundle's
`check.json` structure block has no issue
(`../release-set/conversions/2.131.0-r9/*/check.json`); every caption of
the synthetic article was found at its picture or table (10 pictures, 3
tables, paired with the truth by page and caption). The r10 release set,
2026-12-03, on the other machine: the same, each `check.json` equal to
r9's field for field but for the release's name.
