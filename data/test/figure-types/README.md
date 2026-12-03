<!-- last-reviewed: 2026-11-27 -->

# figure-types: what kind of figure a picture is

**Task.** Every picture gets one of 23 types (`ecg`, `radiograph`, `ct`,
`mri`, `ultrasound`, `angiography`, ... `bar_chart`, `kaplan_meier`,
`forest_plot`, `roc_curve`, `heatmap`, `table_image`, `other`) from
BiomedCLIP zero-shot (`docling/engines/figure_typing.py`, `FIGURE_TYPES`),
written to `figures.jsonl[*].figure_type` (+ `_confidence`, `_model`) and
`PictureItem.meta.amir__figure_type`. The figure-to-data step picks its
chart candidates by this type (`docling/engines/figure_data/eligibility.py`);
the noise filter's imaging veto reads it too
(`docling/engines/picture_filter.py`).

**The truth: labels not found.** The choice of BiomedCLIP rests on a
97-figure hand-labelled sample (cardiology case reports + medical-AI
papers), measured on 2026-10-01. Only its numbers survive:

- `.claude/AMIR_STAGE.md` line 109 (the 2026-10-01 row): Docling's generic
  `DocumentFigureClassifier-v2.5` 16.5 %; BiomedCLIP zero-shot 83.5 % top-1,
  87.6 % accepting a valid alternate, 14 ms per figure, 0.8 GB;
  Granite-Vision-4.1-4B type + description prompt 79.4 / 84.5 %, 1.1 s,
  11.3 GB; label-only prompt 80.4 / 93.8 %, 0.22 s.
- The module docstring of `docling/engines/figure_typing.py` repeats the
  BiomedCLIP and Granite-Vision numbers.

The 97 labels themselves are not in the repository, not in its history (the
commit that added the typing, `589bdbf9`, adds no data file), not under
`data/` (`data/figure-labeler-packs/*/labels/` are empty) and not in
`.claude/reference/`. Searched 2026-11-27. The sample cannot be scored
again; a new one belongs in this folder.

**Who reads a truth today.** Nothing: `tests/test_engines/test_pdf_engine.py`
(`test_pdf_engine_types_figures`) checks that types are written, not that
they are right.

**How a new truth would be scored.** One row per picture (bundle,
`self_ref`, the type a person gave, valid alternates); compare with
`figures.jsonl[*].figure_type` of a bundle converted with `--figure-types`
(the default): top-1 and top-1-or-alternate accuracy. The release set's
synthetic pictures already have that row: their truths
(`../release-set/truth/*.json` → `figures[]`: `figure_type`,
`alternate_types`) name the type each was drawn as (flow diagram, 12-lead
ECG, ROC curves, confusion-matrix heatmap, grouped bar chart, line chart
with error bars, an MRI-like phantom), and
`../release-set/tools/score_synthetic.py` scores them.

**Licence.** The papers of the 2026-10-01 sample were not recorded. The
synthetic pictures are CC0.

**Last measured.** 2026-10-01 (`.claude/AMIR_STAGE.md:109`). The showcase
paper's types are listed in `showcase/README.md` (13 of 15 right; the
same in r9, 2026-11-29). The r9 release set's synthetic pictures,
2026-11-29: 7 of 7 right on the article (the phantom as `ct`, an
alternate) and 2 of 2 on the scan (ECG, ROC curves). The r10 release set,
2026-12-03, on an RTX 5080: the same types with the same confidences.
