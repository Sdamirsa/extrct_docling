<!-- last-reviewed: 2026-11-27 -->

# noise-filter: logos, badges and banners kept out of the text

**Task.** `docling/engines/picture_filter.py` marks a picture as noise
(`figures.jsonl[*].is_noise`, `noise_reason`) when Docling's generic
classifier calls it a logo, icon, bar code, ... (only below 5 % of the page
area, `DEFAULT_MAX_CLASSIFIER_NOISE_AREA`) or when the same box repeats on 3
or more pages (`DEFAULT_REPEAT_THRESHOLD`). A BiomedCLIP imaging type at 0.9
or more (`IMAGING_VETO_CONFIDENCE`; `ecg` and `nuclear_medicine` excluded)
overrules a classifier noise label. Noise pictures are left out of the
markdown and chunks and kept, marked, in the HTML.

**The truth: labels not found.** Two hand checks set the thresholds; only
their numbers survive:

- 2026-11-03, `.claude/Project-log.jsonl` line 5 and `.claude/AMIR_STAGE.md`
  (2026-11-03 row on `<stem>.html`): all 68 pictures the classifier hid in 37
  papers were labelled by eye. 6 were content (echo frames inside a composite
  figure, scored `ultrasound` 0.95 or more), 62 badges or logos. The veto
  above un-hides exactly the 6 and none of the 62 (a QR code scored
  `ultrasound` 0.85; Springer logos `ecg` 1.00; a "Check for updates" badge
  `nuclear_medicine` 0.93).
- 2026-10-01, `.claude/AMIR_STAGE.md` (row "Noise filter area guard"): all
  43 true logos, badges and QR codes across 25 papers were at most 1.65 % of
  the page; a page-wide 3-D CT rendering (8.2 %) had been hidden as `icon`.

The per-picture labels of either check are not in the repository, its
history or `data/` (searched 2026-11-27). What they decided is encoded in
the code (the comment above `IMAGING_VETO_CONFIDENCE`) and in two tests of
`tests/test_engines/test_pdf_engine.py`:
`test_classifier_noise_ignores_large_pictures` and
`test_confident_medical_image_overrules_classifier_noise_label` (built
pictures, not the labelled ones).

**How a new truth would be scored.** One row per picture (bundle,
`self_ref`, noise or content by eye); compare with `figures.jsonl[*].is_noise`:
content hidden (the costly error) and noise shown, counted separately.

**A first exact truth (2026-11-29).** The release set's synthetic article
(`../release-set/truth/synthetic-two-column.json` → `noise[]` and
`figures[*].is_noise`) has 3 noise pictures on page 1, a masthead logo and
two badges ("OPEN ACCESS", "VERSION CHECK"), drawn by its script and
imitating no real mark, and 7 content pictures; the scan of its page 2 has
2 content pictures. `../release-set/tools/score_synthetic.py` compares
them with `figures.jsonl[*].is_noise`.

**What the release set shows (r9, 2026-11-29).** The synthetic article: the
3 noise pictures hidden (the generic classifier calls all three `logo`), the
7 content pictures shown; the scan: both shown; the maintainer's paper: no
picture hidden, none to hide (15 figures). The r10 release set
(2026-12-03, converted on another machine) hides and shows the same
pictures, each for the same reason.

**Seen on the third-party set, now private (r9, looked at 2026-11-27,
`data/private-test-set/`).** Logos and badges of BMC and PLOS ONE hidden,
all right. In the arXiv paper 2 of 17 pictures hidden, and **both are
content**: two tiles of its grid of Grad-CAM heatmaps over chest
radiographs. The generic classifier calls them `icon`, BiomedCLIP
`heatmap` at 0.97, and `heatmap` is not in `IMAGING_FIGURE_TYPES`, so the
veto does not apply.

**Licence.** The 37 and 25 papers were the aca and earlier sample sets, not
openly licensed; nothing of them is stored.

**Last measured.** 2026-11-03 (the veto, above).
