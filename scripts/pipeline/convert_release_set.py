# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Convert the release set (``data/test/release-set/inputs``) with a
release's own code, full defaults, into ``conversions/<version>/``.

    PYTHONPATH=.claude/worktrees/<version>-release uv run --no-sync python \\
        scripts/pipeline/convert_release_set.py --tag extrct_docling-v<version> \\
        --inputs data/test/release-set/inputs \\
        -o data/test/release-set/conversions/<version>

Run it from the repository root, with ``PYTHONPATH`` set to a clean checkout
of the tag (a sparse worktree of ``/docling/`` and ``/pyproject.toml`` is
enough). Before converting, it checks that the ``docling`` it imports is the
worktree's, that ``ENGINE_VERSION`` is the tag's version and that the
engine's own git provenance (the one written into every ``run.json``) is the
tag's commit with no uncommitted changes. Then it runs the ``amir-batch``
app with no flags but ``-o``, and afterwards reads every bundle's
``run.json`` and ``check.json`` and prints, per bundle, pages, status, the
check result and the MB git tracks or ignores (``git check-ignore``).

A bundle that is already a finished run of the same file, release and
options is skipped by ``amir-batch`` (its ``--skip-existing`` default), so a
rerun after adding an input converts only the new one. ``--summary-only``
converts nothing and only checks and summarises the output folder.

Every input may have a licence sidecar beside it, ``<input>.license``
(SPDX tags, then its attribution, licence and changes). Sidecars are not
inputs. Each run, also with ``--summary-only``, writes from it the notice
of what was made from that input: ``<bundle>/LICENSE.md`` and, for an
Office input, ``_converted/<stem>.pdf.license``. An input with no sidecar
gets no notice, and a warning (``check_sensitive.sh`` refuses to publish a
release-set input without one).

Exit code: 0 when every bundle is the tag's and converted, 1 otherwise (a
provenance check before converting fails with 2). Issues found by a bundle's
``check.json`` are printed, not counted as a failure: they are findings
about the paper or the engine, to be read.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import NoReturn

from pydantic import BaseModel, Field

TAG_PREFIX = "extrct_docling-v"
RUN_JSON = "run.json"
CHECK_JSON = "check.json"
CONVERTED_DIRNAME = "_converted"
SIDECAR_SUFFIX = ".license"
NOTICE_NAME = "LICENSE.md"
_DONE_STATUSES = {"SUCCESS", "PARTIAL_SUCCESS"}


class RunEngine(BaseModel):
    version: str | None = None
    release: str | None = None
    git_commit: str | None = None
    git_dirty: bool | None = None


class RunSummary(BaseModel):
    page_count: int = 0
    pictures_extracted: int = 0
    tables_extracted: int = 0
    error_count: int = 0


class RunTiming(BaseModel):
    duration_seconds: float | None = None


class RunJson(BaseModel):
    """The fields of a bundle's ``run.json`` this script checks."""

    status: str | None = None
    complete: bool | None = None
    engine: RunEngine = RunEngine()
    timing: RunTiming = RunTiming()
    output_summary: RunSummary = RunSummary()


class CheckJson(BaseModel):
    """The roll-up of a bundle's ``check.json``."""

    ok: bool
    issues: list[str] = Field(default_factory=list)


class BundleReport(BaseModel):
    name: str
    pages: int | None = None
    status: str | None = None
    minutes: float | None = None
    check_ok: bool | None = None
    check_issues: list[str] = Field(default_factory=list)
    tracked_bytes: int = 0
    ignored_bytes: int = 0
    problems: list[str] = Field(default_factory=list)


class ReleaseTarget(BaseModel):
    tag: str
    version: str
    commit: str


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _fail(message: str) -> NoReturn:
    print(f"convert_release_set: {message}", file=sys.stderr)
    raise SystemExit(2)


def resolve_target(tag: str, repo: Path) -> ReleaseTarget:
    if not tag.startswith(TAG_PREFIX):
        _fail(f"--tag {tag!r} is not a release tag ({TAG_PREFIX}<version>)")
    try:
        commit = _git(repo, "rev-parse", "--verify", f"{tag}^{{commit}}")
    except subprocess.CalledProcessError:
        _fail(f"no tag {tag!r} in {repo}")
    return ReleaseTarget(tag=tag, version=tag.removeprefix(TAG_PREFIX), commit=commit)


def check_release_code(target: ReleaseTarget) -> Path:
    """The worktree the imported ``docling`` comes from, after checking it is
    a clean checkout of *target*; exits with 2 otherwise."""
    entries = [e for e in os.environ.get("PYTHONPATH", "").split(os.pathsep) if e]
    if not entries:
        _fail("set PYTHONPATH to a worktree of the tag (see --help)")
    worktree = Path(entries[0]).resolve()
    import docling
    from docling.engines import ENGINE_VERSION, engine_provenance

    imported = Path(docling.__file__).resolve()
    if not imported.is_relative_to(worktree):
        _fail(f"docling is imported from {imported}, not from {worktree}")
    if ENGINE_VERSION != target.version:
        _fail(f"ENGINE_VERSION is {ENGINE_VERSION}, the tag is {target.version}")
    engine = RunEngine.model_validate(engine_provenance())
    if engine.git_commit != target.commit:
        _fail(
            f"the engine reports commit {engine.git_commit}, the tag is {target.commit}"
        )
    if engine.git_dirty is not False:
        _fail(f"the engine reports git_dirty={engine.git_dirty} for {worktree}")
    if engine.release != target.tag:
        _fail(f"the engine reports release {engine.release}, expected {target.tag}")
    print(
        f"release code: {target.tag} ({target.commit[:8]}), clean, "
        f"docling from {imported.parent}"
    )
    return worktree


def run_batch(inputs: Path, output_dir: Path) -> int:
    """``amir-batch <inputs> -o <output_dir>``, full defaults, in this process
    (the provenance checked above is the one the engine writes)."""
    from docling.engines.cli import app

    result = app(
        [str(inputs), "-o", str(output_dir)],
        prog_name="amir-batch",
        standalone_mode=False,
    )
    return result if isinstance(result, int) else 0


def _sizes(repo: Path, files: list[Path]) -> tuple[int, int]:
    """Bytes of *files* git would track, and bytes it ignores."""
    if not files:
        return 0, 0
    rel = [f.resolve().relative_to(repo).as_posix() for f in files]
    proc = subprocess.run(
        ["git", "-C", str(repo), "check-ignore", "--stdin", "-z"],
        input="\0".join(rel) + "\0",
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"git check-ignore failed: {proc.stderr.strip()}")
    ignored = {p for p in proc.stdout.split("\0") if p}
    tracked = ignored_bytes = 0
    for path, name in zip(files, rel):
        size = path.stat().st_size
        if name in ignored:
            ignored_bytes += size
        else:
            tracked += size
    return tracked, ignored_bytes


def _files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file())


def input_files(inputs: Path) -> list[Path]:
    """The inputs to convert: every file of *inputs* but the sidecars."""
    return sorted(
        p for p in inputs.iterdir() if p.is_file() and p.suffix != SIDECAR_SUFFIX
    )


def sidecar_of(path: Path) -> Path:
    return path.with_name(path.name + SIDECAR_SUFFIX)


def _indented(text: str) -> str:
    return "\n".join(f"    {line}" if line else "" for line in text.splitlines())


def bundle_notice(source: Path, sidecar: str, version: str) -> str:
    return (
        "# Licence of this folder\n\n"
        f"Every file here was made by machine from the release-set input "
        f"`{source.name}` by extrct_docling {version} (`amir-batch`, full "
        "defaults): its text, tables, outline and figure crops, re-encoded as "
        "Markdown, HTML, JSON and PNG. Nothing was edited by hand, and the "
        "authors have not reviewed it. These files carry the input's licence "
        "and its conditions; the repository's MIT licence does not apply to "
        "them.\n\n"
        f"The input's own notice (`inputs/{source.name}{SIDECAR_SUFFIX}`):\n\n"
        f"{_indented(sidecar)}\n"
    )


def converted_notice(source: Path, sidecar: str, version: str) -> str:
    return (
        f"This PDF was made from the release-set input {source.name} by "
        f"LibreOffice, inside amir-batch of extrct_docling {version}, so that it "
        "could be converted; it carries the input's licence.\n\n"
        f"The input's own notice ({source.name}{SIDECAR_SUFFIX}):\n\n"
        f"{_indented(sidecar)}\n"
    )


def write_notices(inputs: Path, output_dir: Path, version: str) -> list[str]:
    """Write the notice of every bundle (and Office-made PDF) whose input
    has a sidecar; return a warning per input that has none."""
    warnings: list[str] = []
    for source in input_files(inputs):
        sidecar = sidecar_of(source)
        if not sidecar.is_file():
            warnings.append(f"{source.name} has no {sidecar.name}: no notice written")
            continue
        text = sidecar.read_text(encoding="utf-8").strip()
        bundle = output_dir / source.stem
        if bundle.is_dir():
            (bundle / NOTICE_NAME).write_text(
                bundle_notice(source, text, version), encoding="utf-8"
            )
        converted = output_dir / CONVERTED_DIRNAME / f"{source.stem}.pdf"
        if source.suffix.lower() != ".pdf" and converted.is_file():
            sidecar_of(converted).write_text(
                converted_notice(source, text, version), encoding="utf-8"
            )
    return warnings


def report_bundle(bundle: Path, target: ReleaseTarget, repo: Path) -> BundleReport:
    report = BundleReport(name=bundle.name)
    run = RunJson.model_validate_json((bundle / RUN_JSON).read_text(encoding="utf-8"))
    report.pages = run.output_summary.page_count
    report.status = run.status.rsplit(".", 1)[-1] if run.status else None
    if run.timing.duration_seconds is not None:
        report.minutes = run.timing.duration_seconds / 60
    engine = run.engine
    if engine.version != target.version:
        report.problems.append(f"engine.version {engine.version}")
    if engine.git_dirty is not False:
        report.problems.append(f"git_dirty {engine.git_dirty}")
    if engine.git_commit != target.commit:
        report.problems.append(f"git_commit {engine.git_commit}")
    if report.status not in _DONE_STATUSES:
        report.problems.append(f"status {report.status}")
    if run.complete is not True:
        report.problems.append(f"complete {run.complete}")
    if run.output_summary.error_count:
        report.problems.append(f"{run.output_summary.error_count} engine errors")
    check_path = bundle / CHECK_JSON
    if check_path.is_file():
        check = CheckJson.model_validate_json(check_path.read_text(encoding="utf-8"))
        report.check_ok = check.ok
        report.check_issues = check.issues
    else:
        report.problems.append("no check.json")
    report.tracked_bytes, report.ignored_bytes = _sizes(repo, _files(bundle))
    return report


def summarise(
    output_dir: Path, inputs: Path, target: ReleaseTarget, repo: Path
) -> list[BundleReport]:
    bundles = sorted(
        p for p in output_dir.iterdir() if p.is_dir() and (p / RUN_JSON).is_file()
    )
    reports = [report_bundle(b, target, repo) for b in bundles]
    extra = [
        f for f in _files(output_dir) if not any(f.is_relative_to(b) for b in bundles)
    ]
    if extra:
        root = BundleReport(name="(root: _converted/ and set files)")
        root.tracked_bytes, root.ignored_bytes = _sizes(repo, extra)
        reports.append(root)
    n_inputs = len(input_files(inputs))
    if len(bundles) < n_inputs:
        print(f"warning: {n_inputs} input files, {len(bundles)} bundles")
    return reports


def _mb(n: int) -> str:
    return f"{n / 1_000_000:.2f}"


def print_summary(reports: list[BundleReport], target: ReleaseTarget) -> None:
    print(f"\nrelease set · {target.tag}")
    head = f"{'bundle':38} {'pages':>5} {'status':16} {'min':>5} {'check':10} {'tracked MB':>10} {'ignored MB':>10}"
    print(head)
    print("-" * len(head))
    for r in reports:
        check = (
            "-"
            if r.check_ok is None
            else "ok"
            if r.check_ok
            else f"{len(r.check_issues)} issue(s)"
        )
        minutes = f"{r.minutes:.1f}" if r.minutes is not None else "-"
        pages = str(r.pages) if r.pages is not None else "-"
        print(
            f"{r.name[:38]:38} {pages:>5} {r.status or '-':16} {minutes:>5} "
            f"{check:10} {_mb(r.tracked_bytes):>10} {_mb(r.ignored_bytes):>10}"
        )
    tracked = sum(r.tracked_bytes for r in reports)
    ignored = sum(r.ignored_bytes for r in reports)
    pages_total = sum(r.pages or 0 for r in reports)
    minutes_total = sum(r.minutes or 0 for r in reports)
    print("-" * len(head))
    print(
        f"{'total':38} {pages_total:>5} {'':16} {minutes_total:>5.1f} {'':10} "
        f"{_mb(tracked):>10} {_mb(ignored):>10}"
    )
    for r in reports:
        for issue in r.check_issues:
            print(f"check  {r.name}: {issue}")
        for problem in r.problems:
            print(f"FAIL   {r.name}: {problem}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--tag", required=True, help="e.g. extrct_docling-v2.131.0-r9")
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("-o", "--output-dir", type=Path, required=True)
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Convert nothing; check and summarise the output folder.",
    )
    args = parser.parse_args(argv)
    repo = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel"))
    target = resolve_target(args.tag, repo)
    if not args.inputs.is_dir():
        _fail(f"--inputs {args.inputs} is not a folder")
    batch_code: int | None = None
    started = time.monotonic()
    if not args.summary_only:
        check_release_code(target)
        batch_code = run_batch(args.inputs, args.output_dir)
    for warning in write_notices(args.inputs, args.output_dir, target.version):
        print(f"warning: {warning}")
    reports = summarise(args.output_dir, args.inputs, target, repo)
    print_summary(reports, target)
    if batch_code is not None:
        print(
            f"\namir-batch exit code {batch_code}; "
            f"wall clock {(time.monotonic() - started) / 60:.1f} min"
        )
    return 1 if any(r.problems for r in reports) or not reports else 0


if __name__ == "__main__":
    sys.exit(main())
