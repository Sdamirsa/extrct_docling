<!-- last-reviewed: 2026-12-03 -->

# Machines this repo is developed and run on

Two machines, one clone each, both on branch `dgx`. The names below are
labels, not hostnames: real hostnames and machine paths stay out of the repo
(`.claude/HANDOFF.md` §9). Tell them apart with `uname -m`.

| | DGX Spark | `amir-ubuntu26` |
|---|---|---|
| `uname -m` | `aarch64` | `x86_64` |
| OS | Linux, NVIDIA kernel | Ubuntu 26.04 |
| GPU | NVIDIA GB10, unified memory | NVIDIA GeForce RTX 5080, 16 GB |
| CPU | | Intel Core Ultra 7 270K Plus, 24 threads; 60 GB RAM |
| Python / torch | 3.13 / 2.14.0+cu130, installed by hand | 3.13 / 2.14.0+cu130, from `uv.lock` |
| Install | HANDOFF §6, then CUDA torch by hand | HANDOFF §6, the `uv sync` line with `--python 3.13`; nothing by hand |
| Run prefix | `uv run --no-sync` only | `uv run --no-sync`; plain `uv run`, `make check`, `make test` are safe too |
| Conversion configs that fit | all | all; the default from r10 on, which loads Granite-Vision once (see below) |
| Set up | | 2026-12-02 |

On both, `uv sync` without the §6 extras removes them (it syncs exactly), and
`make setup` (`--all-extras`) installs a different stack: use the §6 line.

Git-ignored folders do not travel with a clone: `data/private-test-set/`,
`.claude/private-hand-off/` and the sample sets exist only where they were
put. A fresh clone has the public inputs: `showcase/` and
`data/test/release-set/`.

## Working on two machines

Both commit on `dgx`; `main` is the published mirror and moves only by
`git push origin dgx:main` (fast-forward). Before starting on a machine:
`git fetch origin && git pull --ff-only`. Before leaving it: commit and, on
the maintainer's ask, push. Unpushed commits on one machine and new commits
on the other make `dgx` diverge; then rebase the unpushed ones onto
`origin/dgx` before pushing, never force-push.

## `amir-ubuntu26`: what fits in 16 GB

Measured 2026-12-02 on `showcase/Public-test-manuscript.pdf` (67 pages, 15
figures, 16 tables), checkout `2dbd4c7e` (r9 plus 13 engine commits), models
already downloaded, nothing else on the GPU. Time is `run.json` →
`timing.duration_seconds`; the process adds 12 to 15 s to start and load
models. Peak is the whole GPU's `memory.used` sampled twice a second with
`nvidia-smi` (15 MiB before the run). DGX columns: the r9 showcase runs
(`showcase/README.md`).

| Config | Flags | Time | Peak GPU | DGX time | DGX peak |
|---|---|---|---|---|---|
| `fast` | `--picture-description off --no-granite-vision-tables` | 53.6 s | 1,781 MiB | 53 s | 1.6 GiB |
| tables by Granite-Vision, no descriptions | `--picture-description off` | 54.0 s | 9,419 MiB | not measured | not measured |
| `figures-vlm` | `--no-granite-vision-tables` | 66.4 s | 11,905 MiB | 132 s | 11.5 GiB |
| `default`, Granite-Vision loaded once (`1914cd7c`) | none | 63.9 s | 11,923 MiB | not measured | not measured |
| `default` at `2dbd4c7e` and in r9 | none | fails after 8 s | 15,833 MiB at the failure | 183 s | 18.8 GiB |

In GiB: 1.7, 9.2, 11.6, 11.6 and 15.5.

The r10 release's working tree on 2026-12-03 (the numbers its template's
tiers and the README carry): `fast` 54.0 s at 1,781 MiB (1.7 GiB); the
default 65.5 s and 65.4 s in two runs, both at 11,923 MiB (11.6 GiB).

All four that ran: `SUCCESS`, complete, 67 pages, 15 figures, 16 tables, 0
errors. With `--picture-description off` alone, 15 tables are TableFormer's
and 1 Granite-Vision's, as in the DGX `default`.

- **The default runs here from r10 on** (`BACKLOG.md` entry 3). Up to
  `2dbd4c7e`, r9 included, it stops while loading models with CUDA out of
  memory, exit code 1, no bundle: it loaded Granite-Vision twice, once for
  tables and once for picture descriptions. Both stages now hold one copy
  (`shared_granite_vision_4_model`); the default's captions and tables are
  the same as those of the two single-stage rows above. A pinned r9 or
  earlier still needs one of the two flags on a 16 GB GPU.
- **Without picture descriptions** (figures read afterwards by the
  figure-to-data step, cloud or agent): `--picture-description off` keeps
  the default's table routing and costs the time of `fast`.
- **Same release, two machines, not the same bundle.** r9's code run here
  gives 2,014 text items for the showcase paper (`fast`), the DGX's r9
  showcase 2,016. Release to release on this machine nothing moves: r9 and
  r10 write the same `document.json`, tables, figures, chunks, nodes and
  markdown, byte for byte (`fast`, 2026-12-03). Compare releases on one
  machine.
- `fast` is no quicker than on the DGX: it is bound by the CPU (mean GPU use
  5 %). The GPU shows in `figures-vlm`: the 15 descriptions add 13 s to
  `fast` here and 79 s on the DGX.
- The first run of a config downloads its models; Granite-Vision took about
  25 minutes here, inside the conversion's own time.
- RapidOCR runs on the CPU on both machines (`onnxruntime`, not
  `onnxruntime-gpu`); its "CUDAExecutionProvider is not in available
  providers" warning is expected.
- Gates on 2026-12-02: `uv run --no-sync pytest tests/test_engines -q` 174
  passed, 1 skipped in 2 min 10 s (as on the DGX); `make validate` clean.
  `make check` stops at its max-lines step, on the untouched commit too (18
  files over 1,000 lines), after ruff, ty and tach pass.
- The figure-to-data step ran here with the `agent` method on 2026-12-03
  (five bundles of another project, r10, this shell's Claude Code login,
  `--workers 4`): 48 candidates, 38 read, 10 without data, none failed,
  2,005 values. The sessions of one paper took 33 to 775 s (1 to 22
  candidates), the run of the four papers 14 minutes (`BACKLOG.md` entry 6).
  Their conversions with the defaults: 13 to 108 s each (15 to 52 pages),
  peak 12,345 MiB (12.1 GiB). The local config (Gemma 4 26B in Ollama, 15 GB
  while it reads) is untried on 16 GB.
