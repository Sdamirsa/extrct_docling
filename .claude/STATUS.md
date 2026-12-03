# STATUS

_Rewritten from scratch by `/project-memory`. Read this first, every session. Last: 2026-12-03._

## Current focus

- Release `extrct_docling-v2.131.0-r10` (2026-12-03, cut on `amir-ubuntu26`) is current: tables and picture descriptions hold one copy of Granite-Vision, so the default conversion fits a 16 GB GPU (11.6 GiB, 65 s on the showcase paper). `dgx`, `main` and the tag are pushed; the site at https://sdamirsa.github.io/extrct_docling/ shows r10 and its three GPU tiers.
- Two machines, both on `dgx`: the DGX Spark (`aarch64`) and `amir-ubuntu26` (`x86_64`, RTX 5080 16 GB, env from `uv.lock`). What differs, and every time and peak measured on the second: `.claude/reference/machines/MACHINES.md`.

## Active work

- None running. On 2026-12-03 five papers of another project were converted with r10's defaults and read with `amir-figdata step --method agent` on `amir-ubuntu26` (38 of 48 candidates read, none failed); the bundles, a naming index and a zip are with the maintainer, outside this repo.

## Next steps

1. `BACKLOG.md` entry 4, a chart with a second y axis: let a chart carry two y axes in `docling/engines/figure_data/schema.py`, the `record_chart` tool and the range check in `verify.py`; first count such charts in the sample sets.
2. `BACKLOG.md` entry 6, the agent method reads one bundle's figures one after another (22 candidates took 13 minutes): read several at once; settle the sessions-per-login limit and what a usage limit (exit 75) leaves behind first.
3. `BACKLOG.md` entries 5 and 7: `--only` on a supplement leaves the manuscript unpaired; figures and tables named by the printed label (the scheme used by hand is in entry 7).
4. `BACKLOG.md` entry 1 (a table continued on the next page), then the plan's engine proposals (`.claude/plans/2026-11-27-docs-data-pipeline/PLAN.md` § Proposals) and the `cmap` decoding of glyph-number fonts (`docling/utils/text_layer.py`).
5. On the DGX Spark: `git pull --ff-only`, measure r10's default (peak, time), and decide whether the showcase is made again with r10 (its folders and cards are r9's).

## Blockers / open decisions

- The maintainer's: whether to amend the public message of `1914cd7c` (it says 11.9 and 15.8 GiB for 11.6 and 15.5); moving `data/aca-papers*`, the `agent-a75a01f2844443a5c` worktree and `data/archived/r7_before_r8/` on the DGX.

## Watch-outs

- A GiB figure comes from a command that prints it beside its MiB (`mib/1024`), and every number of a commit message is found in the measurement log first (L-10).
- A GPU tier or peak for a command with several model stages: cite the line that frees the GPU between them; sequential stages take the larger peak, not the sum (L-9).
- A repair that replaces characters (the `cmap` decoding): dry-run it over every set and print the (old -> new) pairs first (L-6).
- After a release, `git grep` the previous release's name in the docs, the `data/test` cards and `.claude/` before calling it done; the site is rebuilt again after the release set is converted (both release skills).
- Two machines commit on `dgx`: `git fetch origin && git pull --ff-only` before starting; compare releases on one machine. Frozen `pipeline_template/releases/*.json` are never edited; hostnames and machine paths stay out of the repo.
