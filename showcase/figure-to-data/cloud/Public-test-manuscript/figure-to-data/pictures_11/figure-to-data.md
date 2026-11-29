# Figure data: pictures_11 of Public-test-manuscript (page 62)

> **Machine-read from the figure.** Nothing here is taken from the paper's text or tables, and none of it was checked by a person.
> Method `cloud` (a cloud model's API, asked once for the figure), model `anthropic/claude-sonnet-5.5`, 2026-11-29, figure-to-data step 3.
> Values can be wrong or missing: check them against `figure.png` before relying on them.

**Caption in the paper:** Supplementary Figure S5. Performance Stratified by Question Subject

**What the figure shows (model):** Eleven stacked bar panels, one per question subject (colon, endoscopy, esophagus, IBD, IBS, liver, miscellaneous, nutrition, pancreatico-biliary, small bowel, stomach), show for each LLM the percentage of answers that were Correct, 2OP, EOP, NOP, Error or Incorrect.

## Chart 1: Question type: COLON (N = 49) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] categorical 0 to 100.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| GPT-3.5 Web |  | Correct | 45* |  |  |  | vlm | 0.55 |
| Claude3-Sonnet API |  | Correct | 59* |  |  |  | vlm | 0.55 |
| Claude3.5-Sonnet API |  | Correct | 69* |  |  |  | vlm | 0.55 |
| Gemini Web |  | Correct | 43* |  |  |  | vlm | 0.55 |

- Note: Only a few Correct bars sampled; about 40 bars per panel, most with printed percentage labels too small to read. Stack above Correct is mostly Incorrect (red) with small 2OP/EOP/NOP/Error segments.

## Chart 2: Question type: ENDOSCOPY (N = 26) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar; Correct roughly 15-73%, the rest mostly Incorrect.

## Chart 3: Question type: ESOPHAGUS (N = 36) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] log 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 4: Question type: IBD (N = 30) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 5: Question type: IBS (N = 14) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 6: Question type: LIVER (N = 52) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 7: Question type: MISCELLANEOUS (N = 19) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 8: Question type: NUTRITION (N = 3) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Values are multiples of 33.3% (0, 33, 67, 100).

## Chart 9: Question type: PANCREATICO-BILIARY (N = 31) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 10: Question type: SMALL BOWEL (N = 22) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

## Chart 11: Question type: STOMACH (N = 17) (stacked_bar, vertical)

x axis "Model" categorical; y axis "Percentage" [%] linear 0 to 100.

No values read.

- Note: Not read per bar.

`*` marks a value whose confidence is under 0.7: it failed a check (see Checks) or was not confirmed by anything printed in the figure. Such values are left out of the table embedded in the paper's exports.

## Not read, or uncertain

- Nearly all bars in all 11 panels (about 40 models each, 6 segments) were not tabulated: tick labels and in-bar percentage labels are illegible at this resolution. Only four Correct values in the Colon panel were read.

## Checks

- the rule splitter finds 7 chart(s), the model lists 11: cut between the listed charts
- panel 1: 4 of 4 categories are not printed in the figure (e.g. 'Claude3-Sonnet API')
- panel 1: stacked segments do not sum to 100: GPT-3.5 Web sums to 45; Claude3-Sonnet API sums to 59; Claude3.5-Sonnet API sums to 69; Gemini Web sums to 43

Column `from`: `printed` a number printed in the figure; `vector` measured on the PDF's drawing by code; `raster` measured on the pixels at a mark the model pointed to; `vlm`, `agent` the model's own reading against the axis.

---
Same record for programs: `figure-to-data.json` (`extrct.figure-data/1`). What the reader was given: `figure.png`, `figure.txt`. How it was run: `../runs/20261129-181132_cloud_anthropic-claude-sonnet-5.5.json`.
