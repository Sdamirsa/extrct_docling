# Plan · docs, data/, per-version pipeline template, site, second-account figure reading

Started 2026-11-27 on `dgx` after `extrct_docling-v2.131.0-r9`. No release in this
work: `ENGINE_VERSION` stays `2.131.0-r9`; the code lands in the next release.
Planned by two read-only Opus planners (A: data + docs, B: template + site + skill),
merged and decided by the orchestrating session. Builders are Opus sub-agents.

## Status

| WP | What | Owner | Status |
|---|---|---|---|
| R | `samples/` → `data/` and every reference | builder | done, committed fa20f8ba |
| F | second Claude account for the agent figure route (+ tests, integration test, real reading) | builder + orchestrator | done, committed 8a41a614; real reading of `nirct_remaining127_out` running since 13:53 |
| C | `data/test/`: index cards per task + release set + r9 conversions | builder | done, committed e1f8c875 (5 inputs; MMWR PDF optional) + set page ba11b069 |
| N | release notes r1–r9 (faced / solved / unsolved) | builder | done, committed ace70d59 (STATUS evidence pinned by K) |
| T | template foundation: one catalogue, schema, r9 frozen template | builder | done, committed f3835f5e |
| P | output-folder pages: config overlay in provenance.html, one set page per output root, refresh after figure reading; nirct pages | builder | done, committed 8f881779; validation22 page redrawn at 0de93228; 127 page after its reading |
| S | README diagram (Mermaid) + static site + Pages workflow | builder | done, committed a795f400; Pages switch-on is the user's |
| D | README / RUN.md / docs cleanup | builder | done, committed bd29b605 + final pass 0de93228 |
| K | `release-pipeline` skill + release-tag edits + release_check | builder | done, committed 3039380a; release_check 5/5 PASS |

Order: R → (F, C, N, T, D in parallel) → (P, S after T; P's figure hook after F) → K → final evaluation.

**Hashes after 2026-11-29:** the unpushed commits after cb7d176f were rewritten (follow-up below) to drop the third-party papers. Unchanged: fa20f8ba, 8a41a614, f3835f5e, ace70d59, bd29b605. Rewritten: e1f8c875 → c3cfb164 (C), 8f881779 → 3d868c77 (P), a795f400 → 462abec1 (S), 3039380a → d500e271 (K), 0de93228 → e67916dc (docs), 3de3fce2 → ac11fd81, eace8cc6 → 000e1900; ba11b069 (the r9 release-set page) became empty and is gone. The old hashes below are kept as written then.

## Follow-up 2026-11-29: one public paper, licences beside every input, private set, `main`

Asked: licences next to the release-set inputs ("full safety"); then: only the maintainer's own paper public (showcase, release set, site), without the page of authors' emails, synthetic stand-ins for whatever it does not exercise, the third-party papers kept private for our tests; nothing named `local` pushed (rename the folder); old release worktrees removed; one clean page per output folder before the user transfers them; `dgx` stays the working branch, `main` updated to match it (+ description, homepage); the user reviews the site locally before any push and turns Pages on afterwards.

| Item | Status |
|---|---|
| arXiv 2410.15437 holds Kaggle "COVID-19 Radiography Database" X-rays (Fig. 3, Grad-CAM Figs. 4–7; licence "Data files © Original Authors", verified on the page's JSON-LD) not covered by its CC BY | finding → the four third-party papers leave the public set |
| User decisions (asked): drop page 2 and redact the 2 correspondence addresses (pp. 1, 34); rebuild all 4 showcase folders from r9; rewrite the unpushed commits so the papers never reach GitHub | decided |
| History: `git filter-branch --index-filter` on cb7d176f..dgx removing `release-set/{inputs,conversions}`, `tools/mmwr_table_html.py`; diff old→new head = exactly those paths | done (old refs in `refs/original/`, local only) |
| Trimmed paper (PyMuPDF 1.26.3 in a throwaway env): 67 pages, 4 address tokens + 12 mailto links gone, no address in text or in a fully decompressed copy; sha256 d1929f91… | done |
| `showcase/` rebuilt from the r9 tag (sparse worktree): fast 53 s, figures-vlm 132 s, default 183 s, all check OK, 67 pages / 15 pictures / 16 tables (page 2's author table was the 17th); no address in any text output; figure-to-data/cloud (r9's cloud config): 11 of 12 read, 1 no data, 530 values, 243 s, 0.72 USD | done, committed 2173a110 |
| `figure-to-data/ollama/` (renamed from `local/`): r9's local config, `gemma4:26b-a4b-it-qat` (it was on this machine all along: the earlier "only `-q8_0`" was wrong), on a copy of `default/`, 2026-11-30, GPU otherwise idle: 11 of 12 read, 1 not read (the heatmap strip), 1,531 values, 2,002 s, 15 GB in Ollama; scored with `compare_bundles.py` + round 5's truth: 148 of 573 right (cloud r9: 258), sampled bars 9 of 60 (cloud 30); page drawn at d3b09b7e | done |
| The two nirct sets (inputs + outputs) transferred by the user, removed here 2026-11-30 (`rm -r`, user's go-ahead); 37 GB free | done, docs d3b09b7e |
| Private set `data/private-test-set/` (git-ignored): the 5 old inputs, SOURCES.md, the MMWR tool, r9 conversions, README | done |
| Release set: the trimmed paper + 3 synthetic stand-ins (CC0, builder SYN: two-column article 4 pp., its p2 as a scan, a Word table; byte-reproducible; exact truths in `truth/`); `LICENSES/` (CC-BY-NC-ND-4.0, CC0-1.0, official texts); `<input>.license` sidecars; `convert_release_set.py` writes `<bundle>/LICENSE.md`; `check_sensitive.sh` fails an input without a sidecar / licence text and a bundle without LICENSE.md; 2 tests. r9 from the tag: 4 bundles, 73 pages, all SUCCESS + check OK, 4.3 min, 14.3 MB tracked. `tools/score_synthetic.py` against the truths: noise 3/3 hidden, types 9/9, table shapes 6/6; cells: long Table 3's last rows misaligned (S40+S41 merged, S42 into the pooled row), row-spanning headers kept in their last row only, en dashes → hyphens (TableFormer), a space before superscript markers (Word route); OCR 0.955 of the scan's words | done, committed 7ca3097f |
| Site: showcase section with the default and figure-to-data viewers served by the site (`website/showcase/`, 47 MB, same blobs as `showcase/`), card numbers from `run.json`; links and Pages workflow on `main` (builder SITE); `.pre-commit-config.yaml` large-file exclude gains `website/showcase` | done, committed 355be38d |
| Old release worktrees r7, r8 removed; `agent-a75a…` (branch `gpu-docker-explore`, 5.6 GB) left: not a release folder | done |
| One page per output folder: `aca-papers_out` → `pipeline_extrct_docling-2.131.0-r9.html` (21 r7 + 2 r8, 6 one-time fixes, the sixth r9's embed); all three redrawn from a clean commit before the user transfers them | done 2026-12-01 (drawn at bb36d37a87); the user moves `aca-papers` and `aca-papers_out` next |
| Docs: release-set README/SOURCES, data/test cards (tables, noise-filter, figure-types, figure-to-data, text-layer, structure, index), data/README, showcase README/LICENSE, README, RUN.md, configs README, release-tag + release-pipeline skills (sidecars, scorer, push `dgx:main`) | done (in 7ca3097f, 2173a110) |
| Gates: `pytest tests/test_engines` 172 passed / 1 skipped (+2 licence tests after); `release_check.py` 5/5 PASS; prek clean on 629 files | done |
| Push (after the user's review of the local site): `dgx`, `main` fast-forward to `dgx` (origin/main b6d38297 is an ancestor), description + homepage; propose disabling upstream's "Run Docs CD" (deploys docs on push to main) and "Run CI Main" (CI on push to main + nightly) | waiting for the user |

## Request coverage (the user's asks → WP; anything not done this session stays here as the proposal for the next)

| Ask | WP | When |
|---|---|---|
| Rename `samples/` → `data/`, update every file | R | this session (done) |
| `data/test/`: real tests + our ground truths, one folder per task | C | this session |
| Per-release conversions of 3–7 openly licensed PDFs (styles, images, tables, formats, ≥ 1 two-column) | C (r9 baseline), K (every later release) | this session |
| Old name gone, docs and README clean | R, D | this session (done; final pass after P/S/K) |
| README: latest pipeline on top, colour-coded Docling / patched / ours; Docling image above a dropdown with Docling's README | D (layout, done), S (diagram) | this session |
| A template per version: provenance of the pipeline in output folders, all configs incl. hidden defaults, as a reproducible graph | T (contract, r9), P (renderers) | this session |
| Same template → GitHub site: visual pipeline, selectable configs and defaults, 3–4 GPU tiers, recommended configs, browse versions | S | this session; Pages switch-on is the user's |
| Release notes per version: faced / solved / unsolved | N (r1–r9), K (later releases) | this session |
| A reproducible skill on top of release-tag | K | this session |
| Figure readings (every route) inside the pipeline pages, refreshed after a post-hoc reading | P (+ F's account label) | this session |
| One clean page per nirct set, named by release, not "postfix" | P | this session |
| Second Claude account (`~/.claude-gg`) for the agent route, tested, then the real reading of the nirct sets | F (code + test), orchestrator (real run) | this session if the integration test passes; else next |
| Tell the user what to change on the GitHub repo | final report | this session |

## Decisions (with the reason)

1. **Rename `samples/` → `data/`** (no collision upstream; `mv` is instant). Default
   `amir-batch -o` becomes `data/out`. Past records keep `samples/...` paths (logs,
   mini-bench configs/timing, `tests/data/figure_data/testset-5.json`, bundles'
   run.json): never rewritten; one dated note in `data/README.md`, HANDOFF §9 and
   the top of `docs/mini-bench/chart-to-data/README.md`.
2. **`data/test/` uses index cards, not moves**: 57 files point into
   `docs/mini-bench`; moving breaks recorded evidence, copying drifts. Each
   `data/test/<task>/README.md` says what the truth is, where it lives, its size,
   who reads it, how to score, and its sources' licence. New truths live in
   `data/test/<task>/`.
3. **Release set** = 6 inputs, about 29 pages, licences verified (planner A):
   MMWR mm7302a1 (US public domain, two-column), its page 3 rasterised (image-only,
   OCR), BMC Cardiovasc Disord s12872-024-03959-z (CC BY 4.0, two-column), PLOS ONE
   0292694 (CC BY 4.0, single-column) + its S1 Table `.docx` (Word → LibreOffice
   path; drop it if PLOS does not state supporting files are CC BY, and make the
   Word file from the MMWR HTML table instead), arXiv 2410.15437v1 (CC BY 4.0,
   IEEE two-column preprint). sha256 + licence URL + quoted licence text in
   `data/test/release-set/SOURCES.md`.
4. **Conversions per release** at `data/test/release-set/conversions/<version>/<id>/`
   (what `amir-batch -o` writes; supplements must share the root). Tracked: run.json,
   check.json, structure.json, provenance.html, methods.md, `<stem>.md`,
   `<stem>.html`, the four `.jsonl`, picture/table crops, `_converted/`. Ignored:
   page renders, preview*.html, `*.embedded.md`, document.json (rebuilt from tag +
   PDF). About 3 MB packed per release. First baseline: r9, converted from a clean
   worktree of the tag, full defaults.
5. **One catalogue**: `docling/engines/templates/provenance_steps.json` + `_PHASES`
   + `_OWNERS` move into `docling/engines/pipeline_template/catalogue.json`; there is
   no second step list.
6. **Template per release**: `docling/engines/pipeline_template/releases/<version>.json`
   (frozen in the release commit, never edited after the tag) and
   `pipeline_template/notes/<version>.json` (editorial, correctable). Between
   releases the engine uses the live template built from code, labelled
   "`2.131.0-r9` + unreleased changes, commit X". r9's template is generated now
   (`origin: from_tag_code`; `git diff fdcb8bd1 HEAD -- docling/` is empty).
   r1–r8: release notes only (`written: reconstructed 2026-11-27`), no
   reconstructed templates.
7. **Output folders**: per bundle, `provenance.html` gains a collapsed
   "Configuration" section (every knob: effective value, the release's default,
   changed / hidden default / not recorded; a Reproduce block). Per output root,
   **one** page `pipeline_extrct_docling-<version>.html`, `<version>` = the newest
   release whose code touched the set (conversion, check, one-time fix, figure
   reading); the page shows the bundles per converting release, one-time fixes as a
   dated phase (from `<root>/one-time-fixes.json`), checks, and the figure readings
   per route (method, model, account label, dates, figures/values). Written at the
   end of `amir-batch`, `--check-only` and `amir-figdata step`; the older page of
   the same root is removed when the new one is written. No new file inside a
   bundle.
8. **nirct sets**: `nirct_validation22_out` and `nirct_remaining127_out` each end
   with exactly one page (today: r7, r7_postfix, r8, r8_postfix = 4 each; their
   one-time fixes move into `one-time-fixes.json` first, copies of the old pages
   kept in the scratchpad). `aca-papers_out` only if the user asks.
9. **GPU tiers (4)**, from measured r7 numbers only (GB10, 128 GB unified;
   untested on discrete cards, said on the page): "No GPU / 8 GB" → `--picture-description
   off --no-granite-vision-tables` (peak 1.6 GiB); "16 GB" → `--no-granite-vision-tables`
   (peak 11.5 GiB); "24 GB" → defaults (peak 18.8 GiB); "48 GB+ / unified memory" →
   defaults + local figure-to-data (`configs/figure-to-data/recommended-local.toml`,
   Ollama Gemma 4, needs 16 GB of its own, runs after the conversion). Cloud figure
   config linked at every tier.
10. **README diagram = Mermaid**, generated from the latest frozen template between
    `<!-- extrct-pipeline:start -->` / `<!-- extrct-pipeline:end -->`; owners
    coloured Docling `#2a6bb0`, patched in this fork `#b25d0b`, added by us `#0f7a6e`
    (the provenance palette); off-by-default steps dashed; legend.
11. **Site** = committed, self-contained `website/index.html` (all templates + notes
    embedded; works offline and as a preview) + `website/pipelines/*.json`, built by
    `scripts/pipeline/build_site.py`; deployed by `.github/workflows/extrct-pages.yml`
    (push to `dgx`, paths `website/**`, `if: github.repository == 'Sdamirsa/extrct_docling'`).
    Built locally, not in CI (importing the engine needs the full stack).
12. **Second account (WP F)**: an option on the agent route, `claude_config_dir`
    (TOML key) / `--claude-config-dir` (CLI): the child `claude -p` gets
    `CLAUDE_CONFIG_DIR`, and `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`,
    `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX`,
    `CLAUDE_CODE_USE_FOUNDRY`, `ANTHROPIC_PROFILE` removed (in `-p` a key always beats a
    subscription login — code.claude.com/docs/en/authentication.md#authentication-precedence).
    Preflight `claude auth status` under that env (loggedIn, record authMethod),
    fail fast otherwise. A usage limit ("You've hit your session limit · resets …",
    "weekly limit", stream-json `api_retry` with `rate_limit`) stops the run
    cleanly: the figure is not recorded as a failed read, the step exits with a
    distinct code and message, and a rerun resumes. Each run's record names the
    account by label (the folder's basename, e.g. `.claude-gg`), never the email.
    Model: Sonnet 5.5 (`claude-sonnet-5-5`, the route's default). Verified
    2026-11-27: one call with `CLAUDE_CONFIG_DIR=~/.claude-gg` ran on Sonnet 5.5 and
    its transcript landed only under `~/.claude-gg/projects/`.
13. **Not in scope**: `amir-batch --config`, `-rN.dev` versions, moving upstream-owned
    files (CITATION.cff, mkdocs.yml, AGENTS.md, packages/*), regenerating the showcase.

## Shared rules for builders (read before editing)

- Edit only the files your WP owns (table below). Others are being edited at the
  same time in this same checkout.
- **Do not commit, do not run `make validate`, `make check`, `uv sync` or plain
  `uv run`** — the orchestrator runs `make validate` and commits per WP when builders
  are idle (pre-commit stashes unstaged files). Use `uv run --no-sync ...`; check
  your own files with `uv run --no-sync ruff check <files>`,
  `uv run --no-sync ruff format <files>`, `uv run --no-sync ty check`, and targeted
  `uv run --no-sync pytest <tests> -q`.
- A hook rejects Bash commands containing `.venv`, `.env` or a `.key` suffix
  (heredocs too): write scripts to a file. `rm -rf` is denied: list what should be
  deleted in your report.
- Write-capable scripts run on scratch copies (hard links are fine) unless the WP
  says that folder. Scratch: the session's scratchpad directory, `<scratchpad>/<wp>/`.
- An older release's code: a script file run from the repo root with
  `PYTHONPATH=<worktree>`; assert `docling.__file__` is under the worktree.
- Max 1,500 lines per .py/.json/.md file (`scripts/check_max_lines.py`); files over
  5 MB are refused outside `showcase/`. New code goes in new modules
  (`provenance.py` is at 1,384 lines).
- AGENTS.md: typed public APIs, pydantic models for durable contracts, `pathlib`,
  no `hasattr`/broad `getattr`, no trivial or self-validating tests.
- Prose style of this repo: plain, concrete, numbers with their source; no hype.
- Report: files changed, commands run with results, anything you could not do,
  and what you would check next.

## File ownership

| WP | Owns |
|---|---|
| R | `data/.gitignore`, `data/README.md` (the move itself is done: `mv samples data`, 2026-11-27), `docling/engines/cli.py` (docstring + default only), `docling/engines/run_snapshot.py` (comment), `tests/test_engines/test_cli.py` (samples fixture), `.claude/skills/release-tag/{SKILL.md,check_sensitive.sh}`, `.pre-commit-config.yaml`, `.github/max-lines-ignore`, `configs/figure-to-data/README.md`, `tools/figure-labeler/README.md`, `docs/hand-off-notes/*`, `docs/mini-bench/chart-to-data/README.md` (note only), `.claude/{REPO_CONTEXT.md,AMIR_cheatsheet.html}` (paths only), `.claude/issues-with-docling/*` |
| F | `docling/engines/figure_data/{schema.py,step.py,pipeline.py,publish.py}` and `methods/*` as needed, `docling/engines/figure_data/cli.py` (incl. its `samples/` docstring), `configs/figure-to-data/*.toml` (comment only), new `tests/test_engines/test_figure_data_account.py` |
| C | `data/test/**`, `scripts/pipeline/convert_release_set.py` |
| N | `docling/engines/pipeline_template/notes/*.json` |
| T | `docling/engines/schemas.py`, `docling/engines/pipeline_template/{__init__.py,template.py,catalogue.json,releases/*}`, `docling/engines/pdf_engine.py` (pure builders, no behaviour change), `docling/engines/provenance.py` (catalogue swap), delete `docling/engines/templates/provenance_steps.json`, new `tests/test_engines/test_pipeline_template.py`, `tach.toml` if needed |
| P | `docling/engines/pipeline_template/{overlay.py,set_page.py}`, `docling/engines/templates/*` (except the deleted catalogue), `docling/engines/provenance.py` (Configuration section, after T), `docling/engines/cli.py` (hooks, after R), `docling/engines/figure_data/cli.py` (hook, after F), new `tests/test_engines/test_pipeline_pages.py`, `tests/test_engines/test_provenance.py` |
| S | `scripts/pipeline/{build_site.py,render_readme.py,site_src/*}`, `website/**`, `.github/workflows/extrct-pages.yml`, new `tests/test_engines/test_pipeline_site.py`; README only between the markers |
| D | `README.md` (outside the markers), `RUN.md`, `.claude/README.md`, `.claude/ROUTER.md`, `.claude/reference/INDEX.md`, `showcase/README.md`, `.claude/HANDOFF.md` (its `samples/` paths and stale facts) |
| K | `.claude/skills/release-pipeline/**`, `.claude/skills/release-tag/SKILL.md` (after R), `scripts/pipeline/{freeze.py,notes.py,release_check.py}`, HANDOFF §11–12 (after D) |

## Release notes JSON (WP N writes, WP T models it as pydantic)

```json
{
  "schema_version": "extrct.release-notes/1",
  "version": "2.131.0-r9",
  "tag": "extrct_docling-v2.131.0-r9",
  "date": "2026-11-25",
  "docling_base": "2.131.0",
  "written": "reconstructed 2026-11-27",
  "headline": "one sentence",
  "faced":    [{"id": "fused-words", "text": "...", "steps": ["parser_repair"], "evidence": [{"label": "...", "path": "repo/relative.md"}], "resolves": []}],
  "solved":   [{"id": "...", "text": "...", "steps": [], "evidence": [{"label": "...", "url": "https://..."}], "resolves": ["2.131.0-r8:lookalike-letters"]}],
  "unsolved": [{"id": "...", "text": "...", "steps": [], "evidence": [], "resolves": []}],
  "reconvert": "which bundles to convert again, or null"
}
```

`steps` use the step keys of the catalogue (today `docling/engines/templates/provenance_steps.json`).
`resolves` = `"<version>:<id>"` of an earlier item. Every unsolved item of a release is
either carried into the next release's `unsolved` (same id) or resolved by one of its items.

## Acceptance (final evaluation)

- `git grep -n "samples/"` hits only recorded history (each listed as such).
- `uv run --no-sync pytest tests/test_engines -q` green; `make validate` clean.
- Release set: 6 inputs with verified licences; r9 bundles from the tag
  (`git_dirty: false`, `engine.version 2.131.0-r9`), `check.json` ok or issues explained.
- r9 template validates; every knob's run.json path resolves in the r9 release-set
  run.json; the live template's hidden defaults equal what the r9 bundles recorded.
- One page per output root; nirct sets have exactly one page each, figure readings in it.
- README: pipeline diagram on top, fork README clean, Docling image above a collapsed
  upstream README; no stale numbers from planner A's list.
- `website/index.html` opens offline: version switcher, graph, GPU tier picker →
  exact command, recommended configs, notes r1–r9.
- Second account: unit tests, a scratch integration run through `~/.claude-gg`, then
  the real reading of `nirct_remaining127_out` started (progress streamed).

## Proposals for the next session (found this session, engine changes — not done here)

1. **Heatmaps hidden as noise**: in arXiv 2410.15437v1 (now `data/private-test-set/`), 2 of 7 Grad-CAM tiles are stripped as noise: the generic classifier says `icon`, BiomedCLIP says `heatmap` at 0.97, and `heatmap` is not in `IMAGING_FIGURE_TYPES`, so the veto does not protect them. Widen the veto to confident data-figure types (heatmap and charts), measured on the private set + aca set + the synthetic article (its 3 marks must stay hidden) before/after.
2. **Table chunks drop the corner header**: the chunker writes each row as "2008, header = value" and drops the corner header ("Survey year"); HTML and markdown keep it. In a one-table Word document that is 1 % of the words, so `check.json` → `export_fidelity` flags 0.9895 < 0.99 (MMWR table, private set). Related, measured 2026-11-29 on the synthetic truths: a header spanning several header rows is kept in its last row only (Table 3, the Word table).
2b. **A long table's last rows misaligned** (synthetic Table 3, 45 × 9, TableFormer): S40 and S41 merged into one row, S42 pushed into the pooled row; shape and words intact, so `check.json` passes. A grid check against row/column alignment would need a truth; the synthetic set is one.
2c. **En dashes read as hyphens** in TableFormer cells from the text layer (6 cells of the synthetic article); Granite-Vision keeps them. Find the layer that maps them (docling-parse cell text or the matching step).
2d. **Figure-to-data on the synthetic charts**: 4 charts, 65 exact values (+ 38 on the scan) never read; a cheap exact bench for every route.
2e. ~~**GPU preset minutes** in `catalogue.json` still cite r7's showcase (55 s / 213 s / 311 s with another conversion running); r9's on an idle GPU are 53 / 132 / 183 s: update at the next release's freeze. The same for the local preset's note (r7: "52 min", "about 16 GB"; r9: 2,002 s, 15 GB in `ollama ps`) and the two recommended configs' evidence labels ("+ 5.0 min, 0.69 USD" → 4.0 min, 0.72 USD; "+ 52 min" → 33 min).~~ Done 2026-12-01 in `catalogue.json` (d7a51a40); the frozen r9 template keeps r7's, the next freeze carries these.
2f. ~~The QAT Gemma build~~: it was on this machine; `showcase/figure-to-data/ollama/` made 2026-11-30.
3. **`amir-batch --figure-data-config` drops `claude_config_dir`** (if P does not fix it this session), and `_FigureStep.run` should stop after the first usage-limit stop instead of one doomed call per remaining bundle.
4. **`showcase/figure-to-data/local/`**: decided 2026-11-29 — nothing named `local` is pushed (upstream's `[Ll]ocal` rule stays); the local reading is in `figure-to-data/ollama/` (2026-11-30). The old r7 `local/` folder (68-page paper, emails) is in the scratchpad backup only.
5. ~~MMWR mm7302a1 PDF~~: moot since the third-party papers left the public set (2026-11-29).

## Log

- 2026-11-27: planners A and B reported; plan merged (this file).
- 2026-11-27: `mv samples data` done by the orchestrator (no batch running). Builders R, F, T, N, C, D launched in parallel.
- R done: 19 files; `amir-batch` has no `--pdf-dir` (re-check = pass the PDFs again); dangling `samples` links in the r7/r8 release worktrees.
- Commits: fa20f8ba (R), 8a41a614 (F), f3835f5e (T), ace70d59 (N), bd29b605 (D), e1f8c875 (C). Hooks run with `uv run --no-sync prek run --files` (the Makefile's `validate` calls plain `uv run`, which would re-sync torch); engine tests 149 passed.
- T done: refactor proven byte-identical (8 configs' run.json options; 4 fixture bundles' provenance.html/methods.md); 20 steps, 64 knobs, 151 pipeline-option leaves, 28 constants, 4 presets.
- C done: release set = 5 inputs / 24 pages (BMC, BMC p4 image-only, PLOS, arXiv, MMWR-table docx); all r9 bundles SUCCESS from the sparse tag worktree; 15 MB tracked incl. inputs. Finding: OCR text loses spaces ("unaffectedmyocardium").
- Real reading of `data/nirct_remaining127_out` started 13:53 from worktree `.claude/worktrees/figread-8a41a614` (first attempt 13:52 failed on all bundles: the orchestrator's wrapper lacked a `__main__` guard under spawn — nothing written; and `amir-figdata step` exited 0 with every bundle failed → P fixes).
- P, S, K launched in parallel.
- K done: `freeze.py`, `notes.py` (new/check, N's validator + STATUS.md must be commit-pinned), `release_check.py`, skill `release-pipeline` (a notes, b freeze, c README row, d diagram + site, e release set after the tag, f check), release-tag edited (gates, set conversion, Pages run expectation), `check_sensitive.sh` fails an input without its sha256 in SOURCES.md; 23 tests pass. release_check: 2/5 pass until P/S land.
- S done: README Mermaid (renders in mermaid 11.17 offline, GitHub light/dark), `website/index.html` 403 KB self-contained + `website/pipelines/*.json`, `extrct-pages.yml` (same action SHAs as upstream, repo-guarded), 5 tests; screenshots reviewed by the orchestrator. Fix sent: drop provenance's fallback "Docling conversion" card from both graphs.
- P done: Configuration section in provenance.html (0 changed / 0 hidden differences on the 5 r9 release-set bundles), one set page per root, fixes (TOML passthrough of `claude_config_dir` with login check; no bundle started after a usage-limit stop, exit 75; `amir-figdata step` exits 1 when a bundle failed); 170 tests pass. `data/nirct_validation22_out/` now holds exactly one page, `pipeline_extrct_docling-2.131.0-r8.html` (62 r7 + 5 r8 bundles, 5 dated one-time fixes in `one-time-fixes.json`, cloud readings 177 figures / 2,970 values / 6.66 USD); no bundle file changed; old pages kept in scratchpad/wpP/old-pages/. Reviewed by screenshot; fix sent: drop the fallback card from the set page graph. 127 set: `scratchpad/wpP/finish_127.py` after the reading.
- D2 (final docs pass) launched: set page, exit codes, passthrough, data/README, release-set README.
- D2 done: RUN.md sections "The pipeline page of an output folder" + "Exit codes"; 64 relative links checked, none broken; 4 contradictions fixed.
- Final gates before the last commits: release_check 5/5 PASS, `pytest tests/test_engines` 170 passed / 1 skipped, hooks clean on 47 files. Commits 8f881779 (P), a795f400 (S), 3039380a (K), 0de93228 (docs), ba11b069 (r9 release-set page). validation22 page redrawn from 0de93228; no bundle file changed.
- To do after the reading: `uv run --no-sync python scratchpad/wpP/finish_127.py` (fixed: it counted its own copy of one-time-fixes.json as a changed file), then remove `.claude/worktrees/figread-8a41a614`.
- Reading of `data/nirct_remaining127_out` finished 16:55 (3 h 02 min, one attempt, no usage limit): 1,020 figures in 326 bundles, 832 read, 188 no data (not a chart: trial schematics, timelines, signatures), 0 failed, 26,355 values; 79.10 USD API-equivalent on the `.claude-gg` subscription login; agent method, `claude-sonnet-5-5`, effort high, code 8a41a614 from a sparse worktree. The embed re-checked every bundle (check.json written by that code).
- `data/nirct_remaining127_out/` now holds exactly one page, `pipeline_extrct_docling-2.131.0-r9.html` (drawn at 3de3fce2; 309 r7 + 17 r8 bundles, 3 one-time fixes in `one-time-fixes.json`, the agent readings); `finish_127.py` confirmed no other file changed. Worktree `figread-8a41a614` removed.
- Reading at 14:13: 123 figure sessions (100 read, 23 no_data = not a chart), 3,088 values, 0 failures.
- N done: 9 files, 238–476 lines; faced/solved/unsolved 7/8/11 (r1) … 5/5/17 (r9); 8 source contradictions resolved toward the measurement (r3 tag date is 2026-11-05, not the README's 11-04).
- F: `--claude-config-dir` / TOML `claude_config_dir`, preflight `claude auth status`, usage-limit stop = exit 75 + resume of the same run, account label in `run.json → figure_to_data.accounts[]`; `read --effort` bug fixed (cloud read was high, now each method's default); 65 tests pass. Integration on copies through `~/.claude-gg`: 8/8 figures, 217 values, 29.8 s per session, 113 s with 3 workers; vs the cloud reading on 5 validation22 figures, all 84 cloud values matched within 2 % of the axis range, the agent read 28 more. 127 set: 1,020 eligible figures in 273 bundles, ≈ 3–3.5 h at 3 workers. Follow-ups routed: `amir-batch --figure-data-config` drops `claude_config_dir` silently → P (cli.py); RUN.md / STANDALONE-STEP.md mention the option + exit 75 → final docs pass; child env inherits the parent session's `CLAUDE_CODE_*` messaging vars → F fixing.
- D done: README 340 → 302 lines. Findings: the GPU peaks are 2026-10-01/02 (pre-r1) measurements, not r7 (Decision 9 corrected via T); `showcase/figure-to-data/local/` (102 MB) was never committed (`.gitignore` `[Ll]ocal`) — user decision; `amir-figdata read --effort` may default to high for the cloud route (sent to F).
- 2026-11-29 follow-up: arXiv third-party images found while writing licence sidecars; user chose: trim the paper (drop p2, redact 2 addresses), rebuild the showcase from r9, rewrite the unpushed commits. Then: keep the third-party papers private, rename `local` → `ollama`, remove old release worktrees, one clean page per output folder, `main` = `dgx` (not the default-branch switch), local review of the site before any push.
- Rewrite done (12 commits); trimmed paper verified clean; showcase rebuilt (2173a110); builders SYN (synthetic set + truths) and SITE (showcase section, Pages on main) delivered and reviewed (pages rendered and looked at; `build_site.py --check` current); release set converted from the r9 tag and scored (7ca3097f); site committed (355be38d). `aca-papers_out` reduced to one page (5 one-time fixes, `scratchpad/wpP/make_fixes_aca.py`).
- 2026-11-30: the user transferred the two nirct sets; removed here (docs d3b09b7e). The local reading of the showcase from the r9 tag (`scratchpad/showcase/run_ollama.sh`, 33.4 min) → `showcase/figure-to-data/ollama/`, its page drawn clean at d3b09b7e, scored against round 5's truth in a scratch round folder (tracked round-5 metrics untouched); site card "Defaults, then figure to data (local)" (cost: "none: the model ran on this machine").
- 2026-12-01: the 20 unpushed commits rewritten to drop a scratch path holding the machine's username (`git filter-branch` index + message filter that also mapped every quoted ID of a renamed commit, so the six pipeline pages name commits that exist; 10 commits renamed, 55350841 → 4a472d16, ef112527 → d3b09b7e); four upstream workflows disabled (Docs CD, CI Main, PyPI publish, Discord); `dgx` and `main` pushed at bb36d37a; description and homepage set; Pages on (source: GitHub Actions), site live and identical to `website/`. The user keeps the old public history (the 68-page paper with emails) and the synthetic stand-ins public. `aca-papers_out`: the Sonnet readings were already there (2026-11-20, same model, step and settings as r9's recommended cloud config), so nothing was read again; r9's `amir-figdata embed` gave the set r9's bundle files (one-time fix 6) and its page was redrawn as r9.
- 2026-12-01, later: the website review (a sub-agent in its own worktree, 9 commits: sticky-header offsets, folded defaults table, phone layout, an opening card, the picker's command after the tiers, cards led by their GPU tier) merged by cherry-pick; the local reading's tier corrected to 24 GB: it loads after the conversion has let go of its models, so the peak is the larger of the two, not their sum (the user's point; f877aa64's 48 GB card undone; the live template's tier is now `gpu-24gb-local-figures`, the frozen r9 keeps its 48 GB tier); 2e done. `BACKLOG.md` started (8d58f417).
- 2026-12-03: release `extrct_docling-v2.131.0-r10`, cut on the second machine (`.claude/reference/machines/MACHINES.md`), carries this plan's code: the template, notes, site and release set of r10 are made by the `release-pipeline` skill. Its freeze has three GPU tiers (the default in the 16 GB one, Granite-Vision loaded once, `BACKLOG.md` entry 3) and the 24 GB tier for the reading on this machine in place of r9's 48 GB. The engine proposals (1, 2, 2b, 2c) stay open.
