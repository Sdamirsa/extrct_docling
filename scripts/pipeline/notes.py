# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Release notes: what each release faced, solved and left unsolved
(``docling/engines/pipeline_template/notes/<version>.json``).

    uv run --no-sync python scripts/pipeline/notes.py new 2.131.0-r10
    uv run --no-sync python scripts/pipeline/notes.py check

``new <version>`` writes a draft of the next release's notes: ``headline``,
``faced`` and ``solved`` empty, ``written`` "draft", and every unsolved item
of the previous release copied into ``unsolved`` with the same id. The same
id is what "carried" means (the notes schema has no field for it): keep an
item that is still open, or delete it and add a ``solved`` item with
``"resolves": ["<previous version>:<id>"]``. It prints the sources to write
the notes from (commits, project log, lessons since the previous tag).

``check`` checks every notes file:

- the schema (``ReleaseNotes``), the keys in their order, at most 1,500
  lines, a final newline; version, tag and Docling base named by the file;
- ``written`` "reconstructed <date>" or "at release <date>" (a draft
  fails), ``date`` the date of the tag's commit (only the release being cut,
  ``ENGINE_VERSION``, may have no tag yet), every release tag has notes;
- a one-sentence headline; per item an id (lower case, hyphens) unique in
  its release, one or two sentences, steps that are step keys of the
  catalogue (``pipeline_template/catalogue.json``), ``resolves`` naming an
  item of an earlier release;
- carry-forward: an unsolved item of a release is, in the next release,
  either unsolved again (same id) or resolved by a solved item, not both;
- evidence: a ``path`` is tracked in git (an ``#anchor`` a heading of the
  file), not under ``samples/``, ``data/`` (``data/test/`` is fine),
  ``.claude/worktrees/`` or ``.claude/private-hand-off/``; a file rewritten
  every session (``.claude/STATUS.md``) only as a URL at a pushed commit; a
  ``url`` of this fork names a tag or a pushed commit (a branch moves) and
  the file exists there;
- no machine paths, user or host names, email addresses; none of the words
  the repository's prose avoids.

Exit codes: 0 valid / written, 1 errors (``check``), 2 refused (``new``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import getpass
import itertools
import json
import re
import socket
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from pydantic import BaseModel, ValidationError

from docling.engines.pipeline_template import load_catalogue, version_key
from docling.engines.pipeline_template.template import NOTES_DIRNAME
from docling.engines.run_snapshot import ENGINE_NAME, ENGINE_VERSION
from docling.engines.schemas import RELEASE_NOTES_SCHEMA, Evidence, ReleaseNotes

REPO = Path(__file__).resolve().parents[2]
NOTES_DIR = REPO / "docling" / "engines" / "pipeline_template" / NOTES_DIRNAME
TAG_PREFIX = f"{ENGINE_NAME}-v"
FORK = "https://github.com/Sdamirsa/extrct_docling/"
TOP_KEYS = (
    "schema_version",
    "version",
    "tag",
    "date",
    "docling_base",
    "written",
    "headline",
    "faced",
    "solved",
    "unsolved",
    "reconvert",
)
ITEM_KEYS = ("id", "text", "steps", "evidence", "resolves")
DRAFT = "draft"
MAX_LINES = 1500
FORBIDDEN_PREFIXES = ("samples/", ".claude/worktrees/", ".claude/private-hand-off/")
DATA_PREFIX, DATA_ALLOWED = "data/", "data/test/"
# Rewritten by every /project-memory: a path to it cites whatever it says
# today, not what it said when the notes were written.
REWRITTEN_EACH_SESSION = frozenset({".claude/STATUS.md"})
URL_PREFIXES = (
    f"{FORK}tree/",
    f"{FORK}blob/",
    "https://arxiv.org/",
    "https://github.com/docling-project/",
)
VERSION_RE = re.compile(r"^\d+(\.\d+)*-r\d+$")
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_RE = re.compile(r"^(?P<version>\d+(\.\d+)*-r\d+):(?P<id>[a-z0-9]+(-[a-z0-9]+)*)$")
WRITTEN_RE = re.compile(r"^(reconstructed|at release) \d{4}-\d{2}-\d{2}\b")
SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
FORK_URL_RE = re.compile(
    re.escape(FORK) + r"(tree|blob)/([^/#]+)(?:/([^#]*))?(?:#.*)?$"
)
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
# "C:" and the rest are split so that check_sensitive.sh's own pattern for a
# Windows home path does not flag this line.
MACHINE_PATHS = ("/home/", "/Users/", "/tmp/", "C:" "\\Users\\")
STYLE_AVOIDED = (r"\brobust", r"\bseamless")


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    counts: list[str] = field(default_factory=list)

    def error(self, message: str) -> None:
        self.errors.append(message)


class Git:
    """The repository's answers, asked once each."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self._objects: dict[str, bool] = {}
        self._pushed: dict[str, bool] = {}
        self._tracked: set[str] | None = None

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def tracked(self, path: str) -> bool:
        if self._tracked is None:
            listed = self.run("ls-files", "-z").stdout
            self._tracked = {name for name in listed.split("\0") if name}
        return path in self._tracked

    def has(self, spec: str) -> bool:
        """Whether the object *spec* (``<ref>:<path>``, ``<commit>^{commit}``)
        exists."""
        if spec not in self._objects:
            self._objects[spec] = self.run("cat-file", "-e", spec).returncode == 0
        return self._objects[spec]

    def has_tag(self, tag: str) -> bool:
        return self.has(f"refs/tags/{tag}")

    def pushed(self, commit: str) -> bool:
        """Whether a remote branch holds *commit* (as far as this clone
        knows)."""
        if commit not in self._pushed:
            branches = self.run("branch", "-r", "--contains", commit).stdout
            self._pushed[commit] = bool(branches.strip())
        return self._pushed[commit]

    def tag_date(self, tag: str) -> str:
        return self.run("log", "-1", "--format=%ad", "--date=short", tag).stdout.strip()

    def release_tags(self) -> list[str]:
        listed = self.run("tag", "-l", f"{TAG_PREFIX}*").stdout.split()
        return [tag for tag in listed if VERSION_RE.match(tag.removeprefix(TAG_PREFIX))]


def _sentences(text: str) -> int:
    return len(SENTENCE_END.findall(text))


def _slug(heading: str) -> str:
    """A heading's anchor as GitHub makes it."""
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    found: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING_RE.match(line)
        if match:
            found.add(_slug(match.group(1)))
    return found


def _names_of_this_machine() -> list[str]:
    """The user, host and git user names, where they cannot be a word of
    prose: a name of letters only ("runner") would flag ordinary text."""
    names = {getpass.getuser(), socket.gethostname().split(".")[0]}
    git_user = subprocess.run(
        ["git", "-C", str(REPO), "config", "user.name"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    names.add(git_user)
    return sorted(name for name in names if name and not name.isalpha())


@functools.cache
def _banned() -> tuple[tuple[str, re.Pattern[str]], ...]:
    found = [("a machine path", re.compile(re.escape(path))) for path in MACHINE_PATHS]
    found += [
        ("a name of this machine", re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE))
        for name in _names_of_this_machine()
    ]
    found += [
        ("an email address", EMAIL_RE),
        ("the old folder name", re.compile(r"samples/")),
    ]
    found += [
        ("a word the prose avoids", re.compile(word, re.IGNORECASE))
        for word in STYLE_AVOIDED
    ]
    return tuple(found)


@dataclass
class _Context:
    git: Git
    report: Report
    step_keys: set[str]
    engine_version: str
    newest: str


def _check_evidence(
    where: str, evidence: Evidence, version: str, ctx: _Context
) -> None:
    error = ctx.report.error
    if evidence.path is not None:
        path, _, anchor = evidence.path.partition("#")
        if path in REWRITTEN_EACH_SESSION:
            error(
                f"{where}: {path} is rewritten every session; cite it at a pushed "
                f"commit: {FORK}blob/<commit>/{path}"
            )
            return
        if (
            path.startswith("/")
            or path.startswith(FORBIDDEN_PREFIXES)
            or (path.startswith(DATA_PREFIX) and not path.startswith(DATA_ALLOWED))
        ):
            error(f"{where}: evidence path not to be published: {path}")
        elif not ctx.git.tracked(path):
            error(f"{where}: evidence not tracked in git: {path}")
        elif anchor and anchor not in _anchors(ctx.git.repo / path):
            error(f"{where}: #{anchor} is not a heading of {path}")
        return
    url = evidence.url or ""
    if not url.startswith(URL_PREFIXES):
        error(f"{where}: evidence url outside the allowed hosts: {url}")
        return
    if not url.startswith(FORK):
        return
    match = FORK_URL_RE.match(url)
    if match is None:
        error(f"{where}: a url of this fork names a tag or a commit: {url}")
        return
    kind, ref, path = match.groups()
    if ref.startswith(TAG_PREFIX):
        if not ctx.git.has_tag(ref):
            own = ref == f"{TAG_PREFIX}{version}" and version == ctx.engine_version
            if not own:
                error(f"{where}: no tag {ref}: {url}")
            elif path and not (ctx.git.repo / path).exists():
                error(f"{where}: {path} is not in the working tree: {url}")
            else:
                ctx.report.notes.append(f"{where}: {ref} is not tagged yet: {url}")
            return
    elif COMMIT_RE.match(ref):
        if not ctx.git.has(f"{ref}^{{commit}}"):
            error(f"{where}: no commit {ref}: {url}")
            return
        if not ctx.git.pushed(ref):
            error(f"{where}: commit {ref} is on no remote branch: push it first: {url}")
    else:
        error(
            f"{where}: {ref!r} is a branch, which moves; name a tag or a commit: {url}"
        )
        return
    if path and not ctx.git.has(f"{ref}:{path}"):
        error(f"{where}: {path} is not in {ref} ({kind}): {url}")


def _check_items(
    name: str, data: dict[str, Any], notes: ReleaseNotes, ctx: _Context
) -> None:
    error = ctx.report.error
    seen: set[str] = set()
    lists = {"faced": notes.faced, "solved": notes.solved, "unsolved": notes.unsolved}
    for list_name, items in lists.items():
        for raw, item in zip(data[list_name], items):
            where = f"{name}:{list_name}:{item.id}"
            if tuple(raw) != ITEM_KEYS:
                error(f"{where}: keys {list(raw)}, want {list(ITEM_KEYS)}")
            if not ID_RE.match(item.id):
                error(f"{where}: an id is lower case words joined by hyphens")
            if item.id in seen:
                error(f"{where}: the id is used twice in this release")
            seen.add(item.id)
            sentences = _sentences(item.text)
            if not 1 <= sentences <= 2:
                error(f"{where}: text has {sentences} sentences, want 1 or 2")
            for step in item.steps:
                if step not in ctx.step_keys:
                    error(f"{where}: {step!r} is not a step of the catalogue")
            if len(set(item.steps)) != len(item.steps):
                error(f"{where}: a step named twice")
            if not item.evidence:
                ctx.report.notes.append(f"{where}: no evidence")
            for evidence in item.evidence:
                _check_evidence(where, evidence, notes.version, ctx)
            for ref in item.resolves:
                match = REF_RE.match(ref)
                if match is None or version_key(match["version"]) >= version_key(
                    notes.version
                ):
                    error(f"{where}: resolves {ref!r}: name an earlier release's item")


def _check_file(path: Path, ctx: _Context) -> ReleaseNotes | None:
    error = ctx.report.error
    name = path.name
    version = path.stem
    if not VERSION_RE.match(version):
        error(f"{name}: not named <docling base>-r<n>.json")
        return None
    raw = path.read_text(encoding="utf-8")
    if len(raw.splitlines()) > MAX_LINES:
        error(f"{name}: over {MAX_LINES:,} lines")
    if not raw.endswith("\n"):
        error(f"{name}: no final newline")
    for what, pattern in _banned():
        for match in sorted({m.group(0) for m in pattern.finditer(raw)}):
            error(f"{name}: {what}: {match!r}")
    try:
        data = json.loads(raw)
        notes = ReleaseNotes.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        error(f"{name}: not release notes: {exc}")
        return None
    if tuple(data) != TOP_KEYS:
        error(f"{name}: keys {list(data)}, want {list(TOP_KEYS)}")
    tag = f"{TAG_PREFIX}{version}"
    expected = {
        "version": version,
        "tag": tag,
        "docling_base": version.rpartition("-r")[0],
    }
    for key, want in expected.items():
        if data[key] != want:
            error(f"{name}: {key} {data[key]!r}, want {want!r}")
    if notes.written.startswith(DRAFT):
        error(
            f"{name}: a draft: fill headline, faced, solved; carry or resolve each "
            "copied unsolved item; then set written to 'at release <date>'"
        )
    elif not WRITTEN_RE.match(notes.written):
        error(
            f"{name}: written {notes.written!r}: 'at release <date>' or 'reconstructed <date>'"
        )
    if ctx.git.has_tag(tag):
        date = ctx.git.tag_date(tag)
        if notes.date != date:
            error(f"{name}: date {notes.date}, the tag's commit is of {date}")
    elif not (version == ctx.engine_version and version == ctx.newest):
        error(
            f"{name}: no tag {tag} (only the release being cut, ENGINE_VERSION, may lack one)"
        )
    if _sentences(notes.headline) != 1:
        error(f"{name}: the headline is one sentence: {notes.headline!r}")
    _check_items(name, data, notes, ctx)
    return notes


def _check_releases(found: dict[str, ReleaseNotes], ctx: _Context) -> None:
    """``resolves`` targets and the carry-forward rule, across releases."""
    error = ctx.report.error
    for version, notes in found.items():
        for item in notes.items:
            for ref in item.resolves:
                match = REF_RE.match(ref)
                if match is None:
                    continue
                target = found.get(match["version"])
                if target is None or match["id"] not in {i.id for i in target.items}:
                    error(f"{version}:{item.id}: resolves {ref}, which no release has")
                elif match["id"] not in {i.id for i in target.unsolved}:
                    ctx.report.notes.append(
                        f"{version}:{item.id}: resolves {ref}, not an unsolved item"
                    )
    versions = list(found)
    for older, newer in itertools.pairwise(versions):
        carried = {item.id for item in found[newer].unsolved}
        resolved = {ref for item in found[newer].solved for ref in item.resolves}
        for item in found[older].unsolved:
            ref = f"{older}:{item.id}"
            if item.id not in carried and ref not in resolved:
                error(
                    f"carry-forward: {ref} is neither unsolved again nor resolved "
                    f"by a solved item in {newer}"
                )
            elif item.id in carried and ref in resolved:
                error(
                    f"carry-forward: {ref} is both unsolved again and resolved in {newer}"
                )


def check_notes(
    folder: Path = NOTES_DIR,
    *,
    repo: Path = REPO,
    engine_version: str = ENGINE_VERSION,
) -> Report:
    """Every notes file of *folder*, checked against the repository *repo*."""
    git = Git(repo)
    report = Report()
    paths = sorted(
        folder.glob("*.json"),
        key=lambda p: version_key(p.stem) if VERSION_RE.match(p.stem) else ((), 0),
    )
    versions = [p.stem for p in paths if VERSION_RE.match(p.stem)]
    ctx = _Context(
        git=git,
        report=report,
        step_keys={step.key for step in load_catalogue().steps},
        engine_version=engine_version,
        newest=versions[-1] if versions else "",
    )
    found: dict[str, ReleaseNotes] = {}
    for path in paths:
        notes = _check_file(path, ctx)
        if notes is not None:
            found[notes.version] = notes
            report.counts.append(
                f"{notes.version}: faced {len(notes.faced)}, solved "
                f"{len(notes.solved)}, unsolved {len(notes.unsolved)}"
            )
    _check_releases(found, ctx)
    for tag in git.release_tags():
        if tag.removeprefix(TAG_PREFIX) not in versions:
            report.error(f"the release {tag} has no notes")
    for version in versions:
        if version_key(version) > version_key(engine_version):
            report.error(
                f"{version}.json is later than ENGINE_VERSION {engine_version}"
            )
    return report


# --- new --------------------------------------------------------------------------


class _Dated(BaseModel):
    """An entry of ``.claude/Project-log.jsonl`` or ``LESSONS.jsonl``."""

    date: str


class _LogEntry(_Dated):
    title: str = ""


class _Lesson(_Dated):
    id: str
    what: str = ""


_Entry = TypeVar("_Entry", bound=_Dated)


def _since(path: Path, date: str, model: type[_Entry]) -> list[_Entry]:
    if not path.is_file():
        return []
    rows = [
        model.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return [row for row in rows if row.date >= date]


def _print_sources(previous: str, git: Git) -> None:
    tag = f"{TAG_PREFIX}{previous}"
    if not git.has_tag(tag):
        print(f"\nno tag {tag}: read the sources by hand")
        return
    date = git.tag_date(tag)
    commits = git.run("rev-list", "--count", f"{tag}..HEAD").stdout.strip()
    print(f"\nSources since {tag} ({date}):")
    print(f"  git log --oneline {tag}..HEAD    ({commits} commits)")
    print(f"  git log --oneline {tag}..HEAD -- docling/ pyproject.toml uv.lock")
    entries = _since(REPO / ".claude" / "Project-log.jsonl", date, _LogEntry)
    print(f"  .claude/Project-log.jsonl: {len(entries)} entries from {date} on")
    for entry in entries:
        print(f"    {entry.date} {entry.title}")
    lessons = _since(REPO / ".claude" / "LESSONS.jsonl", date, _Lesson)
    print(f"  .claude/LESSONS.jsonl: {len(lessons)} entries from {date} on")
    for lesson in lessons:
        print(f"    {lesson.id} ({lesson.date}) {lesson.what[:100]}")
    print('  .claude/STATUS.md "Next steps", .claude/HANDOFF.md section 9')
    print("  scripts/pipeline/freeze.py --check (the template's differences)")


def _refuse(message: str) -> NoReturn:
    print(f"notes: {message}", file=sys.stderr)
    raise SystemExit(2)


def new(version: str, folder: Path, date: str) -> int:
    if not VERSION_RE.match(version):
        _refuse(f"{version!r} is not a release version (<docling base>-r<n>)")
    target = folder / f"{version}.json"
    if target.exists():
        _refuse(f"{target.name} exists; edit it (release notes stay correctable)")
    versions = sorted(
        (p.stem for p in folder.glob("*.json") if VERSION_RE.match(p.stem)),
        key=version_key,
    )
    if versions and version_key(version) <= version_key(versions[-1]):
        _refuse(f"{version} does not come after {versions[-1]}, the latest notes")
    carried: list[dict[str, Any]] = []
    previous = versions[-1] if versions else None
    if previous is not None:
        earlier = json.loads((folder / f"{previous}.json").read_text(encoding="utf-8"))
        carried = [{**item, "resolves": []} for item in earlier["unsolved"]]
    data: dict[str, Any] = {
        "schema_version": RELEASE_NOTES_SCHEMA,
        "version": version,
        "tag": f"{TAG_PREFIX}{version}",
        "date": date,
        "docling_base": version.rpartition("-r")[0],
        "written": DRAFT,
        "headline": "",
        "faced": [],
        "solved": [],
        "unsolved": carried,
        "reconvert": None,
    }
    ReleaseNotes.model_validate(data)
    target.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {target.name}, a draft ('written': '{DRAFT}'; check fails until it is done)"
    )
    if previous is not None:
        print(
            f"\n{len(carried)} unsolved item(s) of {previous} copied into unsolved (same id = carried):"
        )
        for item in carried:
            print(f"  {item['id']}")
        print(
            "For each: keep it (still open; correct its numbers and evidence), or "
            "delete it there and add a solved item with "
            f'"resolves": ["{previous}:<id>"].'
        )
        _print_sources(previous, Git(REPO))
    print(
        "\nThen fill headline (one sentence), faced and solved, set reconvert, "
        f"'date' to the tag's day and 'written' to 'at release {date}', and run "
        "notes.py check until it prints OK."
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    scaffold = commands.add_parser("new", help="write a draft of a release's notes")
    scaffold.add_argument("version", help="e.g. 2.131.0-r10")
    scaffold.add_argument("--date", default=dt.date.today().isoformat())
    validate = commands.add_parser("check", help="check every notes file")
    validate.add_argument(
        "-v", "--verbose", action="store_true", help="print the notes too"
    )
    for sub in (scaffold, validate):
        sub.add_argument("--notes-dir", type=Path, default=NOTES_DIR)
    args = parser.parse_args(argv)
    if args.command == "new":
        return new(args.version, args.notes_dir, args.date)
    report = check_notes(args.notes_dir)
    for line in report.counts:
        print(line)
    if args.verbose:
        for line in report.notes:
            print(f"note   {line}")
    for line in report.errors:
        print(f"FAIL   {line}")
    if report.errors:
        print(f"{len(report.errors)} error(s) in the release notes")
        return 1
    hidden = "" if args.verbose or not report.notes else " (-v: notes)"
    print(
        f"OK: {len(report.counts)} release notes valid, {len(report.notes)} "
        f"note(s){hidden}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
