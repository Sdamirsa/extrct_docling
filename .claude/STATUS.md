# STATUS

_Rewritten from scratch by `/project-memory`. Read this first, every session. Last: 2026-12-02._

## Current focus

- Release `extrct_docling-v2.131.0-r10` (2026-12-03, cut on `amir-ubuntu26`) is current: the default conversion loads Granite-Vision once and fits a 16 GB GPU; r9 before it. Since 2026-12-01 `dgx` and `main` (fast-forwarded to `dgx`) are pushed and the pipeline site is live at https://sdamirsa.github.io/extrct_docling/ (Pages from `main`, `extrct-pages.yml`). Public data is the maintainer's trimmed paper plus CC0 stand-ins (`showcase/`, `data/test/release-set/`); third-party papers stay in `data/private-test-set/` (git-ignored).

- Since 2026-12-02 a second machine, `amir-ubuntu26` (x86_64, RTX 5080 16 GB), has a clone on `dgx` with the env from `uv.lock`; what differs there, and the showcase paper's times on it, in `.claude/reference/machines/MACHINES.md`. Tell the machines apart with `uname -m`.

## Active work

- None running. `data/aca-papers` and `data/aca-papers_out` (r9's page, 6 one-time fixes) wait for the maintainer to move them; the two nirct sets left on 2026-11-30.

## Next steps

1. `BACKLOG.md` entry 1, a table continued on the next page becomes two tables: find an example in `data/private-test-set/` or the aca set, add it to the entry, then design the join (Docling structures tables page by page).
2. The plan's engine proposals (`.claude/plans/2026-11-27-docs-data-pipeline/PLAN.md` § Proposals): the heatmap noise veto (1), the table chunks' corner header (2), the long table's misaligned rows and en dashes (2b, 2c), measured on the synthetic truths with `data/test/release-set/tools/score_synthetic.py`.
3. Fonts whose codes are glyph numbers (`check.json` -> `text_quality.unmapped_pages`): decode through the font's `cmap` in `docling/utils/text_layer.py`, before any OCR fallback.
4. After r10: measure the default's peak and time on the DGX Spark (`git pull --ff-only` there first), and decide whether the showcase is made again with r10 (its folders and cards are r9's).

## Blockers / open decisions

- The maintainer's: move the aca folders, then delete the scratchpad's `aca-backup/`; the `agent-a75a01f2844443a5c` worktree (5.6 GB, `gpu-docker-explore`); moving `data/archived/r7_before_r8/` (444 MB). 216 GB free.

## Watch-outs

- A GPU tier or peak for a command with several model stages: cite the line that frees the GPU between them; sequential stages take the larger peak, not the sum (L-9).
- A repair that replaces characters (the `cmap` decoding): dry-run it over every set and print the (old -> new) pairs first (L-6).
- Write-capable scripts run on scratch copies or with a backup, unless the user asked for that folder (L-3). Frozen `pipeline_template/releases/*.json` are never edited; the next freeze corrects them.
- Two machines commit on `dgx`: `git fetch origin && git pull --ff-only` before starting; compare releases on one machine, since the same release gives slightly different bundles on the two (`MACHINES.md`).
- Push `git push origin dgx && git push origin dgx:main` (fast-forward only); posting to GitHub (issues, upstream) needs the maintainer's OK on each text.
