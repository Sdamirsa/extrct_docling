---
name: release-pipeline
description: |
  The per-release record of this fork, made the same way every time: the release notes (what the release faced, solved and left unsolved, `docling/engines/pipeline_template/notes/<v>.json`, every open item of the previous release carried or resolved), the frozen pipeline template (`pipeline_template/releases/<v>.json`: every step, knob, default, hidden default, constant and package version), the README "Releases" row with the pipeline diagram, the site (`website/`), the openly licensed release set converted from the tag (`data/test/release-set/conversions/<v>/`), and `scripts/pipeline/release_check.py`. The `release-tag` skill calls it: steps a–d at its step 3, f at its gates, e after the tag. Use when the user says "write the release notes", "what did this release face / solve / leave open", "freeze the template", "freeze the pipeline", "update the README release row", "rebuild the pipeline site", "convert the release set", "check the release", "release pipeline". NOT for cutting or pushing the tag (use `release-tag`, which calls this). NOT for converting the user's papers (use `amir-batch`). NOT for editing a frozen template after its tag: never; the next release corrects it.
---

# release-pipeline

One release, one record, built from the code and the repository's own
history, so a reader of the README, the site or a bundle's provenance page
can tell what each release runs and why it changed. Every step is a
command; the writing in (a) and (c) is the only hand work.

```bash
V=<base>-r<n>                   # the release being cut (release-tag step 2)
PREV=<the previous release>     # the newest notes/*.json before step (a)
TAG=extrct_docling-v$V
PREV_TAG=extrct_docling-v$PREV
```

Every command runs from the repository root as `uv run --no-sync ...`. On
the DGX Spark (`uname -m` = `aarch64`) nothing else: a plain `uv run` or
`uv sync` puts the PyPI torch back (HANDOFF §6). On `amir-ubuntu26`
(`x86_64`) a plain `uv run` is safe too
(`.claude/reference/machines/MACHINES.md`).

## What is frozen, what can be corrected

| What | Made by | After the tag |
|---|---|---|
| `docling/engines/pipeline_template/releases/$V.json` | `freeze.py --version $V`, in the release commit | **Frozen**, never edited: `freeze.py` refuses once the tag exists and `freeze.py --check` fails when the file differs from the one in its tag. A mistake in it is named in the next release's notes. |
| `data/test/release-set/conversions/$V/` | (e), from a clean worktree of the tag | **Frozen**: only ever made again from the tag (a new input: the same command converts only it). |
| `docling/engines/pipeline_template/notes/$V.json` | (a), in the release commit | **Correctable**: a wrong number, a missing source, a carried item now resolved. Append `; corrected <date>` to `written`; `notes.py check` must still pass. |
| README row, diagram, `website/` | (c), (d) | **Correctable**: rebuilt from the frozen templates and the notes. |

## Steps

### (a) Release notes

```bash
uv run --no-sync python scripts/pipeline/notes.py new $V
```

It writes `notes/$V.json` as a draft (`"written": "draft"`, which
`notes.py check` fails on): `headline`, `faced` and `solved` empty, and
every unsolved item of `$PREV` copied into `unsolved` under the same id.
The same id is what "carried" means; the notes schema
(`docling/engines/schemas.py` → `ReleaseNotes`) has no field for it. It
prints the ids and the sources since `$PREV_TAG`. Read them all:

- `git log --oneline $PREV_TAG..HEAD`, and `-- docling/ pyproject.toml uv.lock` for what changes a bundle;
- `.claude/Project-log.jsonl` and `.claude/LESSONS.jsonl`, the entries dated from the tag's day on (printed);
- `.claude/STATUS.md` "Next steps" and `.claude/HANDOFF.md` §9;
- the differences `freeze.py` prints in (b) (`freeze.py --check` shows them before).

Then write, plain and concrete, each item one or two sentences:

- `headline`: one sentence, what the release is for.
- `faced`: what was found during the work, measured (what, where, how much).
- `solved`: what the release changes, each with its measurement; an item that
  closes an open item of `$PREV` has `"resolves": ["$PREV:<id>"]`.
- `unsolved`: for every copied item, keep it (still open: correct its
  numbers and evidence where they moved) or delete it there and resolve it
  from `solved`; add what this release leaves open.
- `steps`: step keys of `docling/engines/pipeline_template/catalogue.json`.
- `evidence`: every number's source. A `path` tracked in git (an `#anchor`
  must be a heading of the file), never under `data/` (except `data/test/`)
  or `samples/`; or a `url` of this fork at a tag or a pushed commit.
  `.claude/STATUS.md` is rewritten every session: cite it only as
  `https://github.com/Sdamirsa/extrct_docling/blob/<pushed commit>/.claude/STATUS.md`
  (check `git branch -r --contains <commit>`).
- `reconvert`: which bundles to convert again with this release, or `null`.
- `date`: the tag's day; `written`: `at release <date>`.

```bash
uv run --no-sync python scripts/pipeline/notes.py check    # until it prints OK
```

### (b) Freeze the template

After `ENGINE_VERSION = "$V"` (release-tag step 3) and before the release
commit:

```bash
uv run --no-sync python scripts/pipeline/freeze.py --version $V
```

It writes `releases/$V.json` (`origin: frozen_at_release`, packages from
`uv.lock`) and prints the differences from `releases/$PREV.json`: packages,
steps, knobs (flags, defaults, records), hidden defaults, constants, presets.
Each line that changes a bundle gets a sentence in the README row and an
item in the notes if (a) does not have it yet. Until the tag exists it may
run again (it replaces the file); after the tag it refuses.

### (c) README "Releases"

In `README.md` § "Releases: pin a version":

1. The new row on top of the table (what changed: the solved items and the
   freeze differences, with their numbers; then what to reconvert):

   ```markdown
   | [`<TAG>`](https://github.com/Sdamirsa/extrct_docling/tree/<TAG>) | <date> | Docling v<base> | **<the headline, short>.** <what changed> |
   ```

2. The previous top row (`$PREV`) moved into the table inside
   `<details><summary>Earlier releases (r1–rN)</summary>`, as its first row,
   and the summary's range updated to end at `$PREV` ("Earlier releases
   (r1–r9)" once r10 is on top; name the Docling base too once the bases
   differ).
3. The tag in the two pin commands below the table and in the
   `ENGINE_VERSION` sentence after them.

### (d) Diagram and site

```bash
uv run --no-sync python scripts/pipeline/render_readme.py   # README between <!-- extrct-pipeline:start/end -->
uv run --no-sync python scripts/pipeline/build_site.py      # website/index.html + website/pipelines/*.json
```

Both are built from the frozen templates and the notes, so they come after
(a) and (b), and both go into the release commit. The site deploys when the
push reaches `main`, the default branch, which is kept equal to `dgx`
(`git push origin dgx:main`, a fast-forward;
`.github/workflows/extrct-pages.yml`, paths `website/**`). The site serves
the showcase's two viewers from `website/showcase/`, copied by
`build_site.py` (rebuild it whenever `showcase/` changes).

### (e) The release set, after the tag exists

The tag may be local; the conversion needs nothing pushed. From
`data/test/release-set/README.md` § "Convert a release":

```bash
WT=.claude/worktrees/$V-release
git worktree add --no-checkout --detach $WT $TAG
git -C $WT sparse-checkout set --no-cone '/docling/' '/pyproject.toml'
git -C $WT checkout
git -C $WT status --porcelain --untracked-files=no     # must print nothing

PYTHONPATH=$WT uv run --no-sync python scripts/pipeline/convert_release_set.py \
    --tag $TAG --inputs data/test/release-set/inputs \
    -o data/test/release-set/conversions/$V
```

- The environment must hold the tag's `uv.lock` versions of the packages
  that shape the output (`releases/$V.json` → `packages`); a release that
  upgraded one installs it first (`uv pip install <name>==<version>`, HANDOFF §6).
- The script refuses (exit 2) unless `docling` comes from the worktree at the
  tag's commit, clean; exit 1 names a bundle that is not the tag's. It
  prints pages, status, minutes and each `check.json` issue.
- It writes every bundle's `LICENSE.md` from its input's sidecar
  (`inputs/<input>.license`); a warning names an input without one, and
  `check_sensitive.sh` will refuse to publish it. A new input gets its
  sidecar, its licence text in `LICENSES/` and its row in `SOURCES.md`
  before it is converted.
- `diff -r -q data/test/release-set/conversions/$PREV data/test/release-set/conversions/$V`
  says which files the release changed.
- Score the synthetic bundles against their exact truths:
  `uv run --no-sync python data/test/release-set/tools/score_synthetic.py data/test/release-set/conversions/$V data/test/release-set/truth`.
- Add `### $V (<date>)` under "Conversions" in
  `data/test/release-set/README.md`: the tag and commit, the table the
  script prints (bundle, pages, pictures, tables, minutes, status,
  `check.json`), each check issue explained, and the scorer's result
  against the previous release's, as for r9.

Then build the site again: once `conversions/$V/` exists, the release's
links gain "The release set converted by $V", and `build_site.py --check`
and `test_website_is_self_contained_and_a_fresh_build` (skipped until the
tag exists locally) fail on the site built in (d):

```bash
uv run --no-sync python scripts/pipeline/build_site.py
```

Then, in a follow-up commit (the bundles keep `git_dirty: false`: they were
made in the clean worktree, and this commit does not touch the tag's code):

```bash
git add data/test/release-set/conversions/$V data/test/release-set/README.md website/
git commit -m "Convert the release set with $TAG"
git worktree remove $WT
```

`.claude/worktrees/` is git-ignored and never pushed (`check_sensitive.sh`
FAILs on it). Run the sensitive-content check again before pushing this
commit (release-tag step 6): the papers' author emails show as REVIEW.

### (f) Check

```bash
uv run --no-sync python scripts/pipeline/release_check.py
```

One line per check, each through `uv run --no-sync`: `freeze.py --check`,
`notes.py check`, `render_readme.py --check`, `build_site.py --check`, and
pytest on `tests/test_engines/test_pipeline_{template,site,pages}.py` and
`test_release_pipeline.py`. Exit 1 on any FAIL, with the check's last
lines; a missing script or test file is a FAIL naming it. Run it at
release-tag's gates (step 4) and again after (e).

## Report

The notes' counts (faced / solved / unsolved, items carried and resolved),
the freeze differences, the README row, the release set's table and its
check issues, and every `release_check.py` line.
