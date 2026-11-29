<!-- last-reviewed: 2026-11-29 -->

# Sources of the release set

Every input of `inputs/`: where it comes from, its licence, its sha256, and
what it exercises. Each input also has its licence beside it,
`inputs/<input>.license` (SPDX tags, then attribution, licence, changes), and
the full licence texts are in [`LICENSES/`](LICENSES/). Every bundle made from
an input carries the same notice in its `LICENSE.md`, which
`scripts/pipeline/convert_release_set.py` writes from the sidecar.
`check_sensitive.sh` (release-tag skill) refuses to publish an input whose
sha256 is not listed here, an input without its sidecar, a sidecar whose
licence text is not in `LICENSES/`, and a bundle without its `LICENSE.md`.

| Input | Pages | Licence | What it is |
|---|---|---|---|
| `Public-test-manuscript.pdf` | 67 | CC BY-NC-ND 4.0 | the maintainer's own paper, the manuscript of arXiv:2409.00084, without the page of authors' email addresses |
| `synthetic-two-column.pdf` | 4 | CC0 1.0 | synthetic two-column journal article, invented throughout |
| `synthetic-two-column-p2-scan.pdf` | 1 | CC0 1.0 | its page 2 as an image only |
| `synthetic-table.docx` | 1 (as PDF) | CC0 1.0 | synthetic Word table with merged header cells |

4 inputs, 73 pages. Until 2026-11-29 the set held four third-party
open-access papers (BMC, PLOS ONE, arXiv, a Word table made from an MMWR
report). They left it for licence safety: the arXiv paper's chest
radiographs come from a dataset whose licence its CC BY does not cover.
They are kept for private tests in `data/private-test-set/`, which git
ignores; the synthetic inputs stand in for what they exercised and the
maintainer's paper does not.

## Public-test-manuscript.pdf

- **Work:** Safavi-Naini SAA, Ali S, Shahab O, Shahhoseini Z, Savage T,
  Rafiee S, Samaan JS, Al Shabeeb R, Ladak F, Yang JO, Echavarria J, Babar S,
  Shaukat A, Margolis S, Tatonetti NP, Nadkarni G, El Kurdi B, Soroush A.
  *Vision-Language and Large Language Model Performance in
  Gastroenterology: GPT, Claude, Llama, Phi, Mistral, Gemma, and Quantized
  Models.* The authors' manuscript of arXiv:2409.00084
  (https://arxiv.org/abs/2409.00084), exported from Word on 2024-09-04.
  Published as npj Digital Medicine 8, 797 (2025),
  https://doi.org/10.1038/s41746-025-02174-0.
- **Licence:** CC BY-NC-ND 4.0 (© The Author(s)), as on arXiv and in npj
  Digital Medicine. Non-commercial use only; shared unchanged, in whole or
  in part, with its notice.
- **Changes (2026-11-29, for the first author, a copyright holder):** page 2
  of 68 removed (the "Author details" table: each author's email, ORCID,
  degree, affiliation); the two correspondence email addresses on page 1
  and on page 34 (now 33) removed from the text layer (PyMuPDF 1.26.3
  redaction, which deletes the glyphs; images and line art untouched); the
  12 `mailto:` links removed; unreferenced objects dropped on save. Checked
  afterwards: no email address and no "mailto" in the extracted text nor in
  a fully decompressed copy of the file; the text of every other page is
  word for word the manuscript's; fonts and images are the same.
- **The same file** is `showcase/Public-test-manuscript.pdf` (git stores it
  once).
- **Exercises:** a long single-column manuscript exported from Word, with a
  supplement; 15 figures (bar charts, dot plots, line charts, flow diagrams,
  heatmaps), 16 tables (wide, long, sparse, one printed as an image, routed
  to Granite-Vision); the figure-to-data candidates of the showcase.
- **sha256:** `d1929f919daaaab8818b792a126283b26ec2fa4639bbf947d56f1ca6d1dc3033`
  (4,012,105 bytes).

## The synthetic inputs

Made by [`tools/make_synthetic.py`](tools/make_synthetic.py) on
2026-11-29, from fixed seeds; the same bytes come out again with the same
LibreOffice (24.2.7.2), Liberation fonts and Python packages (its docstring
gives the commands and what it fixes in LibreOffice's output). Every name,
affiliation, number, result, reference, logo and badge is invented; the
journal, the "Synthetic Journal of Cardiac Testing", is fictional; the only
address is at the reserved domain `example.org`. Each page carries a
"SYNTHETIC TEST DOCUMENT" banner, and each file says so in its metadata.
CC0 1.0: no conditions.

Because the documents were drawn from their data, their truths are exact:
[`truth/`](truth/README.md) holds, per input, the counts, every chart's
plotted values, every table's grid with its spans, the intended figure
types and the pictures meant to be hidden as noise.

### synthetic-two-column.pdf

- **What:** a 4-page A4 article, *Detecting reduced left ventricular
  ejection fraction from the 12-lead electrocardiogram: two invented scores
  in a synthetic cohort*, built as a Word file with python-docx and printed
  to PDF by LibreOffice (born digital, a text layer).
- **Exercises:**
  - a one-column title block, then a two-column body with numbered sections
    and references (stands in for the BMC and IEEE-style arXiv papers);
  - a masthead logo and two badges ("OPEN ACCESS", "VERSION CHECK"), drawn
    by the script and imitating no real mark, for the noise filter;
  - 7 figures: a CONSORT-like flow diagram, a 12-lead ECG, two ROC curves,
    a confusion-matrix heatmap with counts, a grouped bar chart with value
    labels, a line chart with error bars, a Shepp–Logan phantom shown as an
    MRI-like image (figure typing; figure-to-data with exact values);
  - 3 tables, one of them 45 × 9 with spanning headers in a one-column
    section, as journals print wide tables.
- **sha256:** `a4fc6326c16b026a2510a4cd53b926196146e9ce827e17f7873de60ed8013ebd`
  (803,056 bytes).

### synthetic-two-column-p2-scan.pdf

- **What:** page 2 of the article rasterised at 200 dpi greyscale, turned
  0.4° and lightly noised from a fixed seed, saved as one JPEG page with
  fixed metadata: no text layer, no fonts.
- **Exercises:** the OCR path and image-only tables (Tables 1 and 2), the
  ECG and ROC figures as they look on a scan (stands in for the BMC page-4
  image). Its truth adds the page's own text for scoring OCR.
- **sha256:** `c7f81482cd754ed00f294a16ff51e80704898183bb6f028683928d9957ac1a32`
  (615,228 bytes).

### synthetic-table.docx

- **What:** a Word file with one table of an invented survey: "Survey year"
  spanning all three header rows, a group header over four columns, two
  sub-group headers over two each, 7 rows of "estimate (95% CI)" values,
  three footnotes and a source line.
- **Exercises:** the Word → LibreOffice → PDF path of `amir-batch`
  (`_converted/synthetic-table.pdf`) and a table whose true grid is known,
  merged cells included (stands in for the MMWR table).
- **sha256:** `432666e9ece7d1bfe83844bc396ba2ee9f3210f67720abc98515e8755e9d6e5f`
  (36,992 bytes).
