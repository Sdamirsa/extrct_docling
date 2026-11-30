# Figure data: pictures_5 of Public-test-manuscript (page 20)

> **Machine-read from the figure.** Nothing here is taken from the paper's text or tables, and none of it was checked by a person.
> Method `ollama` (a local model through the measured engine), model `gemma4:26b-a4b-it-qat`, 2026-11-30, figure-to-data step 3.
> Values can be wrong or missing: check them against `figure.png` before relying on them.

**Caption in the paper:** Figure 6. Historical performance of GPT models on gastroenterology MCQ: (a) three ACG datasets published in 2021, 2022, and 2023 and (b) training data cutoff dates of GPT models.

**What the figure shows (model):** This figure shows the accuracy of different GPT models across various ACG Self-Assessment versions and model training data cutoff dates.

## Chart a: a (line, horizontal)

x axis "ACG Self-Assessment Version" linear 2021 to 2023; y axis "Accuracy (%)" [%] linear 45 to 80.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
|  | 2021 | GPT-3.5 Turbo 0125 | 71.59 |  |  | 71.59% | printed | 0.7 |
|  | 2022 | GPT-3.5 Turbo 0125 | 63.58 |  |  | 63.58% | printed | 0.7 |
|  | 2023 | GPT-3.5 Turbo 0125 | 70.35 |  |  | 70.35% | printed | 0.7 |
|  | 2021 | GPT-4 0613 | 44.57 |  |  | 44.57% | printed | 0.7 |
|  | 2022 | GPT-4 0613 | 46.3 |  |  | 46.30% | printed | 0.7 |
|  | 2023 | GPT-4 0613 | 53.49 |  |  | 53.49% | printed | 0.7 |

- Note: pointed position and read value disagree, read value kept: 2021, 2022, 2023, 2021, 2022, 2023

## Chart b (scatter)

x axis "Model Training Data Cutoff Date" categorical; y axis "Accuracy (%)" [%] linear 10 to 70.

| category | x | series | value | low | high | printed | from | confidence |
|---|---|---|---|---|---|---|---|---|
| 2021-09 |  | GPT3: babbage-002 (2021-09) | 9.26 |  |  | 9.26% | printed | 0.95 |
| 2021-09 |  | GPT3: davinci-002 (2021-09) | 12.35 |  |  | 12.35% | printed | 0.95 |
| 2021-09 |  | GPT3.5-Instruct (2021-09) | 39.51 |  |  | 39.51% | printed | 0.95 |
| 2021-09 |  | GPT3.5-0613 (2021-09) | 43.83 |  |  | 43.83% | printed | 0.95 |
| 2021-09 |  | GPT4-0613 (2021-09) | 63.58 |  |  | 63.58% | printed | 0.95 |
| 2023-12 |  | GPT3.5-0125 (2023-12) | 46.3 |  |  | 46.30% | printed | 0.95 |
| 2023-12 |  | GPT4-0125 (2023-12) | 62.35 |  |  | 62.35% | printed | 0.95 |
| 2023-04 |  | GPT3.5-1106 (2023-04) | 48.15 |  |  | 48.15% | printed | 0.95 |
| 2023-04 |  | GPT4-1106 (2023-04) | 65.43 |  |  | 65.43% | printed | 0.95 |
| 2023-09 |  | GPT4o-20240513 (2023-09) | 75.93 |  |  | 75.93% | printed | 0.95 |
| 2023-09 |  | GPT4omini-20240718 (2023-09) | 56 |  |  | 56.0% | printed | 0.95 |

- Note: pointed position and read value disagree, read value kept: 2021-09, 2023-12, 2023-12, 2023-04, 2023-04, 2023-09

## Checks

- panel a: 71.59 outside the axis range [2021, 2023] (2021.0/GPT-3.5 Turbo 0125)
- panel a: 63.58 outside the axis range [2021, 2023] (2022.0/GPT-3.5 Turbo 0125)
- panel a: 70.35 outside the axis range [2021, 2023] (2023.0/GPT-3.5 Turbo 0125)
- panel a: 44.57 outside the axis range [2021, 2023] (2021.0/GPT-4 0613)
- panel a: 46.3 outside the axis range [2021, 2023] (2022.0/GPT-4 0613)
- panel a: 53.49 outside the axis range [2021, 2023] (2023.0/GPT-4 0613)

Column `from`: `printed` a number printed in the figure; `vector` measured on the PDF's drawing by code; `raster` measured on the pixels at a mark the model pointed to; `vlm`, `agent` the model's own reading against the axis.

---
Same record for programs: `figure-to-data.json` (`extrct.figure-data/1`). What the reader was given: `figure.png`, `figure.txt`. How it was run: `../runs/20261130-101907_ollama_gemma4-26b-a4b-it-qat.json`.
