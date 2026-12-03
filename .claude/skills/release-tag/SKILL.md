---
name: release-tag
description: |
  Cuts a release of this fork as an annotated git tag `extrct_docling-v<docling version>-r<n>` (Docling base version from pyproject.toml + the fork's revision on that base), with ENGINE_VERSION, README "Releases", HANDOFF and the stage log updated, the release notes, frozen pipeline template, site and release-set conversion made by the `release-pipeline` skill, `release_check.py` + tests + `make validate` green, and a sensitive-content scan (secrets, machine paths, usernames, never-push files) of everything about to be published. Use when the user says "tag a release", "cut a release", "make a release version", "tag this version", "new release", "release it so I can pin it". NOT for ordinary commits (use `commit`). NOT for creating a GitHub Release page — on this fork that fires upstream's PyPI-publish workflow (see step 8).
---

# release-tag

A release is a git tag other projects pin (submodule checkout or
`git+https://…@<tag>`), and every bundle's `run.json` → `engine` names it.
So the tag, `ENGINE_VERSION` and the docs must agree, and nothing private may
ride along.

## Workflow

1. **Preconditions.** On the release branch (`dgx`), not `main`. Working tree
   clean apart from the release edits (`git status`). `git fetch origin --tags`.

2. **Pick the version.**
   - Base = `version` in `pyproject.toml` (the upstream Docling version; that
     line says DO NOT EDIT — read it, never change it).
   - `n` = 1 + the highest `-r<n>` among `git tag -l "extrct_docling-v<base>-r*"`
     and `git ls-remote --tags origin`; `-r1` on a new Docling base.
   - Tag `extrct_docling-v<base>-r<n>`; `ENGINE_VERSION = "<base>-r<n>"`.

3. **Update, in one commit:**
   - `ENGINE_VERSION` in `docling/engines/run_snapshot.py` (first: the
     template is frozen under it).
   - The `release-pipeline` skill, steps (a)–(d)
     (`.claude/skills/release-pipeline/SKILL.md`): the release notes
     `docling/engines/pipeline_template/notes/<base>-r<n>.json` (faced,
     solved, unsolved; every open item of the previous release carried or
     resolved), the frozen template `pipeline_template/releases/<base>-r<n>.json`
     (`scripts/pipeline/freeze.py --version`, whose differences feed the
     row), `README.md` § "Releases: pin a version" (new row on top, the
     previous one into the earlier releases' `<details>` with its range
     updated, the two pin commands), the README's pipeline diagram and
     `website/`.
   - `.claude/HANDOFF.md`: "Current release" line and the submodule pin in §11.
   - `.claude/AMIR_STAGE.md`: a Log row for the release.
   - **Sweep for the previous release's name.** The docs that name
     `r<n-1>` and nowhere `r<n>` (r10's sweep lists the five `data/test`
     cards and the plan's log that were found only when the maintainer
     asked, 2026-12-03):

     ```bash
     export LC_ALL=C; PREV='\br<n-1>\b'; NEW='\br<n>\b'
     comm -23 \
       <(git grep -I -l -E "$PREV" -- '*.md' '*.html' \
           ':!docling/engines/pipeline_template' \
           ':!data/test/release-set/conversions' ':!website' \
           ':!showcase/*/*' ':!docs/mini-bench' ':!tests/data' | sort) \
       <(git grep -I -l -E "$NEW" -- '*.md' '*.html' | sort)
     ```

     Open each file it prints: a sentence about what the current release
     does or measures gets the new release (its result beside the old one
     in a test card); a dated record of what `r<n-1>` did stays. Then, in
     the docs that already name both, read every `git grep -n -E "$PREV"` line
     of `README.md`, `RUN.md`, `showcase/README.md` and `.claude/HANDOFF.md`
     the same way. The test cards' results come from the release set, so
     they are filled in with step 7's follow-up commit.

4. **Gates.** `uv run --no-sync python scripts/pipeline/release_check.py`
   (every line PASS: frozen template, notes, README diagram, site and their
   tests), `uv run --no-sync pytest tests/test_engines -q` and
   `make validate` (rerun until clean). Never `uv sync` / plain `uv run` /
   `make check` on the DGX Spark (`uname -m` = `aarch64`): they re-sync the
   env and replace the manually installed CUDA torch. On `amir-ubuntu26`
   (16 GB) the smoke conversion below is also the check that the default
   still fits: about 12 GiB at its peak (`.claude/reference/machines/MACHINES.md`).

   **Smoke conversion** (LESSONS L-1: 1.0.0 was tagged untested and its
   build hung 75+ min). Convert the slowest / most table-dense PDF of the
   latest batch from the working tree into a scratch folder (never a user's
   `data/` folder):
   `uv run --no-sync amir-batch <that.pdf> -o <scratch-dir>`. It must finish.
   If nothing finishes within 15 min, sample the process's GPU memory twice a
   minute apart: climbing memory is runaway generation, so stop it and do not
   tag.

5. **Commit** `Release extrct_docling <base>-r<n>` (hooks on, no `--no-verify`).

6. **Sensitive-content check.** Write the tag notes to a scratch file (what
   changed: the notes' headline and the README row; base Docling version,
   the two pin commands), then:

   ```bash
   bash .claude/skills/release-tag/check_sensitive.sh origin/dgx <notes-file>
   ```

   It scans the commits a push would publish plus the notes:
   - **FAIL** (must fix before pushing): never-push files (`.env`,
     `.mcp.json`, `settings.local.json`, `.claude/private-hand-off/`,
     `.claude/worktrees/`, `data/` (also under its old name) except its
     README, `.gitignore` and `test/`, `*.log`, keys); a file under
     `data/test/release-set/inputs/` whose sha256 is not listed in
     `data/test/release-set/SOURCES.md` (its source unrecorded), or without
     its licence sidecar `<input>.license` whose `SPDX-License-Identifier`
     has its text in `data/test/release-set/LICENSES/`; a release-set bundle
     without its `LICENSE.md`;
     token patterns (GitHub, Hugging Face, OpenAI/Anthropic, AWS, Slack,
     private keys, `api_key = "…"`); this machine's home path, username,
     hostname, `/tmp/claude…` scratch paths, private IPs.
   - **REVIEW** (show the user): email addresses (a paper's public author
     emails are fine, anything else is not), files over 5 MB, commit authors.

   Fix a FAIL by editing and committing again, or by dropping the file from
   history only with the user's say-so. Rerun until it prints `OK`. The
   never-push paths and the FAIL patterns also run before every commit, on
   the changed lines of the files `prek run --files` / `make validate` get
   (`check_sensitive.sh --changes`, hook `sensitive-changes`): a leak found
   only here, once committed, costs a history rewrite (2026-12-01).

7. **Tag and push** — only when the user asked for the push in this
   conversation; otherwise give them the commands.

   ```bash
   git tag -a extrct_docling-v<base>-r<n> -F <notes-file>
   git push origin dgx && git push origin dgx:main && git push origin extrct_docling-v<base>-r<n>
   git ls-remote --tags origin extrct_docling-v<base>-r<n>
   ```

   `main` is the default branch and is kept equal to `dgx`: `dgx:main` must
   be a fast-forward (never force it; if it is refused, ask).

   Never move or reuse a pushed tag: people may have pinned it. To replace
   one, ask, then delete it (`git tag -d …` and `git push origin --delete …`)
   and cut the next `-r<n>`.

   **Then the release set** (`release-pipeline` step (e)), once the tag
   exists (a local tag is enough): convert `data/test/release-set/inputs/`
   from a sparse worktree of the tag with
   `scripts/pipeline/convert_release_set.py`, add its table to
   `data/test/release-set/README.md`, commit
   `data/test/release-set/conversions/<base>-r<n>/` in a follow-up commit
   (its bundles say `git_dirty: false`: the worktree is clean), and run
   `release_check.py` again (it needs the site built again first:
   `release-pipeline` (e)). Push that commit with the same rule as above,
   after step 6's check on it. Converting before the first push (the tag
   is local) lets one push carry everything, as r10's did.

8. **No GitHub Release page.** Actions are enabled on the fork, and
   upstream's `.github/workflows/pypi.yml` and `discord-release.yml` run on
   `release: published` with no fork guard (a PyPI trusted-publish attempt
   of the Docling packages, a Discord post). A tag push triggers nothing.
   If the user wants a release page: ask, `gh workflow disable pypi.yml` and
   `gh workflow disable discord-release.yml` on the fork, then
   `gh release create <tag> --notes-file <notes-file>`. After the push of
   `main`, expect the site's run (`.github/workflows/extrct-pages.yml`, on
   a push that changes `website/**`): `gh run list --workflow
   extrct-pages.yml --limit 1` shows it, and `gh run list --limit 5` shows
   no PyPI (`pypi.yml`) or Discord (`discord-release.yml`) run. Upstream's
   "Run CI Main" (`ci-main.yml`) and "Run Docs CD" (`cd-docs.yml`) also run
   on a push to `main` unless the user disabled them on the fork
   (`gh workflow disable ci-main.yml`, `gh workflow disable cd-docs.yml`);
   `gh workflow list --all` says which are active. The release set's
   follow-up commit changes `website/index.html` (the link to the
   conversion), so its push starts a site run too. A site run that fails at
   "Deploy to GitHub Pages" with `No artifacts named "github-pages"` right
   after a green upload step is GitHub's (r10, 2026-12-03):
   `gh run rerun <id>` deployed it.

9. **Outputs that should carry the release.** Bundles converted from a clean
   checkout of the tag get `run.json` → `engine.version`, `git_commit`,
   `git_dirty: false` and the version in the `<stem>.html` header. Don't edit
   tracked files while a batch runs (that flips `git_dirty`); rebuild with
   `amir-batch` from the tag when outputs must be stamped with it.

## Report

Tag name and commit, what's in the release, the notes' counts (faced /
solved / unsolved, carried and resolved) and the freeze differences, the
smoke conversion (PDF, pages, minutes), every `release_check.py` line, the
check's result (and every REVIEW line), the release set's table and its
follow-up commit, push status, and which workflows ran (the site's only).
