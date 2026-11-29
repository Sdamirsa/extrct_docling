# Figure data: pictures_12 of Public-test-manuscript (page 63)

> **Machine-read from the figure.** Nothing here is taken from the paper's text or tables, and none of it was checked by a person.
> Method `cloud` (a cloud model's API, asked once for the figure), model `anthropic/claude-sonnet-5.5`, 2026-11-29, figure-to-data step 3.
> Values can be wrong or missing: check them against `figure.png` before relying on them.

**Caption in the paper:** Supplementary Figure S6. Performance stratified by patient care phase

**What the figure shows (model):** Five stacked bar charts showing, for each LLM, the percentage of answers that were Correct, ZOP, EOP, NOP, Error or Incorrect, split by question type (Complication, Diagnosis, Investigation, Pathophysiology, Treatment).

## Chart 1: Question type: Complication (N = 55) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] log 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 56.4 |  |  | 56.4% | printed | 0.85 |
| GPT-4o API |  | Correct | 74.5 |  |  | 74.5% | printed | 0.85 |
| Claude3-Haiku Web |  | Correct | 40 |  |  | 40.0% | printed | 0.85 |
| Mistral v2-7b Poe |  | Correct | 38.2 |  |  | 38.2% | printed | 0.85 |
| Gemini Web |  | Correct | 34.5 |  |  | 34.5% | printed | 0.85 |

- Note: About 40 bars in groups by model family; only a few printed labels were read; bars are mostly Correct (green) and Incorrect (red) with small grey, orange segments.

## Chart 2: Question type: Diagnosis (N = 123) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Labels too small to read reliably; Correct ranges roughly 25% to 80%.

## Chart 3: Question type: Investigation (N = 211) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Correct ranges roughly 17% to 74%.

## Chart 4: Question type: Pathophysiology (N = 3) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: With N=3, Correct values are only 0, 33.3, 66.7 or 100%.

## Chart 5: Question type: Treatment (N = 217) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Correct ranges roughly 28% to 76%.

## Not read, or uncertain

- Most per-model segment values in all five charts (about 40 bars each) are not tabulated because the image is too low-resolution.
- Only a few Complication bars were read, and Charts 2-5 have no points.

## Checks

- the rule splitter finds 1 chart(s), the model lists 5: cut between the listed charts
- panel 1: 3 of 5 categories are not printed in the figure (e.g. 'Claude3-Haiku Web')
- panel 1: stacked segments do not sum to 100: GPT-3.5 Web sums to 56.4; GPT-4o API sums to 74.5; Claude3-Haiku Web sums to 40; Mistral v2-7b Poe sums to 38.2; Gemini Web sums to 34.5

Column `from`: `printed` a number printed in the figure; `vector` measured on the PDF's drawing by code; `raster` measured on the pixels at a mark the model pointed to; `vlm`, `agent` the model's own reading against the axis.

---
Same record for programs: `figure-to-data.json` (`extrct.figure-data/1`). What the reader was given: `figure.png`, `figure.txt`. How it was run: `../runs/20261129-181132_cloud_anthropic-claude-sonnet-5.5.json`.
