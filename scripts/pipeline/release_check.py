# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The checks of the release pipeline, one line each.

    uv run --no-sync python scripts/pipeline/release_check.py

Runs from the repository root, each through ``uv run --no-sync`` (never a
plain ``uv run``, which would sync the environment to ``uv.lock``):

- ``freeze.py --check``: the code converts as the frozen template of
  ``ENGINE_VERSION`` says, and no frozen file was edited after its tag;
- ``notes.py check``: every release's notes valid, every unsolved item
  carried or resolved;
- ``render_readme.py --check``: the README's pipeline diagram is the one the
  latest frozen template gives;
- ``build_site.py --check``: ``website/`` is the one the templates and notes
  give;
- ``pytest`` on the template, site, pages and release-pipeline tests.

A script or a test file that is not there fails its check, naming it. The
release-tag skill runs this before the release commit (its gates) and again
after the release set is converted. Exit 1 when any check fails.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PIPELINE = "scripts/pipeline"
TESTS = (
    "tests/test_engines/test_pipeline_template.py",
    "tests/test_engines/test_pipeline_site.py",
    "tests/test_engines/test_pipeline_pages.py",
    "tests/test_engines/test_release_pipeline.py",
)
_TAIL = 15


@dataclass(frozen=True)
class Check:
    name: str
    # Run as ``uv run --no-sync <command>``.
    command: tuple[str, ...]
    # Repository files the command needs.
    needs: tuple[str, ...]


CHECKS = (
    Check(
        "frozen template",
        ("python", f"{PIPELINE}/freeze.py", "--check"),
        (f"{PIPELINE}/freeze.py",),
    ),
    Check(
        "release notes",
        ("python", f"{PIPELINE}/notes.py", "check"),
        (f"{PIPELINE}/notes.py",),
    ),
    Check(
        "README diagram",
        ("python", f"{PIPELINE}/render_readme.py", "--check"),
        (f"{PIPELINE}/render_readme.py",),
    ),
    Check(
        "site",
        ("python", f"{PIPELINE}/build_site.py", "--check"),
        (f"{PIPELINE}/build_site.py",),
    ),
    Check("tests", ("pytest", *TESTS, "-q"), TESTS),
)


@dataclass(frozen=True)
class Outcome:
    check: Check
    passed: bool
    seconds: float
    detail: list[str]


def run(check: Check) -> Outcome:
    missing = [path for path in check.needs if not (REPO / path).is_file()]
    if missing:
        return Outcome(check, False, 0.0, [f"missing: {path}" for path in missing])
    started = time.monotonic()
    proc = subprocess.run(
        ["uv", "run", "--no-sync", *check.command],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    seconds = time.monotonic() - started
    output = (proc.stdout + proc.stderr).strip().splitlines()
    if proc.returncode == 0:
        return Outcome(check, True, seconds, output[-1:])
    return Outcome(check, False, seconds, [f"exit {proc.returncode}", *output[-_TAIL:]])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.parse_args(argv)
    if shutil.which("uv") is None:
        print("FAIL  uv is not on PATH")
        return 1
    outcomes: list[Outcome] = []
    for check in CHECKS:
        outcome = run(check)
        outcomes.append(outcome)
        status = "PASS" if outcome.passed else "FAIL"
        last = outcome.detail[-1] if outcome.passed and outcome.detail else ""
        print(
            f"{status}  {check.name:16} {outcome.seconds:6.1f} s  "
            f"{' '.join(check.command)}" + (f"  · {last}" if last else ""),
            flush=True,
        )
        if not outcome.passed:
            for line in outcome.detail:
                print(f"      {line}")
    failed = [o.check.name for o in outcomes if not o.passed]
    if failed:
        print(f"{len(failed)} of {len(outcomes)} checks failed: {', '.join(failed)}")
        return 1
    print(f"OK: all {len(outcomes)} checks pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
