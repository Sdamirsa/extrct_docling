# Figure data: pictures_13 of Public-test-manuscript (page 64)

> **Machine-read from the figure.** Nothing here is taken from the paper's text or tables, and none of it was checked by a person.
> Method `cloud` (a cloud model's API, asked once for the figure), model `anthropic/claude-sonnet-5.5`, 2026-11-29, figure-to-data step 3.
> Values can be wrong or missing: check them against `figure.png` before relying on them.

**Caption in the paper:** Supplementary Figure S7. Performance Stratified by Question Difficulty

**What the figure shows (model):** Four stacked bar charts (Q1-Q4) showing, for each of about 31 LLM configurations, the percentage of responses rated Correct, 2OP, EOP, NOP, Error or Incorrect, stratified by question difficulty (average human score).

## Chart 1: Question Difficulty (Average Human Score): Q1 (N = 75) (stacked_bar, vertical)

x axis categorical; y axis "Percentage" [%] linear 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 33.3 |  |  | 33.3% | printed | 0.85 |
| GPT-3.5 API |  | Correct | 29.3 |  |  | 29.3% | printed | 0.85 |
| GPT-4 Web |  | Correct | 49.3 |  |  |  | vlm | 0.8 |
| GPT-4 API |  | Correct | 46.7 |  |  |  | vlm | 0.8 |
| GPT-4omini API |  | Correct | 34.7 |  |  | 34.7% | printed | 0.85 |
| Llama3.1-405b Poe |  | Correct | 48 |  |  | 48.0% | printed | 0.85 |
| Phi3-14b-Q6 Local |  | Correct | 32 |  |  | 32.0% | printed | 0.85 |

- Note: Only a subset of bars and only the Correct segment were read; most bar labels are illegible. Incorrect fills the remainder up to 100.

## Chart 2: Question Difficulty (Average Human Score): Q2 (N = 75) (stacked_bar, vertical)

x axis categorical; y axis "Percentage" [%] linear 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 46.7 |  |  |  | vlm | 0.8 |
| GPT-4 Web |  | Correct | 61.3 |  |  | 61.3% | printed | 0.85 |
| GPT-4 API |  | Correct | 58.7 |  |  | 58.7% | printed | 0.85 |
| GPT-4omini API |  | Correct | 54.7 |  |  | 54.7% | printed | 0.85 |
| Claude3.5-Sonnet API |  | Correct | 73.3 |  |  | 73.3% | printed | 0.85 |
| Llama3.1-405b Poe |  | Correct | 61.3 |  |  | 61.3% | printed | 0.85 |
| Gemma2-27b Poe |  | Correct | 62.7 |  |  | 62.7% | printed | 0.85 |
| Phi3-3b-Q16 Local |  | Correct | 42.7 |  |  | 42.7% | printed | 0.85 |
| Phi3-14b-Q6 Local |  | Correct | 42.7 |  |  | 42.7% | printed | 0.85 |

- Note: Partial reading of the Correct segment only.

## Chart 3: Question Difficulty (Average Human Score): Q3 (N = 75) (stacked_bar, vertical)

x axis categorical; y axis "Percentage" [%] linear 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 54.7 |  |  | 54.7% | printed | 0.85 |
| GPT-3.5 API |  | Correct | 50.7 |  |  | 50.7% | printed | 0.95 |
| GPT-4omini API |  | Correct | 60 |  |  | 60.0% | printed | 0.95 |
| Claude3.5-Sonnet API |  | Correct | 80 |  |  | 80.0% | printed | 0.95 |
| Mistral-Large Poe |  | Correct | 76 |  |  | 76.0% | printed | 0.85 |
| Llama3.1-405b Poe |  | Correct | 74.7 |  |  | 74.7% | printed | 0.85 |
| Phi3-14b-Q6 Local |  | Correct | 60 |  |  | 60.0% | printed | 0.95 |

- Note: Partial reading of the Correct segment only.

## Chart 4: Question Difficulty (Average Human Score): Q4 (N = 75) (stacked_bar, vertical)

x axis categorical; y axis "Percentage" [%] linear 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 58.1 |  |  |  | vlm | 0.8 |
| GPT-4 Web |  | Correct | 78.7 |  |  | 78.7% | printed | 0.85 |
| GPT-4 API |  | Correct | 92.7 |  |  | 92.7 | printed | 0.95 |
| GPT-4omini API |  | Correct | 74.7 |  |  | 74.7% | printed | 0.85 |
| Claude3.5-Sonnet API |  | Correct | 88 |  |  | 88.0% | printed | 0.85 |
| Llama2-7b Poe |  | Correct | 29.3 |  |  | 29.3% | printed | 0.95 |
| Phi3-3b-Q16 Local |  | Correct | 48.7 |  |  | 48.7% | printed | 0.85 |
| Phi3-14b-Q6 Local |  | Correct | 60 |  |  | 60.0% | printed | 0.85 |

- Note: Partial reading of the Correct segment only.

## Not read, or uncertain

- Most bars (about 31 per chart) and the 2OP, EOP, NOP, Error and Incorrect segments were not tabulated because they are small, overlapping or illegible.
- Many printed bar labels are garbled by OCR, so only clearly legible ones were used.

## Checks

- 4 charts found by their tick labels
- panel 1: stacked segments do not sum to 100: GPT-3.5 Web sums to 33.3; GPT-3.5 API sums to 29.3; GPT-4 Web sums to 49.3; GPT-4 API sums to 46.7; GPT-4omini API sums to 34.7
- panel 2: stacked segments do not sum to 100: GPT-3.5 Web sums to 46.7; GPT-4 Web sums to 61.3; GPT-4 API sums to 58.7; GPT-4omini API sums to 54.7; Claude3.5-Sonnet API sums to 73.3
- panel 3: stacked segments do not sum to 100: GPT-3.5 Web sums to 54.7; GPT-3.5 API sums to 50.7; GPT-4omini API sums to 60; Claude3.5-Sonnet API sums to 80; Mistral-Large Poe sums to 76
- panel 4: stacked segments do not sum to 100: GPT-3.5 Web sums to 58.1; GPT-4 Web sums to 78.7; GPT-4 API sums to 92.7; GPT-4omini API sums to 74.7; Claude3.5-Sonnet API sums to 88

Column `from`: `printed` a number printed in the figure; `vector` measured on the PDF's drawing by code; `raster` measured on the pixels at a mark the model pointed to; `vlm`, `agent` the model's own reading against the axis.

---
Same record for programs: `figure-to-data.json` (`extrct.figure-data/1`). What the reader was given: `figure.png`, `figure.txt`. How it was run: `../runs/20261129-181132_cloud_anthropic-claude-sonnet-5.5.json`.
