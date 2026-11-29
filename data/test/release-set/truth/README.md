<!-- last-reviewed: 2026-11-29 -->

# truth: what each synthetic input of the release set holds

One JSON file per synthetic input in `../inputs/`, named `<input stem>.json`
and written together with the inputs by
[`../tools/make_synthetic.py`](../tools/make_synthetic.py). The values are
**exact**: the documents were drawn from them (the charts plotted from these
numbers, the tables filled from these grids), not read back from the
documents. The maintainer's own paper (`showcase/Public-test-manuscript.pdf`)
has no file here.

| File | Input | Pages | Pictures (content + noise) | Tables | Charts |
|---|---|---:|---|---:|---:|
| `synthetic-two-column.json` | `synthetic-two-column.pdf` | 4 | 10 (7 + 3) | 3 | 4 |
| `synthetic-two-column-p2-scan.json` | `synthetic-two-column-p2-scan.pdf` | 1 | 2 (2 + 0) | 2 | 1 |
| `synthetic-table.json` | `synthetic-table.docx` | 1 (after LibreOffice) | 0 | 1 | 0 |

Everything in the inputs and in these files is invented and dedicated to the
public domain (CC0-1.0).

## Shape (`"schema": "extrct.release-set-truth/1"`)

```text
schema, input, synthetic (true), licence ("CC0-1.0"), made_by, description
counts      pages, pictures, content_pictures, noise_pictures, tables, charts
figures[]   figure (number, null for noise), name, caption, page,
            figure_type, alternate_types[], is_noise, parameters{}
charts[]    figure, caption, page, figure_type, kind, x_axis, y_axis,
            legend[], series[{name, points[{x, y, err}]}], values_printed, notes[]
diagrams[]  figure, caption, page, boxes[{id, text}], edges[{source, target}]
tables[]    table (number, null when unnumbered), caption, page, num_rows,
            num_cols, header_rows, grid[[str]], spans[{row, col, row_span,
            col_span, text}], footnotes[]
noise[]     name, kind ("logo" | "badge"), page, text_in_image
source_page the scan only: pdf, page, dpi, greyscale, rotation_degrees,
            noise_sigma, noise_seed, jpeg_quality
page_text   the scan only: the born-digital page's own text (pdftotext),
            what OCR should read
```

Conventions:

- **Pages** are 1-based pages of the input itself (the scan's are 1;
  `source_page.page` names the article page it was made from).
- **Captions** are the caption text without its label (`Figure 3.`,
  `Table 1.`); the label's number is `figure` / `table`. A picture is paired
  with a converted one by page and caption: Docling's `self_ref` is known
  only after conversion.
- **`figure_type`** uses the vocabulary of `FIGURE_TYPES` in
  `docling/engines/figure_typing.py`; `alternate_types` lists answers that are
  also right (the phantom: `mri`, or `ct`). **`kind`** uses `PanelKind` of
  `docling/engines/figure_data/schema.py`.
- **Chart points.** `x` is a number or a category; `y` the plotted value;
  `err` the half-width of a symmetric error bar (the bar runs from `y - err`
  to `y + err`), null when there is none. ROC curves are the polyline
  through their points (the printed AUC is the trapezoid area under it, in
  `notes`), plus the chance diagonal. The confusion matrix is one series
  per true class, `x` the predicted class, `y` the count printed in the cell.
  `values_printed` says whether the numbers are printed on the chart.
- **Grids** hold every row, header rows first. A merged cell's text is
  repeated in every position it covers, Docling's grid convention, and the
  merged cell is listed once in `spans` with its origin (`row`, `col`,
  0-based) and size. Footnote markers (`*`, `†`, `§`) end the cell text as
  printed; in the documents they are superscript.
- **Noise** pictures (masthead logo, two badges) are also in `figures` with
  `is_noise: true` and `figure_type: "other"`.
- The ECG and the phantom have no chart values; their `parameters` say how
  they were made (heart rate, paper speed, gain, lead layout; ellipse set,
  matrix, noise).

## Regenerate

```bash
uv run --no-sync python data/test/release-set/tools/make_synthetic.py \
    --out data/test/release-set/inputs --truth data/test/release-set/truth
```

The run writes the same bytes every time with the same LibreOffice, fonts,
matplotlib, numpy and Pillow (the script's docstring says how), and stops
with exit 1 when LibreOffice lays the article out differently from the
checked layout (page count, the page of each figure and table).
