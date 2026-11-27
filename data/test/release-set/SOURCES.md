<!-- last-reviewed: 2026-11-27 -->

# Sources of the release set

Every input of `inputs/`: where it comes from, under which licence (with the
licence's own words), what it is and what it exercises. Downloaded each into
an empty folder of its own, `file` type and sha256 checked against the
expected value, then copied here. Fetched 2026-11-27.

| Input | Pages | Licence | Status |
|---|---|---|---|
| `bmc-s12872-024-03959-z.pdf` | 5 | CC BY 4.0 | in `inputs/`, converted (r9) |
| `plos-one-0292694.pdf` | 11 | CC BY 4.0 | in `inputs/`, converted (r9) |
| `arxiv-2410.15437v1.pdf` | 6 | CC BY 4.0 | in `inputs/`, converted (r9) |
| `bmc-s12872-024-03959-z-p4-image.pdf` | 1 | CC BY 4.0 (adaptation) | in `inputs/`, converted (r9); page 4 of the BMC paper rasterised, made here |
| `mmwr-mm7302a1_table1.docx` | 1 (as PDF) | US public domain | in `inputs/`, converted (r9); made here, in place of PLOS ONE's S1 Table |
| `mmwr-mm7302a1.pdf` | 5 | US public domain | **optional**, not in the set: the maintainer can add it by browser download (below) |

The set is 5 inputs, 24 pages.

## bmc-s12872-024-03959-z.pdf

- **Title:** Arrhythmogenic right ventricular cardiomyopathy with sustained
  ventricular tachycardia: a case report.
- **Authors, journal:** Ying Ban, Feng-juan Yao, Wei Li. BMC Cardiovascular
  Disorders (2024) 24:284; online 2024-05-30.
- **DOI:** https://doi.org/10.1186/s12872-024-03959-z (PMID 38816798,
  PMC11137877).
- **Fetched from:** https://link.springer.com/content/pdf/10.1186/s12872-024-03959-z.pdf,
  the `citation_pdf_url` of the article page the DOI resolves to.
- **Licence:** CC BY 4.0, http://creativecommons.org/licenses/by/4.0/.
  Page 1 of the PDF: "© The Author(s) 2024. Open Access This article is
  licensed under a Creative Commons Attribution 4.0 International License,
  which permits use, sharing, adaptation, distribution and reproduction in
  any medium or format, as long as you give appropriate credit to the
  original author(s) and the source, provide a link to the Creative Commons
  licence, and indicate if changes were made."
- **Pages, layout:** 5, 595 × 794 pt, Springer BMC two-column, born digital
  (Adobe PDF Library 17.0).
- **Exercises:** a two-column clinical case report; clinical images (ECG,
  echocardiography, cardiac MRI) for figure typing; one table; a journal logo
  and a "Check for updates" badge for the noise filter.
- **sha256:** `b9a3e811a32da3ff211252597ea4b879f6ea4b4e9455ad685dd14b19dcc877c8`
  (1,259,251 bytes).

## plos-one-0292694.pdf

- **Title:** Two–Dimensional and Doppler trans-thoracic echocardiographic
  patterns of suspected pediatric heart diseases at Tibebe—Ghion specialized
  Teaching Hospital and Adinas General Hospital, Bahir Dar, North-west
  Ethiopia:–An experience from an LMIC (punctuation as printed).
- **Authors, journal:** Tesfaye Taye Gelaw, Amare Aschalew Yehuala, Senay
  Zerihun Mengste, Yalemwork Anteneh Yimer, Habtamu Bayih Engida, Abiot
  Tefera Alem. PLOS ONE 19(3): e0292694, published 2024-03-11.
- **DOI:** https://doi.org/10.1371/journal.pone.0292694 (PMID 38466681,
  PMC10927071).
- **Fetched from:** https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0292694&type=printable.
- **Licence:** CC BY 4.0; the article page links
  https://creativecommons.org/licenses/by/4.0/. Page 1 of the PDF:
  "Copyright: © 2024 Gelaw et al. This is an open access article distributed
  under the terms of the Creative Commons Attribution License, which permits
  unrestricted use, distribution, and reproduction in any medium, provided
  the original author and source are credited."
- **Pages, layout:** 11, US letter, one text column beside a margin column
  (citation, copyright, funding on pages 1-2), born digital (PDFlib+PDI 9.3).
- **Exercises:** a single-column layout with a side column; a long table
  (41 rows × 9 columns); a flow diagram and a bar chart; PLOS ONE logo,
  "Check for updates" and "OPEN ACCESS" badges for the noise filter.
- **sha256:** `6ce1e1c808a9d616689d43d1c447b79190da14ae0cd6921157b7acb80c6245d8`
  (1,098,648 bytes).

## arxiv-2410.15437v1.pdf

- **Title:** AttCDCNet: Attention-enhanced Chest Disease Classification
  using X-Ray Images.
- **Authors:** Omar H. Khater, Abdullahi S. Shuaib, Sami Ul Haq, Abdul
  Jabbar Siddiqui. arXiv:2410.15437v1 [eess.IV], submitted 2024-10-20.
- **URL:** https://arxiv.org/abs/2410.15437v1; fetched from
  https://arxiv.org/pdf/2410.15437v1.
- **Licence:** CC BY 4.0. The abs page's licence link (`<div
  class="abs-license">`, "view license", titled "Rights to this article")
  points to http://creativecommons.org/licenses/by/4.0/. The PDF itself
  states no licence.
- **Pages, layout:** 6, A4, IEEE-style two-column preprint from LaTeX
  (pdfTeX-1.40.25).
- **Exercises:** a LaTeX two-column paper; 5 tables; 17 pictures: ROC
  curves, confusion-matrix heatmaps, bar charts (figure-to-data candidates)
  and a grid of Grad-CAM maps over chest radiographs (two of whose tiles r9
  hides as noise, see `../noise-filter/README.md`).
- **sha256:** `7fafb7ee6e317cbd94af1935bdf26a5e79388915735a14f579458f9f97b6375d`
  (5,516,946 bytes; over the 5 MB limit of `check-added-large-files`, which
  exempts `data/test/` in `.pre-commit-config.yaml`).

## mmwr-mm7302a1_table1.docx (made here)

- **Why this file.** The plan's Word input was PLOS ONE 0292694's S1 Table
  (`journal.pone.0292694.s001`), on the condition that PLOS states its
  supporting information is under the article's CC BY licence. It does not
  say so (checked 2026-11-27). https://journals.plos.org/plosone/s/licenses-and-copyright:
  "PLOS applies the Creative Commons Attribution 4.0 International (CC BY)
  license, or other comparable licenses that allow free and unrestricted
  use, to articles and other works we publish." No sentence on that page
  names supporting information, supplementary files or SI.
  https://journals.plos.org/plosone/s/supporting-information says only:
  "Supporting information files are published exactly as provided, and are
  not copyedited." https://plos.org/license/ answered 403. So the Word file
  is made from a public-domain table instead.
- **Source:** the one TABLE of Esie P, Ta M. Cannabis Use Among Students in
  Grades 8, 10, and 12, by Sex — King County, Washington, 2008–2021. MMWR
  Morb Mortal Wkly Rep 2024;73:27–31, https://doi.org/10.15585/mmwr.mm7302a1,
  taken from its web page https://www.cdc.gov/mmwr/volumes/73/wr/mm7302a1.htm
  (fetched with plain `curl`, 113,400 bytes, sha256
  `f5ff04febf22dc140899f719585aaa83c287fa0961a2d6c4d70dd7ed0572ce1e`).
- **Licence:** US public domain. https://www.cdc.gov/mmwr/about.html: "All
  material in the MMWR Series is in the public domain and may be used and
  reprinted without special permission; citation as to source, however, is
  appreciated." The file carries the citation in its last paragraph.
- **How it was made:** `tools/mmwr_table_html.py` cuts the table (with its
  merged header cells), its three footnotes and a source line into a small
  HTML file; LibreOffice 24.2.7.2 turns it into Word:
  `soffice --headless --infilter="HTML (StarWriter)" --convert-to 'docx:MS Word 2007 XML'`.
  The commands are in the script's docstring. The .docx is not
  byte-reproducible (the zip records the build time).
- **Contents:** the table title; one Word table, 3 header rows (merged cells:
  "Survey year" over 3 rows, "Cannabis use status, % (95% CI)" over 4
  columns, "Current use" / "Frequent use" over 2 each) + 7 data rows
  (2008-2021) × 5 columns; 3 footnotes; the source line. 1 page once
  converted.
- **Exercises:** the Word → LibreOffice → PDF path of `amir-batch`
  (`_converted/mmwr-mm7302a1_table1.pdf`), and a table whose true grid is
  known exactly.
- **sha256:** `07707c8ec0eb11abbf18a4e5f75cf87c98386d4f56a43ec79ad51abf19f40385`
  (6,733 bytes).

## bmc-s12872-024-03959-z-p4-image.pdf (made here, an adaptation)

- **What:** page 4 of `bmc-s12872-024-03959-z.pdf`, the page that holds its
  table, rasterised into a PDF with no text layer, so the OCR path and the
  route of an image-only table (to Granite-Vision) are exercised.
- **Attribution:** Ban Y, Yao F, Li W. Arrhythmogenic right ventricular
  cardiomyopathy with sustained ventricular tachycardia: a case report. BMC
  Cardiovascular Disorders (2024) 24:284.
  https://doi.org/10.1186/s12872-024-03959-z
- **Licence:** CC BY 4.0, http://creativecommons.org/licenses/by/4.0/ (the
  source's licence sentence is quoted in its section above).
- **Change made:** page 4 rasterised to a 200-dpi greyscale image-only PDF
  on 2026-11-27; not a real scan (no skew, noise or bleed-through).
- **How (poppler 24.02.0, Pillow 12.3.0):**

  ```bash
  pdftoppm -f 4 -l 4 -r 200 -gray data/test/release-set/inputs/bmc-s12872-024-03959-z.pdf <scratch>/p4
  uv run --no-sync python -I -c "import sys, time; from PIL import Image; d = time.strptime('2026-11-27', '%Y-%m-%d'); Image.open(sys.argv[1]).save(sys.argv[2], resolution=200.0, title='bmc-s12872-024-03959-z page 4, image only', creationDate=d, modDate=d)" \
      <scratch>/p4-4.pgm data/test/release-set/inputs/bmc-s12872-024-03959-z-p4-image.pdf
  ```

  Byte-reproducible: the creation and modification dates are fixed, and so
  is the title (Pillow otherwise writes the output file's name into
  `/Title`). Two runs gave the same sha256; the page image `p4-4.pgm` is
  the same on every run.
- **Result:** 1 page, 595.44 × 793.8 pt, one 1654 × 2205 greyscale JPEG
  (200 ppi), no fonts, no text.
- **sha256:** `efc90eb1901af53ea5648df6eee183fbf3eeb51f3fe7c5441593f387e7e35a68`
  (624,812 bytes).

## mmwr-mm7302a1.pdf (optional, not in the set)

- **What:** the MMWR report the Word table comes from (Esie P, Ta M; MMWR
  2024;73:27–31; DOI above; PMID 38236780, PMC10803093), 5 pages
  (pp. 27–31), MMWR two-column layout, one table and a two-panel bar figure.
  The two-column cases are covered by the BMC and arXiv papers, so the set
  does not depend on it.
- **Source:** https://www.cdc.gov/mmwr/volumes/73/wr/pdfs/mm7302a1-H.pdf,
  expected sha256 `6e9bb839fb097f9531920b7d6e2431f41c5eb6ff7cefa0a1fcc341b6a9ac5aa1`.
- **Licence:** US public domain (the MMWR sentence above).
- **Why it is not here (2026-11-27):** cdc.gov answers the PDF with 403 to
  `curl`, also with `-A "Mozilla/5.0"` (the HTML page of the same report
  downloads fine); the PMC copy
  (https://pmc.ncbi.nlm.nih.gov/articles/PMC10803093/pdf/mm7302a1-H.pdf)
  answers a reCAPTCHA page; Europe PMC's `?pdf=render` answers 403. No other
  route was tried.
- **To add it:** download the PDF in a browser, then

  ```bash
  sha256sum mm7302a1-H.pdf   # must equal the expected sha256 above
  cp mm7302a1-H.pdf data/test/release-set/inputs/mmwr-mm7302a1.pdf
  ```

  An image page can then be made from it with the recipe of the BMC page
  above (its own page number, title and output name), and the release's
  conversion run again: the finished bundles are skipped.
