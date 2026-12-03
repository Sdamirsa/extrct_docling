---
name: handover-papers
description: |
  Converts a folder of papers for another project and hands the result over: `amir-batch` with the defaults into the folder the maintainer names, the figure-to-data step with the `agent` method (Claude Sonnet, one session per figure), a check of every bundle's records, an index that names each paper, figure and table, and one zip. Use when the user says "convert these PDFs for <project>", "convert them and run the agents on the figures", "hand these papers over", "make a zip with the PDFs and their converted folders", "name the figures and tables so we know which is which". NOT for a release's own test conversions (use `release-pipeline`, step e). NOT for a batch of our own sample sets with other settings (RUN.md). NOT for publishing: the papers and bundles of another project never enter this repository.
---

# handover-papers

Done by hand on 2026-12-03 (five PDFs, `amir-ubuntu26`); the commands and
options are RUN.md's, this is their order and what to check. Nothing of the
other project is written into this repository: no file name of a private
paper, no path of its folder (the log says "another project").

## Before

- The checkout is clean and at a release (`git status --short` prints
  nothing; `run.json` then says `git_dirty: false`). Do not edit tracked
  files until the last bundle is written.
- `ls` the input and the output folder. Write only into the folder the
  maintainer named (L-3).
- `git -C <their repo> check-ignore -v <output folder>/x`: if the output
  folder is not ignored there and their rule is that paper text stays out of
  git, say so in the report. Do not edit their repository unasked.
- Their handling rule for the papers (a `no_cloud` flag, "team only"): the
  `agent` and `cloud` methods send each figure's image to the model's
  provider. Only `ollama` keeps it on the machine.

## Steps

1. **Convert**, defaults (RUN.md § Defaults and flags):
   `uv run --no-sync amir-batch <pdf dir> -o <out dir>`. Every row
   `SUCCESS`, `check.json` → `ok`. A supplement named like its manuscript
   plus `_SUPP` / `Supplementary` is paired in the same run.
2. **A PDF added later**: `--only <file>.pdf` on the same two folders
   converts it alone and leaves the other bundles as they are. A supplement
   added this way names its manuscript, but the manuscript's `run.json` does
   not name it (`BACKLOG.md` entry 5): say so.
3. **Read the figures**, after every conversion has ended (two commands
   must not write into one bundle at the same time):
   `uv run --no-sync amir-figdata step <out dir> --pdf-dir <pdf dir> --method agent --workers <bundles>`.
   It runs on this shell's Claude Code login; exit 75 is a usage limit, and
   the same command after the reset continues. A bundle already read is
   left alone, so the same command also reads a bundle added later. One
   bundle's figures are read one after another: about 30 s a chart, 13
   minutes for 22 candidates (`BACKLOG.md` entry 6). Run it detached
   (`setsid nohup … ; echo $? > <scratch>/exit`) and wait for the exit file.
4. **Check**, per bundle: `run.json` (`status`, `complete`, `errors`,
   `figure_to_data.figures` with nothing failed, `embedded`), `check.json`
   (`ok`, `issues`, `figure_data`), the sha256 of each PDF against their
   list if they keep one, and that the reading note is in `<stem>.md`,
   `<stem>.html` and `chunks.jsonl` as often as figures were read. Open two
   readings beside their `figure.png`. Report the figures with check issues
   or values under 0.7 confidence (a second y axis does that to right
   values, `BACKLOG.md` entry 4), and the pictures that were not sent.
5. **Names** (`BACKLOG.md` entry 7 has the scheme; until bundles carry
   labels it is made beside them, never inside): a name per paper agreed
   with the maintainer or taken from their study list, then
   `<paper>_<Fig|EDFig|SuppFig|Table|EDTable|SuppTable><n>[_part<k>]` from
   each caption, `<paper>_p<page>_<pic|tab><index>` without one. Write
   `INDEX.md` and `index.json` in the output folder (per item: name, page,
   `self_ref`, image, how it was named, reading state) and `by-name/<paper>/`
   with named copies of the images, readings and table markdown. Look at
   every item whose name was inferred from the page, not from its caption.
6. **Zip** where the maintainer says: the PDF folder and the output folder
   under one top folder; `unzip -tq`, and the file count equal to the
   disk's.

## Report

Per paper: name, bundle folder, pages, pictures, tables, charts read,
values. Then the conversion's status and GPU peak, the reading's counts and
time, what the check found, and everything from "Before" and step 2 that the
maintainer should know.
